# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Discover supported folders, build disposable snapshots and verify reviewed layout edits."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait
import base64
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import uuid

here=Path(__file__).resolve().parent
cli=here/'desktop.py'
python=[sys.executable,'-X','utf8','-I','-B']
tools={'list_projects':'Detect frameworks of operator-staged application folders.',
       'project_result':'Wait for pending folder operation. Repeat only while pending, never restart the build.',
       'test_project':'Build and test a folder on isolated Windows desktops. Returns diagnostics and PNG. Call before repair.',
       'repair_project':'Apply reviewed layout edits only when baseline defects exist, rebuild, retest and return PNG. Never writes original.'}


def require(ok,error):
    if not ok:raise ValueError(error)


def sha(data):return hashlib.sha256(data).hexdigest()
def read(path):return json.loads(path.read_bytes())
def save(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')


def files(root):
    count=0
    for folder,dirs,names in os.walk(root):
        base=Path(folder)
        dirs[:]=[d for d in dirs if d not in {'.git','node_modules','dist','bin','obj','__pycache__','.venv','.cache'}
                 and not (base/d).is_symlink() and not os.path.isjunction(base/d)]
        for name in names:
            path=base/name
            if path.is_symlink() or not path.is_file():continue
            count+=1
            require(count<=5000,'narrow_folder')
            yield path


def detect(root):
    found=set()
    for p in files(root.resolve(strict=True)):
        if p.suffix.lower() not in {'.py','.cs','.csproj','.xaml'} and p.name!='package.json':continue
        if p.stat().st_size>2000000:continue
        text=p.read_text(encoding='utf-8-sig',errors='replace')
        if p.suffix=='.py' and re.search(r'(?m)^\s*(?:from|import)\s+tkinter\b',text):found.add('tkinter')
        if p.suffix in ('.cs','.csproj','.xaml'):
            if re.search(r'System\.Windows\.Forms|<UseWindowsForms>true',text):found.add('winforms')
            if re.search(r'System\.Windows\.Controls|<UseWPF>true|winfx/2006/xaml/presentation',text):found.add('wpf')
        if p.name=='package.json' and re.search(r'"electron"\s*:',text):found.add('electron')
    return sorted(found)


def snapshot(root):
    return {p.relative_to(root).as_posix():sha(p.read_bytes()) for p in files(root)}


def run(cmd,cwd,log,codes=(0,)):
    env={k:v for k,v in os.environ.items() if k.upper() in {
        'SYSTEMROOT','WINDIR','PATH','PATHEXT','LOCALAPPDATA','APPDATA','TEMP','TMP','USERPROFILE','COMSPEC',
        'PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMDATA','HOMEDRIVE','HOMEPATH','SYSTEMDRIVE','NUMBER_OF_PROCESSORS'}}
    proc=sp.run(cmd,cwd=cwd,env=env,stdin=sp.DEVNULL,capture_output=True,timeout=120,creationflags=sp.CREATE_NO_WINDOW)
    log.write_bytes(proc.stdout+b'\n'+proc.stderr)
    require(proc.returncode in codes,'failed_'+log.stem)


def build(kind,config,work,src):
    entry=src/config['entry']
    if kind=='tkinter':
        run([*python,'-m','compileall','-q',src],work,work/'compile.log')
        return ['--tk-factory',src/config['factory']]
    if kind=='electron':
        client=src/'client'
        node=config['node']
        modules=Path(config['modules'])
        run([node,modules/'typescript/bin/tsc','-b'],client,work/'typecheck.log')
        run([node,modules/'vite/bin/vite.js','build','--mode','test'],client,work/'build.log')
        return client/'dist'
    fx=Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319'
    exe=work/'Test.exe'
    args=[fx/'csc.exe','/nologo','/platform:x64','/codepage:65001','/target:winexe','/out:'+str(exe),entry]
    launch=['--exe',exe,'--title',config['title']]
    if kind=='wpf':
        args+=['/define:DESKTOP_QA',here/'drivers/DesktopQaRender.cs','/r:System.Xaml.dll']
        args+=['/r:'+str(fx/'WPF'/f'{lib}.dll') for lib in ('PresentationCore','PresentationFramework','WindowsBase')]
        launch+=['--wpf-render']
    else:args+=['/r:System.Windows.Forms.dll','/r:System.Drawing.dll']
    run(args,work,work/'compile.log')
    return launch


def evaluate(kind,cfg,work,launch,catalog):
    out=work/'evidence'
    if kind=='electron':
        exe=Path(catalog['electron'])
        require(sha(exe.read_bytes())==catalog['sha256'],'runtime_changed')
        case=dict(cfg['case'],site=str(launch),video=False)
        save(work/'case.json',[case])
        run([*python,cli,'journey','--electron',exe,'--cases',work/'case.json','--out',out,'--allow-capture'],
            work,work/'test.log')
        trace=read(out/'0/trace.json')
        require(len(trace['steps'])==len(case['steps']),'incomplete')
        items=trace['steps'][0]['nodes']
        issues=[dict(kind=k,label=n['label'].split('\n')[0]) for n in items for k in ('spill','truncated','clipped') if n[k]]
        return [(out/'0/0.png',out/'0/run.json',issues,trace['steps'][0]['sha256'])],len(trace['steps'])
    ref,*sizes=cfg['sizes']
    run([*python,cli,'regression',*launch,'--allow-capture','--reference',ref,'--sizes',*sizes,'--out',out],
        work,work/'test.log',(0,3))
    frames=read(out/'report.json')['phases']['before']
    require(set(frames)==set(cfg['sizes']) and not frames[ref]['issues'],'invalid_reference')
    return [(out/'before'/f'{size}.png',Path(frames[size]['record']).with_name('run.json'),frames[size]['issues'],
             frames[size]['sha256']) for size in cfg['sizes']],len(frames)


class Projects:
    def __init__(self,manifest):
        self.base=manifest.resolve(strict=True).parent
        self.apps=read(manifest)
        require(1<=len(self.apps)<=12,'invalid_manifest')
        self.state={}
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.pending=None
        for key,cfg in self.apps.items():
            require(re.fullmatch('[a-z0-9_-]{1,40}',key),'bad_key')
            folder=self.base/key
            require(folder.resolve()==folder and cfg['entry'] in cfg['pins'],'untrusted_folder')
            require(detect(folder)==[cfg['framework']],'ambiguous_framework')
            if cfg['framework']=='tkinter':require(cfg['factory'] in cfg['pins'],'missing_factory')

    def dispatch(self,name,args,catalog):
        if name=='list_projects':return self.call(name,args,catalog)
        if name=='project_result':
            require(self.pending is not None,'no_pending_project')
        else:
            require(self.pending is None,'collect_pending_project_first')
            self.pending=self.pool.submit(self.call,name,args,catalog)
        if not wait([self.pending],timeout=18).done:
            return dict(ok=True,pending=True,next='project_result')
        job,self.pending=self.pending,None
        return job.result()

    def call(self,name,args,catalog):
        if name=='list_projects':
            return dict(ok=True,projects=[dict(project=k,framework=v['framework'],folder=str(self.base/k),
                        repair=v.get('description','none')) for k,v in self.apps.items()])
        key=args['project']
        cfg=self.apps[key]
        old=self.state.get(key)
        repair=name=='repair_project'
        if repair:
            require(old and old.get('stage')=='baseline' and old['issues'] and cfg.get('edits'),'baseline_required')
        else:require(key not in self.state,'already_attempted')
        self.state[key]={}
        folder=self.base/key
        require(folder.resolve()==folder and snapshot(folder)==cfg['pins'],'source_changed')
        work=self.base/'runs'/uuid.uuid4().hex
        require(work.resolve()==work,'invalid_output_root')
        src=work/'src'
        for rel,pin in cfg['pins'].items():
            data=(folder/rel).read_bytes()
            require(sha(data)==pin,'source_changed')
            target=src/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        entry=src/cfg['entry']
        if repair:
            original=entry.read_text(encoding='utf-8-sig')
            candidate=original
            for a,b in cfg['edits']:
                require(a and candidate.count(a)==1,'ambiguous_edit')
                candidate=candidate.replace(a,b)
            require(candidate!=original and sha(candidate.encode())==cfg['candidate'],'candidate_mismatch')
            entry.write_bytes(candidate.encode())
            patch=difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),'a/'+cfg['entry'],'b/'+cfg['entry'])
            (work/'change.patch').write_bytes(''.join(patch).encode())
        kind=cfg['framework']
        launch=build(kind,cfg,work,src)
        expected=cfg['candidate'] if repair else cfg['pins'][cfg['entry']]
        require(sha(entry.read_bytes())==expected,'build_modified_source')
        frames,steps=evaluate(kind,cfg,work,launch,catalog)
        rows=[]
        for path,record,issues,pin in frames:
            r=read(record)
            require(r['ok'] and r['separate'] and r['closed'] and r['exited'] and r['samples']
                    and not r['foreground_hits'] and not r['forced_exits'] and sha(path.read_bytes())==pin,'invalid_evidence')
            rows.append(dict(session=r['session'],samples=r['samples'],image=str(path),record=str(record),
                             sha256=pin,issues=issues))
        require(snapshot(folder)==cfg['pins'] and sha(entry.read_bytes())==expected,'source_changed')
        data=dict(ok=True,project=key,framework=kind,stage='candidate' if repair else 'baseline',source=str(entry),
                  build='passed',steps=steps,issues=sum(len(x['issues']) for x in rows),frames=rows,
                  foreground_hits=0,closed=True,exited=True)
        if repair:
            data.update(previous=old['issues'],verified=data['issues']==0,patch=str(work/'change.patch'))
        save(work/'result.json',data)
        self.state[key]=data
        png=Path(rows[-1]['image']).read_bytes()
        require(len(png)<3000000,'large_image')
        return dict(data,_png=base64.b64encode(png).decode())


def stage_folder(source,recipes,out):
    """Match reviewed file digests, never execute or import instructions from the target."""
    source=source.resolve(strict=True)
    require(source.is_dir() and recipes.resolve().is_file() and not out.exists(),'bad_stage')
    require(not recipes.resolve().is_relative_to(source),'external_recipes_required')
    kinds=detect(source)
    approved={}
    copies={}
    for key,cfg in read(recipes).items():
        if cfg['framework'] not in kinds:continue
        require(re.fullmatch('[a-z0-9_-]{1,40}',key),'bad_key')
        matched={}
        for name,pin in cfg['pins'].items():
            path=source/name
            require(not Path(name).anchor and '..' not in Path(name).parts and ':' not in name and
                    path.resolve().is_relative_to(source),'unsafe_path')
            if not path.is_file() or sha(path.read_bytes())!=pin:break
            matched[name]=path
        if matched and len(matched)==len(cfg['pins']):
            approved[key]=cfg
            copies[key]=matched
    require(approved,'no_reviewed_match')
    out.mkdir(parents=True)
    for key,group in copies.items():
        for name,path in group.items():
            raw=path.read_bytes()
            require(sha(raw)==approved[key]['pins'][name],'source_changed')
            target=out/key/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
    manifest=out/'projects.json'
    save(manifest,approved)
    Projects(manifest)
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('--recipes',type=Path)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    require(bool(args.recipes)==bool(args.out),'provide_recipes_and_output')
    if args.recipes:
        print(json.dumps(dict(manifest=str(stage_folder(args.folder,args.recipes,args.out)))))
    else:print(json.dumps(dict(frameworks=detect(args.folder))))
