# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Offline Electron scenarios. No remote debugging or input on the user's desktop."""
import argparse
import ctypes as c
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from sessions import create_event, event_name, paths, read, require, save, serve, signal, win


def validate(plan):
    steps=plan['steps']
    require(1<=len(steps)<=24,'bad_count')
    for i,s in enumerate(steps):
        op=s['op']
        require(op in ('click','capture','present','absent','pixel','text','fill','valid','reveal'),'bad_operation')
        if op!='capture':
            require(isinstance(s['selector'],str) and 0<len(s['selector'])<=160,'bad_selector')
        if op=='reveal':require(s['selector'] in plan.get('allow',[]),'not_allowed')
        if op=='fill':
            require(isinstance(s['value'],str) and len(s['value'])<=128 and s['selector'] in plan.get('allow',[]),'bad_input')
            require(i+1<len(steps) and steps[i+1]['op']=='valid' and steps[i+1]['selector']==s['selector'],'missing_assertion')
        if op in ('click','pixel'):
            require(s['selector'] in plan.get('allow',[]),'not_allowed')
            require(i+1<len(steps) and steps[i+1]['op'] in ('present','absent','text'),'missing_assertion')
        if op=='pixel':
            require(re.fullmatch('[0-9a-fA-F]{6}',s['value']),'bad_color')


def movie(folder, frames, out):
    exe=shutil.which('ffmpeg')
    require(exe and len(frames)>=2,'recording_unavailable')
    lines=[]
    for i,f in enumerate(frames):
        require(f['name']==f'v{i}.png','bad_frame')
        delay=(frames[i+1]['time']-f['time'])/1000 if i+1<len(frames) else .5
        lines.extend([f"file 'v{i}.png'",f'duration {max(.04,delay):.3f}'])
    (folder/'list.txt').write_text('\n'.join(lines+[lines[-2]]),encoding='ascii')
    subprocess.run([exe,'-loglevel','error','-nostdin','-f','concat','-safe','1','-i','list.txt',
                    '-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2,fps=12','-threads','2','-c:v','libx264',
                    '-pix_fmt','yuv420p','-movflags','+faststart',str(out/'session.mp4')],
                   cwd=folder,check=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)


def execute(case,exe,out,lock):
    validate(case)
    width,height=case['size']
    require(all(type(n)==int and 200<=n<=3000 for n in (width,height)),'bad_size')
    scale=case.get('scale',1)
    require(scale in (1,1.25,1.5,2),'bad_scale')
    src=Path(case['site']).resolve(strict=True)
    require(src.is_dir() and (src/'index.html').is_file(),'missing_index')
    out.mkdir()
    with tempfile.TemporaryDirectory(prefix='desktop-journey-') as tmp:
        base=Path(tmp)/uuid.uuid4().hex
        base.mkdir()
        (base/'profile').mkdir()
        assets={}
        for f in src.rglob('*'):
            if not f.is_file() or f.suffix.lower() not in {'.html','.js','.css','.png','.svg','.woff2'}:
                continue
            require(f.resolve().is_relative_to(src) and len(assets)<500,'unsafe_asset')
            key=f.relative_to(src).as_posix()
            target=base/'site'/key
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,target)
            assets[key]=hashlib.sha256(target.read_bytes()).hexdigest()
        if 'pinned' in case:require(case['pinned']==assets,'assets_changed')
        title='Test '+base.name
        save(base/'job.json',dict(title=title,width=width,height=height,steps=case['steps'],
                                  assets=list(assets),scale=scale,video=case.get('video',False)))
        args=['--user-data-dir='+str(base/'profile'),'--disable-background-networking',
              '--disable-component-update',str(paths/'drivers/journey.cjs')]
        serve(base,dict(web='electron',journey=True,exe=str(exe),cwd=str(base),
                        args=args,title=title,allow=[],capture=True),lock)
        run=read(base/'run.json')
        if not run['ok'] and (base/'progress.json').exists():
            try:
                run['progress']=read(base/'progress.json')
            except (OSError,ValueError):
                pass
        if (base/'failed').exists():
            detail=(base/'failed').read_text(encoding='utf8')
            if re.fullmatch('[a-z_0-9]+',detail):
                run['detail']=detail
        save(out/'run.json',run)
        require(run['ok'] and run['separate'] and run['closed'] and run['exited']
                and not run['forced_exits'] and not run['foreground_hits'],run.get('detail',run.get('error','unsafe')))
        result=read(base/'result.json')
        require(len(result['steps'])==len(case['steps']),'incomplete')
        gallery=[]
        for i,step in enumerate(result['steps']):
            pixels=(base/f'{i}.png').read_bytes()
            require(pixels.startswith(b'\x89PNG\r\n\x1a\n') and step['size']==[width,height]
                    and abs(step['scale']-scale)<.01,f"viewport_mismatch_{step['size']}_{step['scale']}")
            step['pixels']=struct.unpack('>II',pixels[16:24])
            step['sha256']=hashlib.sha256(pixels).hexdigest()
            (out/f'{i}.png').write_bytes(pixels)
            gallery.append(f'<figure>{i+1} · {escape(step["op"])}<br><a href="{i}.png"><img width="100%" src="{i}.png"></a></figure>')
        if case.get('video'):
            movie(base,result['frames'],out)
        save(out/'trace.json',dict(result,assets=assets,plan=hashlib.sha256(json.dumps(case['steps'],sort_keys=True).encode()).hexdigest()))
        (out/'index.html').write_text('<meta charset="utf-8"><style>body{font:18px system-ui;max-width:1100px;margin:auto}</style>'+
            ('<video controls width="100%" src="session.mp4"></video>' if case.get('video') else '')+''.join(gallery),encoding='utf8')
        return dict(steps=len(result['steps']),samples=run['samples'],session=base.name,
                    started=run['started'],finished=run['finished'],size=step['size'],scale=step['scale'],pixels=step['pixels'])


def main(argv):
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--electron',required=True,type=Path)
    p.add_argument('--cases',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--allow-capture',required=True,action='store_true')
    p.add_argument('--parallel',action='store_true')
    a=p.parse_args(argv)
    exe=a.electron.resolve(strict=True)
    require(exe.name.lower()=='electron.exe' and c.sizeof(c.c_void_p)==8,'bad_host')
    cases=read(a.cases)
    require(isinstance(cases,list) and 1<=len(cases)<=12,'bad_cases')
    for case in cases:validate(case)
    out=a.out.resolve()
    out.mkdir(parents=True)
    lock=create_event(None,True,False,event_name)
    try:
        require(lock and c.get_last_error()!=183,'busy')
        def job(idx):
            require(win.wait(lock,0)==258,'stopped')
            try:
                return execute(cases[idx],exe,out/str(idx),lock)
            except Exception:
                signal(lock)
                raise
        with ThreadPoolExecutor(max_workers=2 if a.parallel else 1) as pool:
            rows=list(pool.map(job,range(len(cases))))
        save(out/'summary.json',rows)
        print(json.dumps(dict(ok=True,out=str(out),runs=rows)))
        return 0
    finally:
        if lock:win.release(lock)
