"""Offline Irodori v5 inference for the pinned runtime. One engine per CLI job."""
import inspect
import json
import os
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from prepare_irodori import MODELS, RUNTIME
import torch


class BaseModel(torch.nn.Module):
    # Only the tensor path is used, without audiotools file compression or training.
    @classmethod
    def load(cls, path):
        ck = torch.load(path, map_location="cpu", weights_only=True)
        model = cls(**ck["metadata"]["kwargs"])
        model.load_state_dict(ck["state_dict"], strict=True)
        return model


class CodecMixin:
    def get_delay(self):
        return 0  # Unused by DACVAE.encode/decode.


def compatibility(stack):
    """Translate the v5 export's Transformers 5 API for the tested Transformers 4 runtime."""
    import transformers.modeling_utils
    from transformers import AutoTokenizer, PreTrainedTokenizerFast
    from torch.nn.attention import sdpa_kernel

    class LocalTokenizer(PreTrainedTokenizerFast):
        def add_special_tokens(self, values, replace_extra_special_tokens=True, **kwargs):
            fields = {("additional_special_tokens" if k == "extra_special_tokens" else k): v
                      for k, v in values.items()}
            return super().add_special_tokens(fields, replace_additional_special_tokens=replace_extra_special_tokens)

    def local_tokens(path, **kwargs):
        cfg = json.loads((Path(path) / "tokenizer_config.json").read_text(encoding="utf8"))
        tokens = {k: v for k, v in cfg.items() if k.endswith("_token") and isinstance(v, str)}
        return LocalTokenizer(tokenizer_file=str(Path(path) / "tokenizer.json"), **tokens)

    if transformers.__version__.startswith("4."):
        stack.enter_context(patch.object(AutoTokenizer, "from_pretrained", staticmethod(local_tokens)))
        key = "transformers.initialization"
        if key not in sys.modules:
            sys.modules[key] = transformers.modeling_utils
            stack.callback(sys.modules.pop, key, None)
    if "set_priority" not in inspect.signature(sdpa_kernel).parameters:
        stack.enter_context(patch.object(torch.nn.attention, "sdpa_kernel",
                                         lambda backends, set_priority=False: sdpa_kernel(backends)))


@torch.inference_mode()
def pdd_step(model, conditions, latent_mask, *, initial_noise, use_context_kv_cache=True, **kwargs):
    # DeNA PDD 4step: four independent output heads on a cosine schedule.
    x = initial_noise.float()
    kv = model.project_context(conditions) if use_context_kv_cache else None
    times = x.new_tensor([1, 0.923879532511287, 0.707106781186548, 0.38268343236509, 0])
    for i in range(4):
        t = times[i].expand(len(x)).to(model.dtype)
        vel = model.velocity(x.to(model.dtype), t, conditions, latent_mask, context_kv=kv)
        x = x + (times[i+1] - times[i]) * vel.chunk(4, dim=-1)[i].float()
    return x.to(model.dtype)


class Synth:
    def __init__(self, root, engine, device):
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          HF_HUB_DISABLE_TELEMETRY="1", WANDB_MODE="offline")
        self.root = root
        runtime = root / "models" / RUNTIME
        self.fast = engine == "pdd"
        self.device = device
        with ExitStack() as stack:
            sys.path.insert(0, str(runtime))
            stack.callback(sys.path.remove, str(runtime))
            compatibility(stack)
            from irodori_tts import checkpoint, generation
            from irodori_tts.inference_runtime import InferenceRuntime, RuntimeKey, SamplingRequest
            self.request = SamplingRequest
            self.generation = generation
            if self.fast:
                class Heads(checkpoint.TextToLatentRFDiT):
                    def __init__(self, *args, **kwargs):
                        super().__init__(*args, **kwargs)
                        layer = self.out_proj
                        self.out_proj = torch.nn.Linear(layer.in_features, layer.out_features * 4)
                stack.enter_context(patch.object(checkpoint, "TextToLatentRFDiT", Heads))
            precision = "bf16" if device != "cpu" and torch.cuda.is_bf16_supported() else "fp32"
            self.model = InferenceRuntime.from_key(RuntimeKey(
                checkpoint=str(runtime / MODELS[engine][0] / "model.safetensors"),
                model_device=device, model_precision=precision, codec_device=device,
                codec_repo=str(runtime / "weights.pth")))

    def render(self, text, reference):
        import torchaudio
        with ExitStack() as stack:
            folder = stack.enter_context(tempfile.TemporaryDirectory(dir=self.root))
            path = Path(folder) / "ref.wav"
            path.write_bytes(reference)
            if self.fast:
                stack.enter_context(patch.object(self.generation, "sample_euler_rf_cfg", pdd_step))
            request = self.request(text=text, ref_wav=str(path), ref_normalize_db=None,
                                   num_steps=4 if self.fast else 40)
            result = self.model.synthesize(request)
        # The existing editor, gap detector, and subtitle timing all operate at 24 kHz.
        audio = result.audio.detach().float().cpu().squeeze()
        if audio.ndim != 1 or not torch.isfinite(audio).all():
            raise ValueError("Invalid synthesis")
        audio = torchaudio.functional.resample(audio, result.sample_rate, 24000)
        # Leave headroom before PCM16 encoding, without boosting quiet speech.
        return (audio * (0.90 / audio.abs().amax().clamp_min(0.90))).numpy()
