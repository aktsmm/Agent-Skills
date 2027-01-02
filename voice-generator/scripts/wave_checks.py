"""Lightweight diagnostics for individual 24 kHz Japanese speech clips."""
import hashlib

import numpy as np


def streak(mask):
    ends = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0])).reshape(-1, 2)
    return int(np.max(ends[:, 1] - ends[:, 0], initial=0))


def inspect_audio(x, sr):
    if sr != 24000 or x.ndim != 1 or len(x) < 1200:
        return dict(flags=["short"])
    n = sr//100
    def db(a):
        return float(10*np.log10(1e-12 + np.mean(a*a)))
    flags = []
    def flag(key, test):
        if test:
            flags.append(key)
    # Final 20 ms still active, no release tail.
    flag("tail", db(x[-2*n:]) > -42)
    flag("quiet", db(x) < -40)
    p = np.max(abs(x))
    flat = np.sum((x[1:] == x[:-1]) & (abs(x[1:]) > .95*p))
    flag("clip", p >= .99995 or flat > .0004*len(x))
    a = x[:len(x)//n*n].reshape(-1, n)
    power = (a*a).mean(axis=1)
    active = np.flatnonzero(power > 1e-5)
    if len(active):
        internal = slice(active[0], active[-1]+1)
        flag("gap", streak(power[internal] < 1e-6) >= 65)
        flag("mute", 6 <= streak(power[internal] == 0) < 65)
    # Repeated high-energy 50 ms blocks, aligned to 10 ms.
    windows = np.lib.stride_tricks.sliding_window_view(x, 5*n)[::n]
    hashes = [hashlib.blake2b(w, digest_size=12).digest()
              for w in windows[(windows**2).mean(axis=1) > 1e-5]]
    flag("repeat", len(hashes)-len(set(hashes)) >= 4)
    # Persistent narrow-band tone, 4-10 kHz. Check before 16 kHz ASR conversion.
    frames = np.lib.stride_tricks.sliding_window_view(x, 4*n)[::2*n]
    spec = abs(np.fft.rfft(frames*np.hanning(4*n), axis=1))[:, 160:400]**2
    peaks = spec.argmax(axis=1)
    tone = (spec.max(axis=1) > .45*spec.sum(axis=1)) & (spec.max(axis=1) > 1)
    flag("whine", streak(tone[:-1] & tone[1:] & (np.diff(peaks) == 0)) >= 3)
    delta = abs(np.diff(x))
    flag("jump", delta.max() > max(.04, 6*np.quantile(delta, .999)))
    return dict(flags=flags, rms_db=round(db(x), 2))
