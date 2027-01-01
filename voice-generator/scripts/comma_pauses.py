"""Conservative cuts inside Japanese comma gaps in paced 24 kHz mono PCM16."""
from array import array
import re
import sys

RATE = 24000
BLOCK = RATE // 100  # 10 ms


def runs(mask):
    first = None
    for i, flag in enumerate(mask):
        if flag and first is None:
            first = i
        if not flag and first is not None:
            yield first, i
            first = None
    if first is not None:
        yield first, i + 1


def splice(samples, frame):
    # Quietest nearby join. Never fade or stretch the surrounding speech.
    return min(range(frame - 120, frame + 120),
               key=lambda i: abs(samples[i-1]) + abs(samples[i]) + abs(i-frame)/512)


def shorten(raw, reading):
    """Return edited bytes and cuts in the *untrimmed*, tempo-adjusted cue."""
    if "、" not in reading or re.search(r"[！？!?…「」『』（）()：:；;，,―—\n]", reading):
        return raw, []
    parts = re.split(r"([、。])", reading.strip().removesuffix("。"))
    phrases = [s.strip() for s in parts[::2]]
    marks = parts[1::2]
    if not all(phrases):
        return raw, []
    samples = array("h", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    power = [sum(s*s for s in samples[i:i+BLOCK])/BLOCK
             for i in range(0, len(samples)-BLOCK+1, BLOCK)]
    first = next((i for i, p in enumerate(power) if p >= 580**2), None)
    if first is None:
        return raw, []
    last = next(i for i in reversed(range(len(power))) if power[i] >= 580**2)
    # Require a unique, ordered match including sentence breaks and short commas.
    gaps = [(a, b) for a, b in runs(p < 184**2 for p in power)
            if b-a >= 16 and first < a and b <= last]
    if len(gaps) != len(marks):
        return raw, []
    starts = [first] + [b for a, b in gaps]
    ends = [a for a, b in gaps] + [last+1]
    for phrase, start, end in zip(phrases, starts, ends):
        # Reject truncated fragments and large text/audio discrepancies.
        if not max(9, 4*len(phrase)) <= end-start <= 55*len(phrase)+25:
            return raw, []
        if sum(p >= 580**2 for p in power[start:end]) < 6:
            return raw, []
    edits = []
    blocks = []
    cursor = 0
    for j, (mark, (a, b)) in enumerate(zip(marks, gaps)):
        if mark != "、" or not 40 <= b-a < 95:
            continue
        if any(x in phrases[j] for x in ("待ちます", "考えてください", "止めます", "秒間")):
            continue
        contrast = phrases[j] in {"でも", "一方", "ただし", "しかし", "逆に", "ところが"}
        pad = 4200 if contrast else 3000  # retain 350 / 250 ms
        lo, hi = a*BLOCK + pad, b*BLOCK - pad
        # Preserve faint breaths. Try the centre only when it is quiet throughout.
        core = samples[lo:hi]
        clean = sum(v*v for v in core) <= len(core)*33**2 and max(map(abs, core)) <= 230
        left, right = lo, hi
        if not clean:
            # At most 150 ms from a single quiet stretch, with extra 25 ms margins.
            quiet = runs(p <= 33**2 for p in power[a:b])
            options = [(max(lo, (a+i)*BLOCK), min(hi, (a+k)*BLOCK)) for i, k in quiet]
            if not options:
                continue
            left, right = max(options, key=lambda pair: pair[1]-pair[0])
            left += 600
            right = min(right-600, left+3600)
        if right-left < 960:
            continue
        l, r = splice(samples, left), splice(samples, right)
        if abs(samples[l-1]-samples[r]) > 40 or max(map(abs, samples[l:r])) > 230:
            continue
        blocks.append(raw[cursor:l*2])
        cursor = r*2
        edits.append(dict(comma=marks[:j+1].count("、"), start_frame=l, end_frame=r,
                          gap_ms=(b-a)*10, removed_ms=round((r-l)*1000/RATE, 3)))
    if not edits:
        return raw, []
    return b"".join(blocks) + raw[cursor:], edits
