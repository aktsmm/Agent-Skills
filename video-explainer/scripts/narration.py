#!/usr/bin/env python3
"""Narration pipeline: prepare -> synth (or split) -> [pace] -> fit.

  prepare : read the narration lines from the video HTML, apply pronunciation readings, write the TTS script
      python narration.py prepare --html video.html --work narr [--lang en] [--readings extra.tsv] [--voice NAME]
  synth   : synthesize EVERY LINE separately with a TTS backend (parallel, cached) -> narr/raw (as spoken) + narr/wav (paced) + audio_lines.json
      python narration.py synth --work narr --backend edge|openai|azure|voicevox|command [--voice NAME] [--allow-online] [--jobs 1]
  split   : alternative for audio produced outside this script: cut batch MP3s (one file per batch, one line per
            utterance, silence between lines) into per-line WAVs by detecting silences
      python narration.py split --work narr --audio batch01=/path/a.mp3 [batch02=...] --factor 1   # already paced
  pace    : change the speaking pace of the finished narration WITHOUT calling TTS again (stretches narr/raw, pitch is kept)
      python narration.py pace --work narr --pace slow        (then: fit -> render -> mix)
  fit     : write the real line durations into the HTML (FIT block) so scenes and captions match the audio
      python narration.py fit --html video.html --work narr [--gap 0.7 --tail 1.3] [--keep]

New Japanese narration uses standard 1.0x playback (raw voice x1.1). Other languages default to normal (raw x0.88).
Saved projects retain their pace. Use --factor 1 for an input already spoken at the intended speed.

Needs: python 3.9+, numpy, ffmpeg (or imageio-ffmpeg), node (render.mjs reads the HTML timing).
Backends: edge needs `pip install edge-tts`; openai needs OPENAI_API_KEY; azure needs AZURE_SPEECH_KEY + AZURE_SPEECH_REGION;
voicevox needs a running engine (VOICEVOX_URL, default http://127.0.0.1:50021). See references/tts-backends.md.
"""
import argparse, concurrent.futures as cf, hashlib, json, os, re, shutil, subprocess, sys, tempfile, unicodedata, urllib.error, urllib.request, wave
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import HERE, SKILL, setup_stdio, ffmpeg_or_exit, run_ffmpeg, local_input  # noqa: E402

setup_stdio()
SR = 48000
CJK_LANGS = ('ja', 'zh', 'ko')
SEC_PER_CHAR = 0.13   # CJK, the voice's own speed (before --pace)
SEC_PER_WORD = 0.40   # Latin scripts, the voice's own speed (before --pace)
SEC_PER_LINE = 1.0    # pause between lines
PACE = {'fast': 1.0, 'normal': 0.88, 'slow': 0.80}   # historical presets, measured against raw speech
JAPANESE_STANDARD = 1.1

DEFAULT_VOICES = {
    'edge': {'ja': 'ja-JP-NanamiNeural', 'en': 'en-US-AriaNeural', 'zh': 'zh-CN-XiaoxiaoNeural', 'ko': 'ko-KR-SunHiNeural',
             'es': 'es-ES-ElviraNeural', 'fr': 'fr-FR-DeniseNeural', 'de': 'de-DE-KatjaNeural', 'pt': 'pt-BR-FranciscaNeural', 'it': 'it-IT-ElsaNeural'},
    'openai': {'*': 'alloy'},
}
DEFAULT_VOICES['azure'] = DEFAULT_VOICES['edge']


def is_cjk(lang):
    return (lang or 'en').lower()[:2] in CJK_LANGS


def default_voice(backend, lang):
    d = DEFAULT_VOICES.get(backend, {})
    return d.get((lang or 'en').lower()[:2]) or d.get('*')


# ------------------------------------------------------------------ HTML timing via render.mjs
def html_timing(html, strip_fit=False):
    """Read the scene/line timing with render.mjs check. strip_fit=True reads the raw values, ignoring any FIT block."""
    ffmpeg_or_exit()
    html = Path(html).resolve()
    with tempfile.TemporaryDirectory() as work:
        out = Path(work) / 'timing.json'
        tmp = None
        try:
            if strip_fit:
                source = re.sub(r'/\*FIT-BEGIN\*/.*?/\*FIT-END\*/', '/*FIT-BEGIN*/const FIT = null;/*FIT-END*/',
                                html.read_text(encoding='utf-8'), flags=re.S)
                with tempfile.NamedTemporaryFile('w', suffix='.html', dir=html.parent, encoding='utf-8', delete=False) as f:
                    tmp = f.name
                    f.write(source)
            result = subprocess.run(['node', os.path.join(HERE, 'render.mjs'), 'check', tmp or html, '--json', out],
                                    capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode or not out.is_file():
                sys.exit('render.mjs check failed. Review the local scene and timing diagnostics.')
            return json.loads(out.read_text(encoding='utf-8'))
        finally:
            if tmp:
                Path(tmp).unlink(missing_ok=True)


# ------------------------------------------------------------------ readings / text normalization
def load_readings(paths):
    pairs = []
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        for ln in open(p, encoding='utf-8-sig'):
            ln = ln.rstrip('\r\n')
            if not ln.strip() or ln.lstrip().startswith('#') or '\t' not in ln:
                continue
            a, b = ln.split('\t', 1)
            pairs.append((a.strip(), b.strip()))
    # later files (per-project additions) win; longer surface forms are applied first
    seen, uniq = set(), []
    for a, b in reversed(pairs):
        if a not in seen:
            seen.add(a); uniq.append((a, b))
    return sorted(uniq, key=lambda x: -len(x[0]))


def to_tts(text, readings, lang):
    s = unicodedata.normalize('NFKC', text)

    def pad(m, b):
        # surround a replaced Latin word with spaces only where it touches other ASCII text (no stray pauses next to CJK)
        src = m.string
        l = src[m.start() - 1] if m.start() else ''
        r = src[m.end()] if m.end() < len(src) else ''
        return (' ' if l and l.isascii() and not l.isspace() else '') + b + (' ' if r and r.isascii() and not r.isspace() else '')

    for a, b in readings:
        if re.match(r'^[A-Za-z0-9 .+\-]+$', a):
            s = re.sub(r'(?<![A-Za-z0-9])' + re.escape(a) + r'(?![A-Za-z0-9])', lambda m, b=b: pad(m, b), s)
        else:
            s = s.replace(a, b)
    if (lang or 'en').lower()[:2] == 'ja':
        s = s.replace('／', '、').replace('/', '、').replace('｜', '、').replace('→', '、').replace('〜', 'から').replace('~', 'から').replace('%', 'パーセント')
        s = re.sub(r'[「」『』]', '', s)
        s = re.sub(r'\s+', ' ', s).strip()
        s = re.sub(r' ?([、。！？]) ?', r'\1', s)
    else:
        s = s.replace('→', ', ').replace('->', ', ').replace('|', ', ')
        s = re.sub(r'\s+', ' ', s).strip()
    return s


def nchars(s):
    return len(re.sub(r'[\s、。，．・：；！？「」『』（）()…\-,.!?:;"\']', '', s))


def units(s, lang):
    """Speech-length units: characters for CJK, words otherwise."""
    return max(1, nchars(s)) if is_cjk(lang) else max(1, len(s.split()))


def est(s, lang, factor=1.0):
    """Estimated seconds for one line at the chosen pace (factor < 1 means slower speech)."""
    return (nchars(s) * SEC_PER_CHAR if is_cjk(lang) else len(s.split()) * SEC_PER_WORD) / factor + SEC_PER_LINE


def pace_factor(a, man, lang):
    """Use an explicit raw factor or preset, then the saved project pace, then the language default."""
    if getattr(a, 'factor', None) is not None:
        f, name = float(a.factor), 'custom'
    elif not a.pace and 'pace_factor' in man:
        f, name = float(man['pace_factor']), man.get('pace', 'custom')
    else:
        # Manifests from before pace_factor existed used the original default.
        japanese = lang.lower()[:2] == 'ja'
        name = a.pace or ('standard' if japanese and not man else 'normal')
        if name == 'standard':
            f = JAPANESE_STANDARD if japanese else PACE['normal']
        else:
            f = PACE[name]
    if not 0.5 <= f <= 1.25:
        sys.exit(f'Pace factor {f} is out of range (0.5-1.25).')
    return f, name


def pace_label(name, factor):
    label = 'standard 1.0x' if name == 'standard' else name
    return f'{label} (raw x{factor:g})'


def stretch_file(src, dst, factor):
    """Slow down (or speed up) a WAV without changing its pitch (ffmpeg atempo); output stays 48 kHz mono PCM."""
    if abs(factor - 1.0) < 1e-3:
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copyfile(src, dst)
        return
    with tempfile.TemporaryDirectory(dir=os.path.dirname(dst)) as folder:
        tmp = os.path.join(folder, 'paced.wav')
        run_ffmpeg(['-v', 'error', '-n', *local_input(src), '-filter:a', f'atempo={factor:.4f}',
                    '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_s16le', tmp], check=True)
        os.replace(tmp, dst)


def apply_pace(work, lines, factor, legacy_ok):
    """Write narr/wav/* from narr/raw/* at the given pace. A folder made before pacing existed has no raw/;
    its current wav files are the unstretched originals, so they are kept as raw (legacy_ok)."""
    rawdir, wavdir = os.path.join(work, 'raw'), os.path.join(work, 'wav')
    os.makedirs(rawdir, exist_ok=True); os.makedirs(wavdir, exist_ok=True)
    done, missing = [], []
    for l in lines:
        name = f"{l['scene']}_{l['idx']:02d}.wav"
        raw, out = os.path.join(rawdir, name), os.path.join(wavdir, name)
        if not os.path.exists(raw):
            if legacy_ok and os.path.exists(out):
                shutil.copyfile(out, raw)
            else:
                missing.append(l['key']); continue
        stretch_file(raw, out, factor)
        done.append(l['key'])
    return done, missing


def save_manifest(work, man, factor, name):
    man['pace'], man['pace_factor'] = name, round(factor, 4)
    json.dump(man, open(os.path.join(work, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def selection(lines, only=None):
    keys = set()
    for line in lines:
        scene, idx = line['scene'], line['idx']
        if (not isinstance(scene, str) or not re.fullmatch(r'[\w.-]+', scene) or scene in ('.', '..')
                or type(idx) is not int or idx < 0 or line['key'] != f'{scene}:{idx}'
                or line['key'].casefold() in keys):
            sys.exit('Check scene identifiers and unique per-scene line numbers.')
        keys.add(line['key'].casefold())
    if not lines:
        sys.exit('No narration lines.')
    if only is None:
        return {line['key'] for line in lines}
    selected = [value.strip() for value in only.split(',')]
    if len(selected) != len(set(selected)) or set(selected) - {line['key'] for line in lines}:
        sys.exit('Unknown, empty or duplicate --only key. Check lines.json.')
    return set(selected)


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audio_paths(work, line):
    name = f"{line['scene']}_{line['idx']:02d}.wav"
    return Path(work) / 'raw' / name, Path(work) / 'wav' / name


def applied_options(man, factor=None):
    return dict(voice=man.get('voice') if man.get('voice_set') else None,
                backend=man.get('backend'), lang=man.get('lang'),
                factor=round(man.get('pace_factor', 1) if factor is None else factor, 4))


def audio_row(work, line):
    raw, wav = audio_paths(work, line)
    with wave.open(str(wav), 'rb') as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, SR) or not w.getnframes():
            sys.exit(f"Invalid WAV for {line['key']}")
        duration = w.getnframes() / SR
    return dict(line, file=str(wav), dur=round(duration, 3), raw_sha256=fingerprint(raw), sha256=fingerprint(wav))


def verified_audio(work, lines, accept_legacy=False, retiming=False):
    selection(lines)
    man = json.loads((Path(work) / 'manifest.json').read_text(encoding='utf-8'))
    expected = applied_options(man)
    index = Path(work) / 'audio_lines.json'
    if not index.is_file():
        sys.exit('No audio index. Run synth or split first.')
    saved = json.loads(index.read_text(encoding='utf-8'))
    rows = {item['key']: item for item in saved}
    if len(rows) != len(saved) or set(rows) != {line['key'] for line in lines}:
        sys.exit('Missing, extra or duplicate audio lines. Finish the current cut before fitting.')
    for line in lines:
        key = line['key']
        row = rows[key]
        raw, wav = audio_paths(work, line)
        legacy = accept_legacy and 'sha256' not in row and 'raw_sha256' not in row
        if (any(row.get(k) != line[k] for k in ('tts', 'text', 'scene', 'idx')) or not wav.is_file()
                or (not legacy and not raw.is_file())):
            sys.exit(f'Missing or stale audio for {key}. Review the prepared script and source files.')
        if legacy:
            continue
        actual = row.get('applied', {})
        if any(actual.get(k) != v for k, v in expected.items() if not (retiming and k == 'factor')):
            sys.exit('Voice, language or pace changed. Synthesize or import the new takes, or retime a pace-only edit.')
        current = audio_row(work, line)
        if any(row.get(k) != current[k] for k in ('raw_sha256', 'sha256', 'dur')):
            sys.exit(f'Stale or unverified audio for {key}. Check the script, source and WAV before proceeding.')
        rows[key] = current
    return rows


# ------------------------------------------------------------------ prepare
def cmd_prepare(a):
    os.makedirs(a.work, exist_ok=True)
    tm = html_timing(a.html, strip_fit=True)
    lang = (a.lang or tm.get('lang') or 'en').lower()
    old_mp = os.path.join(a.work, 'manifest.json')
    old_man = json.load(open(old_mp, encoding='utf-8')) if os.path.exists(old_mp) else {}
    backend = a.backend or old_man.get('backend')
    same_route = backend == old_man.get('backend') and lang == old_man.get('lang')
    saved_voice = old_man.get('voice') if same_route and old_man.get('voice_set') else None
    chosen_voice = a.voice or saved_voice
    voice = chosen_voice or default_voice(backend, lang) or ''
    factor, pname = pace_factor(a, old_man, lang)
    base = [] if a.no_default_readings else [os.path.join(SKILL, 'assets', f'readings.{lang[:2]}.tsv')]
    readings = load_readings(base + (a.readings or []))
    lines = []
    for sc in tm['scenes']:
        for ln in sc['lines']:
            lines.append({'key': f"{sc['id']}:{ln['idx']}", 'scene': sc['id'], 'idx': ln['idx'], 'text': ln['text'], 'tts': to_tts(ln['text'], readings, lang)})
    if not lines:
        sys.exit('No narration lines found (SCENES[].narration is empty).')
    prefix = 'batch'
    keys = selection(lines, a.only)
    if a.only is not None:
        lj = os.path.join(a.work, 'lines.json')
        old = {l['key']: l for l in json.load(open(lj, encoding='utf-8'))} if os.path.exists(lj) else {}
        n = 1 + sum(1 for f in os.listdir(a.work) if f.startswith('patch') and f.endswith('_turns.json'))
        prefix = f'patch{n:02d}-'
        for ln in lines:
            if ln['key'] not in keys:
                saved = old.get(ln['key'], {})
                if any(saved.get(k) != ln[k] for k in ('text', 'tts')):
                    sys.exit('Include every changed line in --only, or prepare the full script.')
                ln['batch'] = saved.get('batch')
        todo = [ln for ln in lines if ln['key'] in keys]
    else:
        todo = lines
    batches, cur, cur_sec, cur_chars = [], [], 0.0, 0
    for ln in todo:
        e = est(ln['tts'], lang, factor)
        if cur and (cur_sec + e > a.max_sec or cur_chars + len(ln['tts']) > 17000 or len(cur) >= 380):
            batches.append(cur); cur, cur_sec, cur_chars = [], 0.0, 0
        cur.append(ln); cur_sec += e; cur_chars += len(ln['tts'])
    if cur:
        batches.append(cur)
    manifest = {'title': tm['title'], 'slug': tm['slug'], 'lang': lang, 'voice': voice, 'voice_set': bool(chosen_voice), 'backend': backend, 'pace': pname, 'pace_factor': round(factor, 4), 'batches': []}
    for bi, b in enumerate(batches, 1):
        name = f'{prefix}{bi:02d}' if prefix != 'batch' else f'batch{bi:02d}'
        for ln in b:
            ln['batch'] = name
        turns = [{'speaker': 'host', 'text': ln['tts']} for ln in b]
        json.dump(turns, open(os.path.join(a.work, f'{name}_turns.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        with open(os.path.join(a.work, f'{name}_script.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(ln['tts'] for ln in b) + '\n')
        manifest['batches'].append({'name': name, 'lines': len(b), 'est_sec': round(sum(est(l['tts'], lang, factor) for l in b), 1),
                                    'filename': f"{tm['slug']}-{name}", 'title': f"{tm['title']} narration {bi}"})
    json.dump(lines, open(os.path.join(a.work, 'lines.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(manifest, open(os.path.join(a.work, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    changed = [l for l in lines if l['tts'] != unicodedata.normalize('NFKC', l['text'])]
    print(f"## {tm['title']}: {len(lines)} narration lines, language={lang}, voice={voice or '(set --voice)'}, pace={pace_label(pname, factor)}")
    for b in manifest['batches']:
        print(f"  {b['name']}: {b['lines']} lines, estimated {b['est_sec']} s  (external/batch route: filename={b['filename']})")
    if changed:
        print('## Reading overrides applied. Review lines.json locally for: ' + ', '.join(l['key'] for l in changed))
    if any(re.search(r'[A-Z]{2,}|[A-Za-z]' if lang[:2] == 'ja' else r'[A-Z]{2,}', l['tts']) for l in lines):
        print('Check Latin words or acronyms in lines.json locally before using this voice.')


# ------------------------------------------------------------------ audio helpers
def decode(path):
    raw = subprocess.run([ffmpeg_or_exit(), '-v', 'error', *local_input(path), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def silences(x, min_len=0.22):
    hop = int(SR * 0.01)
    n = len(x) // hop
    fr = x[:n * hop].reshape(n, hop)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    speech = db[db > -60]
    ref = np.percentile(speech, 90) if len(speech) else -20
    thr = max(-55.0, ref - 32.0)
    quiet = db < thr
    runs, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * 0.01 >= min_len:
                runs.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return runs, thr


def trim(seg, thr_db):
    hop = int(SR * 0.01)
    n = len(seg) // hop
    if n == 0:
        return seg
    db = 20 * np.log10(np.sqrt((seg[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-9)
    loud = np.where(db > thr_db)[0]
    if len(loud) == 0:
        return seg
    a = max(0, loud[0] * hop - int(SR * 0.03))
    b = min(len(seg), (loud[-1] + 1) * hop + int(SR * 0.06))
    out = seg[a:b].copy()
    f = int(SR * 0.005)
    if len(out) > 2 * f:
        out[:f] *= np.linspace(0, 1, f); out[-f:] *= np.linspace(1, 0, f)
    return out


def write_wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm)


# ------------------------------------------------------------------ synth backends
def destination(a):
    """Resolve a single permitted route before reading the script or starting workers."""
    if a.backend == 'command':
        if not a.cmd_tpl:
            sys.exit('Supply a trusted local --cmd using {text_file} and {out}.')
        try:
            argv = json.loads(a.cmd_tpl) if a.cmd_tpl.lstrip().startswith('[') else a.cmd_tpl.split()
        except ValueError:
            sys.exit('Check the --cmd JSON argument list.')
        if (not isinstance(argv, list) or not argv or not all(isinstance(v, str) for v in argv)
                or not argv[0] or Path(argv[0]).suffix.lower() in ('.bat', '.cmd')
                or '{text_file}' not in argv[1:] or '{out}' not in argv[1:]
                or any(('{' in v or '}' in v) and v not in ('{voice}', '{text_file}', '{out}') for v in argv)
                or '{' in argv[0]):
            sys.exit('Use a local executable with separate {text_file} and {out} arguments. No inline text.')
        a.command = argv
        return 'command'
    if a.backend != 'voicevox' and not a.allow_online:
        sys.exit('External speech requires approval of the destination, text and cost before --allow-online.')
    if a.backend == 'edge':
        return 'edge'
    if a.backend == 'azure':
        region = os.environ.get('AZURE_SPEECH_REGION', '').lower()
        if not re.fullmatch(r'[a-z0-9-]+', region):
            sys.exit('Set a valid AZURE_SPEECH_REGION.')
        return f'https://{region}.tts.speech.microsoft.com'
    endpoint = (os.environ.get('VOICEVOX_URL', 'http://127.0.0.1:50021') if a.backend == 'voicevox'
                else os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1')).rstrip('/')
    try:
        url = urlsplit(endpoint)
        host = url.hostname
        port = url.port
    except ValueError:
        sys.exit('Check the speech endpoint.')
    if (not host or url.scheme not in ('http', 'https') or url.username is not None or url.query or url.fragment
            or re.search(r'[\s\\#?]', endpoint) or '%' in url.netloc or url.netloc.endswith(':') or port == 0):
        sys.exit('Invalid speech endpoint. Omit credentials, query and fragment.')
    if a.backend == 'voicevox' and host in ('127.0.0.1', 'localhost', '::1'):
        return endpoint
    if url.scheme != 'https' or not a.allow_online:
        sys.exit('Remote speech requires HTTPS and explicit --allow-online approval.')
    if not (a.backend == 'openai' and url.netloc.lower() == 'api.openai.com'):
        if url.netloc.lower() != (a.approved_host or '').lower():
            sys.exit('Check the custom destination and pass its exact --approved-host (including any port).')
    return endpoint


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _http(url, data=None, headers=None, timeout=120, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    handlers = [NoRedirect()]
    if urlsplit(url).hostname in ('127.0.0.1', '::1', 'localhost'):
        handlers.append(urllib.request.ProxyHandler({}))
    try:
        with urllib.request.build_opener(*handlers).open(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'Speech request returned HTTP {e.code}.') from None


def synth_edge(text, voice, a, out):
    try:
        import asyncio, edge_tts
    except ImportError:
        sys.exit('edge-tts is not installed. Run: pip install edge-tts')

    async def go():
        await edge_tts.Communicate(text, voice, rate=a.rate, volume=a.volume, pitch=a.pitch).save(out)
    asyncio.run(go())
    return out


def synth_openai(text, voice, a, out):
    key = os.environ.get('OPENAI_API_KEY')
    if not key:
        sys.exit('OPENAI_API_KEY is not set.')
    base = a.destination
    body = {'model': a.model or 'gpt-4o-mini-tts', 'voice': voice, 'input': text, 'response_format': 'mp3'}
    if a.instructions:
        body['instructions'] = a.instructions
    if a.speed:
        body['speed'] = float(a.speed)
    data = _http(base + '/audio/speech', json.dumps(body).encode(), {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    open(out, 'wb').write(data)
    return out


def synth_azure(text, voice, a, out):
    key = os.environ.get('AZURE_SPEECH_KEY')
    if not key:
        sys.exit('Set AZURE_SPEECH_KEY for the chosen region.')
    if not re.fullmatch(r'[a-zA-Z0-9:._-]+', voice):
        sys.exit('Check the Azure voice name.')
    from xml.sax.saxutils import escape
    lang = '-'.join(voice.split('-')[:2]) or 'en-US'
    ssml = f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='{lang}'><voice name='{voice}'>{escape(text)}</voice></speak>"
    data = _http(a.destination + '/cognitiveservices/v1', ssml.encode('utf-8'),
                 {'Ocp-Apim-Subscription-Key': key, 'Content-Type': 'application/ssml+xml', 'X-Microsoft-OutputFormat': 'audio-24khz-96kbitrate-mono-mp3', 'User-Agent': 'explainer-video'})
    open(out, 'wb').write(data)
    return out


def synth_voicevox(text, voice, a, out):
    from urllib.parse import quote
    base = a.destination
    q = _http(f'{base}/audio_query?speaker={quote(str(voice))}&text={quote(text)}', b'', method='POST')
    if a.speed:
        qj = json.loads(q); qj['speedScale'] = float(a.speed); q = json.dumps(qj).encode()
    wav = _http(f'{base}/synthesis?speaker={quote(str(voice))}', q, {'Content-Type': 'application/json'})
    open(out, 'wb').write(wav)
    return out


def synth_command(text, voice, a, out):
    tf = out + '.txt'
    Path(tf).write_text(text, encoding='utf-8')
    values = {'{text_file}': tf, '{out}': out, '{voice}': voice}
    cmd = [values.get(v, v) for v in a.command]
    result = subprocess.run(cmd, shell=False, capture_output=True)
    if result.returncode != 0 or not os.path.exists(out):
        raise RuntimeError(f'Local command failed ({result.returncode}).')
    return out


BACKENDS = {'edge': (synth_edge, '.mp3'), 'openai': (synth_openai, '.mp3'), 'azure': (synth_azure, '.mp3'), 'voicevox': (synth_voicevox, '.wav'), 'command': (synth_command, '.audio')}


def cmd_synth(a):
    a.destination = destination(a)
    lj = os.path.join(a.work, 'lines.json')
    if not os.path.exists(lj):
        sys.exit('Run `prepare` first (lines.json is missing).')
    lines = json.load(open(lj, encoding='utf-8'))
    man = json.load(open(os.path.join(a.work, 'manifest.json'), encoding='utf-8'))
    lang = man.get('lang', 'en')
    # a voice chosen with `prepare --voice` is kept; otherwise the backend/language default applies
    saved = man.get('voice') if man.get('voice_set') and man.get('backend') in (None, a.backend) else None
    voice = a.voice or saved or default_voice(a.backend, lang)
    if not voice or (a.backend == 'voicevox' and not re.fullmatch('[0-9]+', voice)):
        sys.exit('Set --voice for this backend/language. VOICEVOX needs an approved numeric style ID.')
    if man.get('voice_set') and a.voice and a.voice != man.get('voice'):
        print(f"NOTE: --voice {a.voice} overrides the voice given to prepare ({man.get('voice')}).")
    print(f"voice: {voice} ({a.backend})")
    fn, ext = BACKENDS[a.backend]
    factor, pname = pace_factor(a, man, lang)
    if abs(factor - 1.0) > 1e-3 and (a.speed or (a.rate or '+0%') not in ('+0%', '0%')):
        sys.exit('Choose one pace adjustment. Use --factor 1 to keep the backend speed.')
    print(f'pace: {pace_label(pname, factor)}')
    rawdir = os.path.join(a.work, 'raw'); os.makedirs(rawdir, exist_ok=True)
    wavdir = os.path.join(a.work, 'wav'); os.makedirs(wavdir, exist_ok=True)
    cache_p = os.path.join(a.work, 'synth_cache.json')
    cache = json.load(open(cache_p, encoding='utf-8')) if os.path.exists(cache_p) else {}
    selected = selection(lines, a.only)
    todo = [line for line in lines if line['key'] in selected]

    def key_of(line):
        options = [a.backend, a.destination, voice, a.rate, a.pitch, a.volume, a.model, a.speed,
                   a.instructions, a.cmd_tpl, line['tts']]
        return hashlib.sha256(json.dumps(options, ensure_ascii=False).encode()).hexdigest()

    prev_p = Path(a.work) / 'audio_lines.json'
    previous = {r['key']: r for r in json.loads(prev_p.read_text(encoding='utf-8'))} if prev_p.is_file() else {}
    hits = set()
    for line in lines:
        key = line['key']
        raw, wav = audio_paths(a.work, line)
        item = cache.get(key)
        row = previous.get(key, {})
        owned = (isinstance(item, dict) and raw.is_file() and item.get('sha256') == fingerprint(raw)
                 and (not wav.exists() or (row.get('source') == 'synth' and row.get('sha256') == fingerprint(wav))))
        if owned and item.get('key') == key_of(line):
            hits.add(key)
        elif key not in selected and (raw.exists() or wav.exists() or item or row):
            sys.exit(f'Unselected audio is stale for {key}. Review and include the changed lines.')
        elif not a.force and not owned and (raw.exists() or wav.exists() or item or row):
            sys.exit(f'Unverified recording for {key}. Preserve the original and approve regeneration before --force.')

    def work(line):
        key = line['key']
        raw, _ = audio_paths(a.work, line)
        if not a.force and key in hits:
            return key, cache[key], True
        with tempfile.TemporaryDirectory() as tmp:
            try:
                out = str(Path(tmp) / ('take' + ext))
                fn(line['tts'], voice, a, out)
                x = decode(out)
                if len(x) < SR * 0.2 or not np.isfinite(x).all() or np.max(np.abs(x)) < 1e-4:
                    raise RuntimeError('Invalid or silent clip.')
                write_wav(str(raw), trim(x, -50.0))
            except Exception as error:
                detail = str(error) if isinstance(error, RuntimeError) and str(error).startswith('Speech request returned HTTP') else type(error).__name__
                raise RuntimeError(f'{key}: {detail}. Check the service and local take before retrying.') from None
        return key, dict(key=key_of(line), sha256=fingerprint(raw)), False

    try:
        # Bound in-flight work. A failed request never silently starts another attempt.
        batch_size = max(1, a.jobs)
        with cf.ThreadPoolExecutor(max_workers=batch_size) as ex:
            for offset in range(0, len(todo), batch_size):
                jobs = [ex.submit(work, line) for line in todo[offset:offset + batch_size]]
                errors = []
                for job in jobs:
                    try:
                        key, cache_entry, hit = job.result()
                    except (RuntimeError, SystemExit) as error:
                        errors.append(str(error))
                        continue
                    cache[key] = cache_entry
                    print(f"  {key:8s} {'cached' if hit else 'synth '}")
                if errors:
                    sys.exit(f"ERROR ({a.backend}): {errors[0]}")
    finally:
        Path(cache_p).write_text(json.dumps(cache), encoding='utf-8')

    ready = [line for line in lines if line['key'] in selected or line['key'] in hits]
    _, missing = apply_pace(a.work, ready, factor, legacy_ok=False)
    if missing:
        sys.exit('Missing raw audio. Check the current cut.')
    man.update(voice=voice, voice_set=True, backend=a.backend)
    save_manifest(a.work, man, factor, pname)
    final = [dict(audio_row(a.work, line), applied=applied_options(man), source='synth') for line in ready]
    prev_p.write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding='utf-8')
    if len(ready) != len(lines):
        print('Partial sample only. Finish all lines before fit.')
    lo, hi = (4.0, 12.0) if is_cjk(lang) else (1.2, 4.6)
    bad = 0
    print('line      sec   units/s')
    for e in final:
        ups = units(e['tts'], lang) / e['dur'] if e['dur'] else 0
        flag = '' if lo <= ups <= hi else '  <- unusual pace, check the audio'
        bad += bool(flag)
        print(f"{e['key']:8s} {e['dur']:5.2f}  {ups:5.1f}{flag}")
    print(f"Synthesized {len(todo)} line(s) with {a.backend}/{voice} at pace {pace_label(pname, factor)} -> {prev_p}")
    if bad:
        print('WARNING some lines have an unusual speaking pace; listen to narr/wav/ and re-run with --only KEY --force if needed.')


# ------------------------------------------------------------------ split (external batch audio)
def choose_cuts(runs, n_lines, weights, s0, s1):
    """Pick n_lines-1 silences, close to the character-ratio expectation and preferring long ones (DP)."""
    need = n_lines - 1
    if need <= 0:
        return [], 'ok'
    inner = [r for r in runs if r[0] > s0 + 0.05 and r[1] < s1 - 0.05]
    if len(inner) < need:
        return None, 'too-few'
    long_ = [r for r in inner if r[1] - r[0] >= 0.85]
    if len(long_) == need:
        return [(r[0] + r[1]) / 2 for r in long_], 'ok'
    span = s1 - s0
    cum = np.cumsum(weights)[:-1] / np.sum(weights)
    exp_ = s0 + cum * span
    M = len(inner)
    mids = [(r[0] + r[1]) / 2 for r in inner]
    lens = [r[1] - r[0] for r in inner]
    INF = 1e18
    cost = np.full((need, M), INF)
    back = np.full((need, M), -1, dtype=int)
    for m in range(M):
        cost[0, m] = abs(mids[m] - exp_[0]) / span * 10 - np.log(lens[m] + 0.05)
    for k in range(1, need):
        for m in range(k, M):
            prev = cost[k - 1, :m]
            p = int(np.argmin(prev))
            if prev[p] >= INF:
                continue
            cost[k, m] = prev[p] + abs(mids[m] - exp_[k]) / span * 10 - np.log(lens[m] + 0.05)
            back[k, m] = p
    m = int(np.argmin(cost[need - 1]))
    picks = [m]
    for k in range(need - 1, 0, -1):
        m = back[k, m]
        picks.append(m)
    picks.reverse()
    return [mids[i] for i in picks], 'DP'


def cmd_split(a):
    lines = json.load(open(os.path.join(a.work, 'lines.json'), encoding='utf-8'))
    man = json.load(open(os.path.join(a.work, 'manifest.json'), encoding='utf-8'))
    lang = man.get('lang', 'en')
    factor, pname = pace_factor(a, man, lang)
    print(f'pace: {pace_label(pname, factor)}')
    selection(lines)
    audio = dict(x.split('=', 1) for x in a.audio)
    if len(audio) != len(a.audio) or set(audio) - {line.get('batch') for line in lines}:
        sys.exit('Duplicate or unknown batch. Check the current lines.json.')
    os.makedirs(os.path.join(a.work, 'wav'), exist_ok=True); os.makedirs(os.path.join(a.work, 'raw'), exist_ok=True)
    prev_path = os.path.join(a.work, 'audio_lines.json')
    prev = {l['key']: l for l in json.load(open(prev_path, encoding='utf-8'))} if os.path.exists(prev_path) else {}
    applied = applied_options(man, factor)
    for line in lines:
        if line['batch'] not in audio and line['key'] in prev and prev[line['key']].get('applied') != applied:
            sys.exit('Changed voice, language or pace. Import the full set together, or use pace for a speed change.')
    out, report = [], []
    for bname in sorted(audio):
        bl = [l for l in lines if l.get('batch') == bname]
        if not bl:
            sys.exit(f'No batch named {bname} in lines.json')
        x = decode(audio[bname])
        runs, thr = silences(x)
        total = len(x) / SR
        head = runs[0][1] if runs and runs[0][0] <= 0.02 else 0.0
        tail = runs[-1][0] if runs and runs[-1][1] >= total - 0.02 else total
        skip = a.skip_head
        weights = [units(l['tts'], lang) for l in bl]
        cuts, how = choose_cuts(runs, len(bl) + skip, ([weights[0]] * skip) + weights, head, tail)
        if cuts is None:
            sys.exit(f'{bname}: not enough silent gaps ({len(runs)}). Merge lines or re-synthesize this batch.')
        bounds = ([head] + cuts + [tail])[skip:]
        for k, l in enumerate(bl):
            seg = trim(x[int(bounds[k] * SR):int(bounds[k + 1] * SR)], thr)
            name = f"{l['scene']}_{l['idx']:02d}.wav"
            f = os.path.join(a.work, 'wav', name)
            write_wav(os.path.join(a.work, 'raw', name), seg)
            stretch_file(os.path.join(a.work, 'raw', name), f, factor)
            with wave.open(f, 'rb') as w:
                dur = w.getnframes() / w.getframerate()
            out.append(dict(audio_row(a.work, l), applied=applied, source='recording'))
            report.append((l['key'], bname, how, dur, units(l['tts'], lang) / dur if dur > 0 else 0))
    merged = dict(prev)
    merged.update({l['key']: l for l in out})
    order = [l['key'] for l in lines]
    final = [merged[k] for k in order if k in merged]
    missing = [k for k in order if k not in merged]
    json.dump(final, open(prev_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    save_manifest(a.work, man, factor, pname)
    if missing:
        print('WARNING no audio yet for: ' + ', '.join(missing))
    lo, hi = (4.0, 12.0) if is_cjk(lang) else (1.2, 4.6)
    print('line          batch     cut     sec   units/s')
    bad = 0
    for key, b, how, dur, ups in report:
        flag = '' if lo <= ups <= hi else '  <- cut may be wrong'
        bad += bool(flag)
        print(f'{key:12s}  {b:8s}  {how:6s} {dur:5.2f}  {ups:5.1f}{flag}')
    print(f"Split {len(out)} lines -> {prev_path}")
    if bad:
        print('WARNING some lines have an extreme pace. Compare against the script; re-synthesize that batch or check --skip-head.')


# ------------------------------------------------------------------ pace (no TTS call)
def cmd_pace(a):
    man_p = os.path.join(a.work, 'manifest.json')
    man = json.load(open(man_p, encoding='utf-8'))
    lines = json.load(open(os.path.join(a.work, 'lines.json'), encoding='utf-8'))
    lang = man.get('lang', 'en')
    if not a.pace and a.factor is None:
        sys.exit('Choose a --pace preset or a raw --factor (0.5-1.25).')
    factor, pname = pace_factor(a, man, lang)
    verified_audio(a.work, lines, a.accept_legacy, retiming=True)
    saved = json.loads((Path(a.work) / 'audio_lines.json').read_text(encoding='utf-8'))
    sources = {r['key']: r.get('source', 'recording') for r in saved}
    legacy = a.accept_legacy and 'pace_factor' not in man
    if not legacy and any(not audio_paths(a.work, line)[0].is_file() for line in lines):
        sys.exit('Missing raw takes. Do not stretch paced audio twice.')
    done, missing = apply_pace(a.work, lines, factor, legacy_ok=legacy)
    if missing:
        sys.exit('No raw audio for: ' + ', '.join(missing) + '. Run synth (or split) first.')
    save_manifest(a.work, man, factor, pname)
    ap_p = os.path.join(a.work, 'audio_lines.json')
    out = [dict(audio_row(a.work, line), applied=applied_options(man), source=sources[line['key']]) for line in lines]
    json.dump(out, open(ap_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tot = sum(e['dur'] for e in out)
    print(f'Pace {pace_label(pname, factor)}: {len(done)} line(s) rewritten without calling TTS; narration total {tot:.1f} s.')
    print('Next: fit -> render (mp4) -> mix. The timing in the HTML changes, so fit and the render must be re-run.')
    lo, hi = (3.5, 12.0) if is_cjk(lang) else (1.0, 4.6)
    for e in out:
        ups = units(e['tts'], lang) / e['dur'] if e['dur'] else 0
        if not lo <= ups <= hi:
            print(f"  {e['key']:8s} {ups:5.1f} units/s  <- unusual pace, listen to this line")


# ------------------------------------------------------------------ fit
def cmd_fit(a):
    prepared = json.loads((Path(a.work) / 'lines.json').read_text(encoding='utf-8'))
    al = verified_audio(a.work, prepared)
    tm = html_timing(a.html, strip_fit=True)
    current = [(f"{sc['id']}:{ln['idx']}", ln['text']) for sc in tm['scenes'] for ln in sc['lines']]
    if current != [(line['key'], line['text']) for line in prepared]:
        sys.exit('The HTML narration changed. Run prepare and review the affected lines before fit.')
    if min(a.gap, a.tail) < 0:
        sys.exit('Use nonnegative gaps and tails.')
    fit, place, scenes_out, sfx_out, T = {}, [], [], [], 0.0
    for sc_idx, sc in enumerate(tm['scenes']):
        lines = []
        prev_end = None
        for ln in sc['lines']:
            key = f"{sc['id']}:{ln['idx']}"
            if key not in al:
                sys.exit(f'No audio for {key}. Run synth (or split) again.')
            d = al[key]['dur']
            at = ln['at'] if prev_end is None else (max(ln['at'], prev_end + a.gap) if a.keep else prev_end + a.gap)
            at = round(at, 2)
            lines.append({'at': at, 'dur': round(d, 3)})
            prev_end = at + d
            place.append({'key': key, 'scene': sc['id'], 'idx': ln['idx'], 'start': round(T + at, 3), 'dur': round(d, 3), 'file': al[key]['file'], 'sha256': al[key]['sha256'], 'text': ln['text']})
        tail = max(a.tail, float(sc.get('hold') or 0))
        need = (prev_end + tail) if prev_end is not None else sc['duration']
        dur = round(max(sc['duration'], need) if a.keep or prev_end is None else need, 2)
        fit[sc['id']] = {'duration': dur, 'lines': lines}
        scenes_out.append({'id': sc['id'], 'title': sc['title'], 'start': round(T, 3), 'duration': dur})
        if sc_idx > 0 and sc.get('transitionSfx', True) is not False:
            sfx_out.append({'t': round(T, 3), 'kind': 'whoosh', 'gain': 0.75, 'scene': sc['id'], 'auto': True})
        for ev in (sc.get('rawSfx') or []):
            at_raw = ev.get('at', 0)
            if isinstance(at_raw, str) and at_raw.startswith('L') and at_raw[1:].isdigit():
                li = int(at_raw[1:])
                sec = lines[li]['at'] if 0 <= li < len(lines) else 0.0
            else:
                try:
                    sec = float(at_raw or 0.0)
                except (TypeError, ValueError):
                    sec = 0.0
                if sec > dur:
                    clamped = max(0.0, dur - 0.12)
                    print(f"WARNING SFX cue '{ev.get('kind') or 'pop'}' at {sec:.2f}s in {sc['id']} exceeds fitted duration {dur:.2f}s (prefer 'L0'/'L1' anchors); clamped to {clamped:.2f}s")
                    sec = clamped
            sec = max(0.0, min(max(0.0, dur - 0.12), sec))
            sfx_out.append({'t': round(T + sec, 3), 'kind': ev.get('kind') or 'pop', 'gain': float(ev.get('gain', 1.0)), 'scene': sc['id']})
        T += dur
    sfx_out.sort(key=lambda x: x['t'])
    fitobj = {'source': 'narration', 'gap': a.gap, 'tail': a.tail, 'mode': 'keep' if a.keep else 'tight', 'scenes': fit}
    s = open(a.html, encoding='utf-8').read()
    if (s.count('/*FIT-BEGIN*/') != 1 or s.count('/*FIT-END*/') != 1
            or s.index('/*FIT-BEGIN*/') > s.index('/*FIT-END*/')):
        sys.exit('The HTML has no /*FIT-BEGIN*/ ... /*FIT-END*/ block (rebuild it from the template).')
    s = re.sub(r'/\*FIT-BEGIN\*/.*?/\*FIT-END\*/', lambda m: '/*FIT-BEGIN*/const FIT = ' + json.dumps(fitobj, ensure_ascii=False) + ';/*FIT-END*/', s, flags=re.S)
    open(a.html, 'w', encoding='utf-8').write(s)
    json.dump({'total': round(T, 3), 'lines': place, 'scenes': scenes_out, 'sfx': sfx_out}, open(os.path.join(a.work, 'placement.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'Timing fitted to the narration audio (total {T:.1f} s)')
    for sc in tm['scenes']:
        f = fit[sc['id']]
        print(f"  {sc['id']:5s} {sc['duration']:5.1f}s -> {f['duration']:5.1f}s  line starts {[l['at'] for l in f['lines']]}")


def add_pace_options(p):
    p.add_argument('--pace', choices=['standard', *sorted(PACE)],
                   help='standard (Japanese raw x1.1, others x0.88), fast (x1), normal (x0.88), slow (x0.80)')
    p.add_argument('--factor', type=float, help='raw-voice multiplier 0.5-1.25 (overrides --pace)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('prepare'); p.add_argument('--html', required=True); p.add_argument('--work', required=True)
    p.add_argument('--lang', help='override VIDEO.lang (ja, en, zh, ko, es, ...)'); p.add_argument('--readings', action='append', help='extra readings TSV (surface<TAB>reading); overrides the defaults')
    p.add_argument('--backend', choices=sorted(BACKENDS), help='only used to choose the default voice'); p.add_argument('--voice')
    p.add_argument('--max-sec', type=float, default=140, help='batch size for the external/batch route'); p.add_argument('--only', help='prepare only these lines, e.g. s2:1,s3:0')
    p.add_argument('--no-default-readings', action='store_true')
    add_pace_options(p)
    p = sub.add_parser('synth'); p.add_argument('--work', required=True); p.add_argument('--backend', choices=sorted(BACKENDS), required=True)
    p.add_argument('--allow-online', action='store_true', help='approved external synthesis only')
    p.add_argument('--approved-host', help='exact authorized custom HTTPS host, including any port')
    p.add_argument('--voice'); p.add_argument('--rate', default='+0%', help='edge: speaking rate such as +10%% or -10%%'); p.add_argument('--pitch', default='+0Hz'); p.add_argument('--volume', default='+0%')
    p.add_argument('--model', help='openai: model (default gpt-4o-mini-tts)'); p.add_argument('--instructions', help='openai gpt-4o-mini-tts: tone/style instructions'); p.add_argument('--speed', help='openai/voicevox speed multiplier')
    p.add_argument('--cmd', dest='cmd_tpl', help='local command argument list with {text_file} {out} and optional {voice}'); p.add_argument('--jobs', type=int, default=1)
    p.add_argument('--only', help='synthesize only these line keys, e.g. s2:1,s3:0'); p.add_argument('--force', action='store_true', help='ignore the cache')
    add_pace_options(p)
    p = sub.add_parser('split'); p.add_argument('--work', required=True); p.add_argument('--audio', nargs='+', required=True); p.add_argument('--skip-head', type=int, default=0)
    add_pace_options(p)
    p = sub.add_parser('pace'); p.add_argument('--work', required=True); add_pace_options(p)
    p.add_argument('--accept-legacy', action='store_true', help='only after verifying pre-hash audio in a working copy')
    p = sub.add_parser('fit'); p.add_argument('--html', required=True); p.add_argument('--work', required=True)
    p.add_argument('--gap', type=float, default=0.7); p.add_argument('--tail', type=float, default=1.3); p.add_argument('--keep', action='store_true', help='never make line starts/scene durations shorter than the HTML values')
    a = ap.parse_args()
    {'prepare': cmd_prepare, 'synth': cmd_synth, 'split': cmd_split, 'pace': cmd_pace, 'fit': cmd_fit}[a.cmd](a)


if __name__ == '__main__':
    main()
