# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""MCP-free Windows GUI verification. No third-party Python packages."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import uuid

here=Path(__file__).resolve().parent
assets=here.parent/'assets'
targets={'charmap':'charmap','7zfm':'7zFM','wpf':'ControlLab'}
templates={'charmap':'charmap','7zfm':'7zFM','wpf':'register'}
event_name='Local\\DesktopControl.Skill.Cancel.v1'
sys.stdout.reconfigure(encoding='utf8')

def emit(**obj):
    print(json.dumps(obj,ensure_ascii=False))

def tools():
    windows=Path(os.environ['SystemRoot'])
    fx=windows/'Microsoft.NET/Framework64/v4.0.30319'
    return {'compiler':fx/'csc.exe','charmap':windows/'System32/charmap.exe',
            '7zfm':Path(os.environ['ProgramFiles'])/'7-Zip/7zFM.exe',
            'wpf':fx/'WPF/PresentationFramework.dll','uia':fx/'WPF/UIAutomationClient.dll'}

def build(root,lab):
    fx=tools()['compiler'].parent
    dest=root/'private'
    dest.mkdir()
    def compile_app(name,kind,refs,sources):
        cmd=[fx/'csc.exe','/nologo','/codepage:65001','/platform:x64','/target:'+kind,
             '/out:'+str(dest/name),'/r:'+str(fx/'WPF/WindowsBase.dll')]
        cmd+=['/r:'+str(fx/'WPF'/i if i.startswith(('UIAutomation','Presentation')) else i) for i in refs]
        res=sp.run(cmd+[here/p for p in sources],cwd=dest,capture_output=True,timeout=30,creationflags=sp.CREATE_NO_WINDOW)
        if res.returncode:raise RuntimeError('build failed: '+name)
    compile_app('Desktop.exe','exe',['System.Web.Extensions.dll','UIAutomationClient.dll','UIAutomationTypes.dll'],
                ['Desktop.cs','drivers/Windows.cs','drivers/Isolated.cs'])
    if lab:
        compile_app('ControlLab.exe','winexe',['System.Xaml.dll','PresentationCore.dll','PresentationFramework.dll'],['ControlLab.cs'])
    return dest/'Desktop.exe'

def load(args):
    if args.file:
        path=Path(args.file).resolve(strict=True)
        if path.stat().st_size>32768:raise ValueError('plan too large')
    else:path=assets/(templates[args.target]+'.json')
    plan=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(plan,dict) or set(plan)-{'app','steps','mode','dry_run'} or plan.get('app')!=targets[args.target]:
        raise ValueError('unexpected app or plan field')
    if plan.get('mode','isolated')!='isolated' or type(plan.get('dry_run',False))!=bool:
        raise ValueError('invalid mode')
    plan['dry_run']=args.dry_run or plan.get('dry_run',False)
    steps=plan.get('steps')
    if not isinstance(steps,list) or not 1<=len(steps)<=20:raise ValueError('bad step count')
    operations={'find','observe','assert','wait_for','diff','capabilities','evidence'}
    operations.update({'wpf':['input','toggle','select','click'],'7zfm':['select'],'charmap':['input']}[args.target])
    for s in steps:
        if not isinstance(s,dict) or s.get('op') not in operations or set(s)-{'op','id','name','role','value','expect_id','timeout_ms'}:
            raise ValueError('unsupported action')
        for key,v in s.items():
            if key=='timeout_ms':
                if type(v)!=int or not 0<=v<=5000:raise ValueError('timeout')
            elif not isinstance(v,str) or len(v)>64 or any(ord(x)<32 for x in v):raise ValueError('unsafe field')
        op=s['op']
        if op in ('input','select','click','toggle'):
            allowed={'charmap':{'input':['Text']},'7zfm':{'select':['Selected']},
                     'wpf':{'input':['Name'],'select':['Environment'],'toggle':['Confirmed'],'click':['Submit','Left','Right']}}
            if s.get('id') not in allowed[args.target][op] or 'value' not in s or 'name' in s:
                raise ValueError('target not allowed')
            if args.target=='7zfm' and s['value'] not in ('0','2'):raise ValueError('invalid row')
            if op=='click' and not s.get('expect_id'):raise ValueError('missing postcondition')
    return plan

def main():
    if len(sys.argv)>1 and sys.argv[1]=='image-check':
        sys.path.insert(0,str(here))
        import image_check
        return image_check.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='route':
        sys.path.insert(0,str(here))
        import route
        return route.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='lab':
        sys.path.insert(0,str(here))
        import lab
        return lab.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='app':
        sys.path.insert(0,str(here))
        import apps
        return apps.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='qa':
        sys.path.insert(0,str(here))
        import qa
        return qa.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='journey':
        sys.path.insert(0,str(here))
        import journey
        return journey.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='web-layout':
        sys.path.insert(0,str(here))
        import web_layout
        return web_layout.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='regression':
        sys.path.insert(0,str(here))
        import regression
        return regression.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='visual':
        sys.path.insert(0,str(here))
        import visual
        return visual.main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1] in ('survey','plan','audit'):
        sys.path.insert(0,str(here))
        import matrix
        return matrix.main(sys.argv[1:])
    if len(sys.argv)>1 and (sys.argv[1] in ('launch','sessions','close','act','capabilities','capture')
                             or sys.argv[1]=='observe' and '--session' in sys.argv):
        if sys.platform!='win32' or c.sizeof(c.c_void_p)!=8 or sys.version_info<(3,10):
            raise RuntimeError('requires Windows x64 and Python 3.10+ x64')
        sys.path.insert(0,str(here))
        import sessions
        result=sessions.dispatch(sys.argv[1:])
        emit(**result)
        return 0 if result['ok'] else 2
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    for name in ['doctor','status','stop','list-apps']:sub.add_parser(name)
    for name in ['observe','run-plan']:
        p=sub.add_parser(name)
        p.add_argument('target',choices=targets)
        if name=='run-plan':
            p.add_argument('--file')
            p.add_argument('--dry-run',action='store_true')
    a=parser.parse_args()
    if sys.platform!='win32' or c.sizeof(c.c_void_p)!=8 or sys.version_info<(3,10):
        raise RuntimeError('requires Windows x64 and Python 3.10+ x64')
    if a.cmd=='doctor':
        checks={name:path.is_file() for name,path in tools().items()}
        try:
            import tkinter
            checks['tkinter']=tkinter.TkVersion>=8.6
        except ImportError:
            checks['tkinter']=False
        ready=all(checks[k] for k in ('compiler','wpf','uia'))
        emit(ok=ready,checks=checks,runtime=sys.version.split()[0],mcp_required=False,mode='isolated')
        return 0 if ready else 2
    sys.path.insert(0,str(here))
    import isolated as iso
    if a.cmd in ('status','stop'):
        h=iso.proto(iso.k,'OpenEventW',iso.H,iso.D,iso.w.BOOL,iso.P)(2,False,event_name)
        if not h and c.get_last_error()!=2:raise RuntimeError('event inaccessible')
        if h and a.cmd=='stop':
            iso.require(iso.proto(iso.k,'SetEvent',iso.w.BOOL,iso.H)(h),'stop failed')
        if h:iso.release(h)
        emit(ok=True,running=bool(h),stop_requested=bool(h and a.cmd=='stop'))
        return 0
    if a.cmd=='list-apps':
        with tempfile.TemporaryDirectory() as td:
            exe=build(Path(td),False)
            data=sp.check_output([exe,'list_apps'],timeout=12,creationflags=sp.CREATE_NO_WINDOW)
            emit(**json.loads(data))
        return 0
    plan=load(a) if a.cmd=='run-plan' else dict(app=targets[a.target],steps=[dict(op='capabilities'),dict(op='observe')])
    # Lock covers launch through teardown. An existing event belongs to another caller.
    create=iso.proto(iso.k,'CreateEventW',iso.H,iso.H,iso.w.BOOL,iso.w.BOOL,iso.P)
    lock=create(None,True,False,event_name)
    if not lock: raise RuntimeError('lock unavailable')
    if c.get_last_error()==183:
        iso.release(lock)
        raise RuntimeError('busy')
    class Cancel:
        def exists(self):return iso.wait(lock,0)!=258
    out=Path.cwd()/'.desktop-control'/uuid.uuid4().hex
    try:
        out.mkdir(parents=True)
        with tempfile.TemporaryDirectory(prefix='desktop-control-') as td:
            root=Path(td)
            build(root,a.target=='wpf')
            report=iso.run(root,out,targets[a.target],plan,Cancel())
        evidence=json.loads((out/'steps.json').read_text(encoding='utf8'))
        data=[r['data'] for r in evidence['results'] if r['op'] in ('observe','find','diff','capabilities')]
        emit(ok=True,app=plan['app'],dry_run=report['dry_run'],steps=report['steps'],engine_ms=report['ms'],
             data=data,foreground_hits=report['foreground_hits'],closed=report['closed'],evidence=str(out))
        return 0
    except Exception:
        print('Evidence directory: '+str(out),file=sys.stderr)
        raise
    finally:iso.release(lock)

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as ex:
        emit(ok=False,error=str(ex) if type(ex) in (RuntimeError,ValueError) else type(ex).__name__,retry=False)
        sys.exit(2)
