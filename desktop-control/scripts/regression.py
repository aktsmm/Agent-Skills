# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Isolated Tk or EXE layout checks. Only a reviewed Tk source pair can write code."""
import argparse
import hashlib
from html import escape
from itertools import combinations
import json
from pathlib import Path
import tempfile

from matrix import SIZE, checked, digest, run
from sessions import read, require, save
from visual import load


def controls(nodes):
    return [n for n in nodes.values() if n['actions'] and n['visible']]


def findings(reference, nodes, size):
    issues = []
    def flag(kind, n, other=''):
        issues.append(dict(kind=kind, id=n['id'], label=n['name'] or n['id'], other=other))

    # Aliases survive reparenting. Only use caption fallback when unambiguous.
    matched = set()
    for ref in controls(reference):
        n = nodes.get(ref['id'])
        def same(item):
            return item and (item['role'], item['name']) == (ref['role'], ref['name'])
        if not same(n) and ref['name']:
            candidates = [x for x in nodes.values() if same(x)]
            if len(candidates) == 1:
                n = candidates[0]
        if not same(n) or n['id'] in matched:
            flag('unmatched', ref)
        elif not n['visible']:
            flag('hidden', ref)
        else:
            matched.add(n['id'])

    active = controls(nodes)
    for n in active:
        if min(n['size']) <= 1 or (n['role'].lower().endswith('button') and
                any(x < y for x, y in zip(n['size'], n['requested']))):
            flag('undersized', n)
        parent = n['parent']
        seen = set()
        while True:
            require(parent not in seen, 'invalid_tree')
            seen.add(parent)
            box = nodes.get(parent, dict(xy=[0, 0], size=size))
            if any(x < start or x+w > start+length for x,w,start,length in
                   zip(n['xy'], n['size'], box['xy'], box['size'])):
                flag('outside', n)
                break
            if parent not in nodes or parent == '.':
                break
            parent = box['parent']
    for a,b in combinations(active, 2):
        if all(x < y+h and y < x+w for x,w,y,h in zip(a['xy'],a['size'],b['xy'],b['size'])):
            flag('overlap', a, b['name'] or b['id'])
    return issues


def capture(factory, sizes, folder, baseline=None):
    folder.mkdir()
    initial = digest(factory)
    frames = {}
    for size in sizes:
        require(digest(factory) == initial, 'factory_changed')
        session = run(factory, size, capture=True)
        image, nodes, pixels = load(Path(session['record']))
        actual = [image['width'], image['height']]
        require(session['size'] == actual and (size == 'default' or size == '%dx%d' % tuple(actual)),
                'unexpected_size')
        if baseline:
            require(actual == baseline[size]['size'], 'size_changed')
        (folder / (size+'.png')).write_bytes(pixels)
        frames[size] = dict(size=actual, record=session['record'], sha256=image['sha256'],
                            session=session['session'], samples=session['samples'],
                            foreground_hits=session['foreground_hits'], nodes=nodes)
    require(digest(factory) == initial, 'factory_changed')
    return frames


def capture_exe(exe, sizes, folder, title, render, baseline=None):
    folder.mkdir()
    initial = digest(exe)
    frames = {}
    for size in sizes:
        require(digest(exe) == initial, 'build_changed')
        args = ['launch','--exe',str(exe),'--title',title,'--allow-capture','--workdir',str(folder)]
        if render:
            args.append('--wpf-render')
        if size != 'default':
            args.extend(['--client-size',size])
        result = checked(*args)
        base = Path(result['evidence'])
        key = result['session']
        try:
            shot = checked('capture','--session',key)
        finally:
            if not (base/'run.json').exists():
                checked('close','--session',key)
        session = read(base/'run.json')
        require(session['ok'] and session['closed'] and session['exited'] and session['separate']
                and session['samples'] and not session['foreground_hits'] and not session['forced_exits']
                and session['capture'] and not session['allow'], 'unsafe_run')
        data = shot['results'][0]['data']
        actual = data['size']
        require(session['size'] == actual and (size=='default' or size=='%dx%d' % tuple(actual)),
                'unexpected_size')
        if baseline:
            require(actual == baseline[size]['size'], 'size_changed')
        pixels = (base/(shot['request']+'.png')).read_bytes()
        require(hashlib.sha256(pixels).hexdigest()==data['sha256'], 'image_changed')
        (folder/(size+'.png')).write_bytes(pixels)
        frames[size] = dict(size=actual, record=str(base/(shot['request']+'.json')), session=key,
                            sha256=data['sha256'], build=initial, samples=session['samples'],
                            foreground_hits=session['foreground_hits'], nodes={n['id']:n for n in data['nodes']})
    require(digest(exe) == initial, 'build_changed')
    return frames


def analyze(frames, ref):
    for frame in frames.values():
        frame['issues'] = findings(ref, frame['nodes'], frame['size'])
    return sum(len(x['issues']) for x in frames.values())


def publish(out, phases, counts, applied):
    save(out/'report.json', dict(counts=counts, applied=applied, phases=phases))
    page = ['''<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Desktop Control | Layout QA</title><style>
body{font:16px/1.6 system-ui;background:#edf3f6;color:#163145;max-width:1440px;margin:auto;padding:3%}
section{display:flex;gap:16px}article{background:white;border-radius:12px;padding:16px;flex:1;min-width:0;overflow-wrap:anywhere}
img{display:block;width:100%;margin:12px auto}b{color:#006656}
@media(max-width:760px){section{display:block}}</style>
<b>DESKTOP CONTROL　 /　 Layout QA</b><h1>画面サイズ別の検証</h1>
<p>寸法警告　'''+ ' → '.join(map(str, counts.values())) +
            '　同じ部品をサイズごとに集計。画像を選ぶと原寸で確認できます。</p>']
    for size,frame in phases['before'].items():
        page.append(f"<h2>{size}　{frame['size'][0]} × {frame['size'][1]}</h2><section>")
        for phase, group in phases.items():
            src = f'{phase}/{size}.png'
            label = '基準' if phase == 'before' else '比較'
            page.append(f'<article><b>{label}</b><a href="{src}"><img src="{src}" alt="{label}"></a>')
            for issue in group[size]['issues']:
                page.append('<div>'+escape(' '.join(issue[k] for k in ('kind','label','other')))+'</div>')
            if not group[size]['issues']:
                page.append('寸法警告なし')
            page.append('</article>')
        page.append('</section>')
    (out/'index.html').write_text(''.join(page)+'</html>', encoding='utf8')


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    targets = p.add_mutually_exclusive_group(required=True)
    targets.add_argument('--tk-factory', type=Path)
    targets.add_argument('--exe', type=Path)
    p.add_argument('--compare-exe', type=Path)
    p.add_argument('--title')
    p.add_argument('--wpf-render',action='store_true')
    p.add_argument('--reference', required=True)
    p.add_argument('--sizes', nargs='+', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--allow-capture', action='store_true', required=True)
    p.add_argument('--apply', action='store_true')
    p.add_argument('--source', type=Path)
    p.add_argument('--replacement', type=Path)
    p.add_argument('--sha256', nargs=2)
    a = p.parse_args(argv)
    sizes = [a.reference]+a.sizes
    require(len(set(sizes)) == len(sizes) <= 12 and all(
        s == 'default' or SIZE.fullmatch(s) for s in sizes), 'bad_sizes')
    out = a.out.resolve()
    require(not out.exists(), 'output_exists')
    if a.exe:
        require(a.title and not any((a.source,a.replacement,a.apply,a.sha256)), 'invalid_exe_options')
        builds = [a.exe] + ([a.compare_exe] if a.compare_exe else [])
        require(all(b.is_file() and b.suffix.lower()=='.exe' for b in builds),'invalid_build')
        out.mkdir(parents=True)
        phases, counts = {}, {}
        for phase,build in zip(('before','after'),builds):
            frames = capture_exe(build.resolve(), sizes, out/phase, a.title, a.wpf_render, phases.get('before'))
            phases[phase] = frames
            ref = phases['before'][a.reference]['nodes']
            require(controls(ref), 'empty_reference')
            counts[phase] = analyze(frames, ref)
            publish(out, phases, counts, False)
        clean = not counts[phase]
        print(json.dumps(dict(ok=clean, counts=counts, report=str(out/'index.html'))))
        return 0 if clean else 3
    require(not (a.title or a.compare_exe or a.wpf_render), 'invalid_tk_options')
    factory = a.tk_factory.resolve(strict=True)
    initial = digest(factory)
    require(all(bool(x) == a.apply for x in (a.source,a.replacement,a.sha256)), 'explicit_apply_required')
    if a.apply:
        source = a.source.resolve(strict=True)
        candidate = a.replacement.resolve(strict=True)
        require(source != factory and source != candidate and not a.source.is_symlink()
                and source.suffix == '.py' and source.stat().st_nlink == 1, 'invalid_target')
        original, replacement = source.read_bytes(), candidate.read_bytes()
        require(original != replacement and
                [hashlib.sha256(b).hexdigest() for b in (original,replacement)] == a.sha256,
                'source_or_replacement_changed')
        compile(replacement, str(source), 'exec')
    out.mkdir(parents=True)
    before = capture(factory, sizes, out/'before')
    ref = before[a.reference]['nodes']
    require(controls(ref), 'empty_reference')
    phases = dict(before=before)
    counts = dict(before=analyze(before, ref))
    applied = False
    publish(out, phases, counts, applied)
    require(digest(factory) == initial, 'factory_changed')
    if a.apply:
        require(source.read_bytes() == original and candidate.read_bytes() == replacement, 'source_drift')
    if a.apply and counts['before']:
        require(not before[a.reference]['issues'], 'invalid_reference')
        (out/'original.py.bak').write_bytes(original)
        with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
            staged = Path(tmp)/'candidate'
            staged.write_bytes(replacement)
            require(a.source.resolve(strict=True) == source and source.read_bytes() == original, 'source_drift')
            staged.replace(source)
        applied = True
        save(out/'applied.json', dict(source=str(source), sha256=a.sha256, verified=False))
        after = capture(factory, sizes, out/'after', before)
        require(digest(factory) == initial and source.read_bytes() == replacement, 'verification_drift')
        phases['after'] = after
        counts['after'] = analyze(after, ref)
        publish(out, phases, counts, applied)
        save(out/'applied.json', dict(source=str(source), sha256=a.sha256, verified=not counts['after']))
    clean = not list(counts.values())[-1]
    print(json.dumps(dict(ok=clean, applied=applied, counts=counts, report=str(out/'index.html'))))
    return 0 if clean else 3
