# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Run reviewed offline HTML fixtures inside isolated Electron or WebView2 windows."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import uuid

from matrix import SIZE
from regression import analyze, publish
from sessions import paths, read, require, save, serve


def compile_host(sdk, folder):
    fx = Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319'
    exe = folder/'WebLayout.exe'
    refs = ['Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll']
    for lib in refs+['WebView2Loader.dll']:
        shutil.copyfile(sdk/lib,folder/lib)
    cmd = [fx/'csc.exe','/nologo','/target:winexe','/platform:x64','/codepage:65001',
           '/r:System.Drawing.dll','/r:System.Windows.Forms.dll','/r:System.Web.Extensions.dll',
           *['/r:'+lib for lib in refs],paths/'drivers/WebLayout.cs']
    proc = subprocess.run(cmd,cwd=folder,timeout=30,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    require(not proc.returncode and exe.exists(),'webview_build_failed')
    return exe


def validate(steps, grants):
    require(isinstance(steps,list) and len(steps)<=20,'bad_steps')
    for i,s in enumerate(steps):
        op,key = s.get('op'),s.get('id')
        require(op in ('click','input','assert') and isinstance(key,str) and
                re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]{0,63}',key),'bad_step')
        require(set(s)==({'op','id'} if op=='click' else {'op','id','value'})
                and isinstance(s.get('value',''),str) and len(s.get('value',''))<=256,'bad_value')
        require(op=='assert' or op+':'+key in grants,'not_allowed')
        if op=='click':
            require(i+1<len(steps) and steps[i+1].get('op')=='assert','missing_postcondition')


def shot(host, engine, content, size, plan, folder, out):
    key = uuid.uuid4().hex
    base = folder/key
    base.mkdir()
    (base/'profile').mkdir()
    width,height = map(int,size.split('x'))
    title = 'Layout '+key
    save(base/'job.json',dict(width=width,height=height,title=title))
    policy = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none'"
    html = '<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="'+policy+'">'
    (base/'ui.html').write_text(html+content,encoding='utf8')
    check = (paths/'drivers/web-check.js').read_text(encoding='utf8')
    for name,steps in [('inspect',plan),('verify',[])]:
        (base/(name+'.js')).write_text('('+check+')('+json.dumps(steps)+')',encoding='utf8')
    args = []
    if engine=='electron':
        args = ['--user-data-dir='+str(base/'profile'),'--disable-background-networking',
                '--disable-component-update',str(paths/'drivers/web-electron.cjs')]
    serve(base,dict(web=engine,exe=str(host),cwd=str(base),args=args,title=title,allow=[],capture=True))
    run = read(base/'run.json')
    run['commands'] = len(plan) if run['ok'] else None
    run['web_actions'] = [s['op']+':'+s['id'] for s in plan if s['op']!='assert']
    save(out/(size+'.run.json'),run)
    require(run['ok'] and run['separate'] and run['samples'] and run['closed'] and run['exited']
            and not run['foreground_hits'] and not run['forced_exits'],run.get('error','unsafe_session'))
    result = read(base/'result.json')
    require(result['ok'] and result['size']==[width,height] and
            result['steps']==[dict(op=s['op'],id=s['id']) for s in plan],'unexpected_result')
    data = (base/'image.png').read_bytes()
    require(data.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>II',data[16:24])==(width,height),
            'unexpected_png_size')
    (out/(size+'.png')).write_bytes(data)
    version = result.get('version') or (base/'version').read_text(encoding='utf8')
    return dict(size=result['size'],engine=engine,version=version,session=key,steps=result['steps'],
                source=hashlib.sha256(content.encode()).hexdigest(),
                sha256=hashlib.sha256(data).hexdigest(),nodes={n['id']:n for n in result['nodes']})


def main(argv):
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--electron',type=Path)
    group.add_argument('--webview2-sdk',type=Path)
    p.add_argument('--html',type=Path,required=True)
    p.add_argument('--compare-html',type=Path)
    p.add_argument('--sizes',nargs='+',required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plan',type=Path)
    p.add_argument('--allow',action='append',default=[])
    p.add_argument('--allow-capture',action='store_true',required=True)
    a = p.parse_args(argv)
    require(os.name=='nt' and ctypes.sizeof(ctypes.c_void_p)==8,'requires_windows_x64')
    require(len(set(a.sizes))==len(a.sizes)<=12 and all(SIZE.fullmatch(s) and
            all(160<=int(n)<=4096 for n in s.split('x')) for s in a.sizes),'bad_sizes')
    plan = read(a.plan) if a.plan else []
    validate(plan,a.allow)
    engine = 'electron' if a.electron else 'webview2'
    sources = [a.html]+([a.compare_html] if a.compare_html else [])
    require(all(f.suffix.lower()=='.html' and f.stat().st_size<=500000 for f in sources),'bad_html')
    contents = [f.read_text(encoding='utf-8-sig') for f in sources]
    phases,counts = {},{}
    out = a.out.resolve()
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='desktop-web-') as tmp:
        folder = Path(tmp)
        host = a.electron.resolve(strict=True) if a.electron else compile_host(a.webview2_sdk,folder)
        require(host.name.lower() in ('electron.exe','weblayout.exe'),'bad_host')
        for phase,content in zip(('before','after'),contents):
            dest = out/phase
            dest.mkdir()
            frames = {}
            for size in a.sizes:
                frames[size] = shot(host,engine,content,size,plan,folder,dest)
            phases[phase] = frames
            counts[phase] = analyze(frames,phases['before'][a.sizes[0]]['nodes'])
            for frame in frames.values():
                for node in frame['nodes'].values():
                    for kind in ('clipped','covered'):
                        if node[kind]:
                            frame['issues'].append(dict(kind=kind,id=node['id'],label=node['name'],other=''))
                            counts[phase]+=1
            publish(out,phases,counts,False)
    clean = counts[phase]==0
    print(json.dumps(dict(ok=clean,engine=engine,counts=counts,report=str(out/'index.html'))))
    return 0 if clean else 3
