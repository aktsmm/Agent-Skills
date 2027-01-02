"""Optional local speaker check. No persistence, no effect on ASR or retry selection."""
import contextlib
import io
import json
import sys

import numpy as np


def resample(data, rate=24000):
    import soundfile as sf
    from scipy.signal import resample_poly
    x, sr = sf.read(io.BytesIO(data), dtype="float32")
    return x if sr == rate else resample_poly(x, rate, sr)


class Speaker:
    def __init__(self, folder):
        import torch
        from safetensors import safe_open
        with contextlib.redirect_stdout(sys.stderr):
            from qwen_tts.core.models.modeling_qwen3_tts import (
                Qwen3TTSSpeakerEncoder, Qwen3TTSSpeakerEncoderConfig, mel_spectrogram)
        config = json.loads((folder / "config.json").read_bytes())
        self.mel = mel_spectrogram
        with torch.random.fork_rng(devices=[]):
            model = Qwen3TTSSpeakerEncoder(Qwen3TTSSpeakerEncoderConfig(**config["speaker_encoder_config"]))
        prefix = "speaker_encoder."
        with safe_open(folder / "model.safetensors", framework="pt", device="cpu") as f:
            model.load_state_dict({k[len(prefix):]: f.get_tensor(k).float()
                                   for k in f.keys() if k.startswith(prefix)})
        self.model = model.eval()
        self.anchors = {}

    def embed(self, x):
        import torch
        import torch.nn.functional as F
        # Reduce the effect of gain changes without altering the saved audio.
        x = x * (.05 / max(float(np.sqrt(np.mean(x*x))), .001))
        with torch.inference_mode():
            m = self.mel(torch.from_numpy(x).float().unsqueeze(0), n_fft=1024, num_mels=128,
                         sampling_rate=24000, hop_size=256, win_size=1024, fmin=0, fmax=12000)
            return F.normalize(self.model(m.transpose(1, 2)), dim=-1)[0]

    def evaluate(self, key, reference, x):
        import torch
        if len(x) < 19200:
            return {"status": "too_short"}
        if key not in self.anchors:
            self.anchors[key] = self.embed(resample(reference))
        anchor = self.anchors[key]
        # Long windows cover the utterance. A short final window catches brief changes.
        width = min(len(x), 38400)
        starts = list(range(0, len(x)-width+1, width//2))
        if starts[-1] != len(x)-width:
            starts.append(len(x)-width)
        results = []
        for start, size in [(s, width) for s in starts] + [(len(x)-19200, 19200)]:
            part = x[start:start+size]
            if np.mean(part**2) < 1e-6:
                continue
            threshold = .96 if size < 38400 else .97
            with torch.inference_mode():
                similarity = float(anchor @ self.embed(part))
            results.append((similarity-threshold, similarity, start, size))
        if not results:
            return {"status": "insufficient_audio"}
        margin, score, start, size = min(results)
        return dict(status="warning" if margin < 0 else "ok", similarity=round(score, 5),
                    threshold=round(score-margin, 4), start_s=round(start/24000, 3),
                    window_s=round(size/24000, 3))
