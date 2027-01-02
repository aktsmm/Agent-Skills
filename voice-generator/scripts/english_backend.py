"""Private offline inference. Each CLI process loads one engine and one dependency set."""
import contextlib
import os
from pathlib import Path
import sys
import tempfile

RUNTIME = "english-v1"
MODELS = {
    "omnivoice": ("omni", "olib", "3fc979d1cd72492cd679c5ac2611e0d7ac047ba1"),
    "voxcpm2": ("vox", "vlib", "7936080b41163874f38610f46f438e2c0757f9fd"),
}


def required(engine):
    key, lib, _ = MODELS[engine]
    files = ["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json"]
    if engine == "omnivoice":
        files.extend(["audio_tokenizer/" + p for p in
                      ("config.json", "model.safetensors", "preprocessor_config.json")])
        packages = ["omnivoice", "transformers", "huggingface_hub"]
    else:
        files.extend(["audiovae.pth", "special_tokens_map.json"])
        packages = ["voxcpm"]
    return ([Path(RUNTIME, key, f) for f in files] +
            [Path(RUNTIME, lib, p, "__init__.py") for p in packages])


class Synth:
    def __init__(self, root, engine, device):
        self.root, self.engine = root, engine
        key, lib, _ = MODELS[engine]
        runtime = root / "models" / RUNTIME
        folder = str(runtime / key)
        os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
        sys.path.insert(0, str(runtime / lib))
        with contextlib.redirect_stdout(sys.stderr):
            import torch
            if engine == "omnivoice":
                from omnivoice import OmniVoice
                self.model = OmniVoice.from_pretrained(
                    folder, device_map=device, dtype=torch.float32 if device == "cpu" else torch.bfloat16)
            else:
                from voxcpm import VoxCPM
                self.model = VoxCPM(voxcpm_model_path=folder, enable_denoiser=False,
                                    optimize=False, device="cpu" if device == "cpu" else "cuda")

    def render(self, text, record):
        import numpy as np
        from scipy.signal import resample_poly
        with tempfile.TemporaryDirectory(dir=self.root) as tmp, contextlib.redirect_stdout(sys.stderr):
            ref = Path(tmp) / "reference.wav"
            ref.write_bytes(record["reference"])
            if self.engine == "omnivoice":
                audio = self.model.generate(text=text, language="English", ref_audio=str(ref),
                                            ref_text=record["transcript"], num_step=32)[0]
                rate = self.model.sampling_rate
            else:
                audio = self.model.generate(text=text, reference_wav_path=str(ref), cfg_value=2.0,
                                            inference_timesteps=10, normalize=False, denoise=False,
                                            retry_badcase=False)
                rate = self.model.tts_model.sample_rate
        samples = np.asarray(audio, dtype=np.float32).squeeze()
        if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all():
            raise RuntimeError("Invalid English audio")
        return samples if rate == 24000 else resample_poly(samples, 24000, rate)
