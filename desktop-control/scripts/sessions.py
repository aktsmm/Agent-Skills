# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Short-lived local sessions for trusted Windows GUI test binaries."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import threading
import time
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parent))
import isolated as win
from isolated import proto, require, k, u, H, D, w, P

store = Path(os.environ['LOCALAPPDATA'])/'DesktopControl'/'sessions'
event_name = 'Local\\DesktopControl.Skill.Cancel.v1'
create_event = proto(k,'CreateEventW',H,H,w.BOOL,w.BOOL,P)
signal = proto(k,'SetEvent',w.BOOL,H)
paths = Path(__file__).resolve().parent
actions = {'click','input','select','toggle','expand','scroll'}
ops = actions | {'window','assert','wait_for','read','diff','observe','capabilities'}
values = {'input','toggle','scroll','assert','wait_for'}


def save(path,obj):
    tmp = path.with_suffix('.'+uuid.uuid4().hex)
    tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    os.replace(tmp,path)


def read(path):
    require(path.stat().st_size<=1048576,'too_large')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def validate(steps,grants,tk=False):
    require(type(steps)==list and 1<=len(steps)<=20,'bad_steps')
    for i,s in enumerate(steps):
        require(type(s)==dict and set(s)<={'op','id','window','value'},'bad_fields')
        s.setdefault('window','main')
        require(all(type(v)==str and len(v)<=128 and not any(ord(x)<32 for x in v)
                    for v in s.values()),'bad_value')
        op = s.get('op')
        require(op in ops and s['window'] and ':' not in s['window'],'bad_operation')
        if op not in ('window','observe','capabilities'):
            require(s.get('id') and ':' not in s['id'],'bad_selector')
        require(('value' in s)==(op in values or (bool(tk) and op=='select')),'value_required_or_unexpected')
        if op=='toggle':
            require(s['value'] in ('On','Off'),'bad_toggle')
        if op=='scroll':
            require(s['value'] in ('up','down'),'bad_scroll')
        if op in actions:
            require(':'.join([s['window'],op,s['id']]) in grants,'not_allowed')
        if op=='click':
            require(i+1<len(steps) and isinstance(steps[i+1],dict) and
                    steps[i+1].get('op') in ('assert','wait_for','window'),'missing_postcondition')
            if steps[i+1]['op']=='window':
                require(steps[i+1].get('window','main')!=s['window'],'same_window')
    return steps


def compile_worker(folder,existing=False):
    fx = Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319'
    exe = folder/'Inspect.exe'
    refs = [fx/'WPF'/name for name in ('WindowsBase.dll','UIAutomationClient.dll','UIAutomationTypes.dll')]
    p = sp.run([fx/'csc.exe','/nologo','/platform:x64','/codepage:65001','/out:'+str(exe),
                '/r:System.Web.Extensions.dll',*['/r:'+str(x) for x in refs],
                '/r:System.Drawing.dll',*([paths/'drivers/Existing.cs',paths/'drivers/ExistingActions.cs',paths/'drivers/ExistingPixels.cs'] if existing else
                  [paths/'drivers/Inspect.cs',paths/'drivers/Capture.cs'])],
               cwd=folder,creationflags=sp.CREATE_NO_WINDOW,
               capture_output=True,timeout=20)
    require(not p.returncode,'compiler_failure')
    return exe


def spawn(job,desk,exe,cwd,args,env=None):
    si=win.SI()
    si.cb=c.sizeof(si)
    si.desktop=desk
    pi=win.PI()
    line=c.create_unicode_buffer(sp.list2cmdline([str(exe),*map(str,args)]))
    flags=sp.CREATE_NO_WINDOW|4
    block=None
    if env is not None:
        flags|=0x400
        block=c.create_unicode_buffer(''.join(a+'='+b+'\0' for a,b in sorted(env.items(),key=lambda x:x[0].upper())))
    require(win.launch(str(exe),line,None,None,False,flags,block,str(cwd),
                       c.byref(si),c.byref(pi)),'launch_failed')
    try:
        require(proto(k,'AssignProcessToJobObject',w.BOOL,H,H)(job,pi.process),'job_assignment')
        require(proto(k,'ResumeThread',D,H)(pi.thread)!=0xffffffff,'resume_failed')
        return pi
    except Exception:
        win.end(pi.process,2)
        win.release(pi.process)
        raise
    finally:
        win.release(pi.thread)


def make_job():
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION on x64, kill owned processes on last close.
    job=proto(k,'CreateJobObjectW',H,H,P)(None,None)
    require(job,'job_create')
    info=c.create_string_buffer(144)
    D.from_buffer(info,16).value=0x2000
    if not proto(k,'SetInformationJobObject',w.BOOL,H,D,H,D)(job,9,info,c.sizeof(info)):
        win.release(job)
        raise RuntimeError('job_limits')
    return job


def serve(base,cfg,batch_lock=None):
    token='DesktopControl_'+(uuid.uuid4().hex if cfg.get('installed') else base.name)
    report=dict(session=base.name,ok=False,closed=False,samples=0,foreground_hits=0,
                input_changes=0,forced_exits=0,commands=0,started=time.time())
    job=desk=stop=lock=app=watcher=original=None
    finished=threading.Event()
    try:
        lock=batch_lock
        if not lock:
            lock=create_event(None,True,False,event_name)
            require(lock and c.get_last_error()!=183,'busy')
        job=make_job()
        stop=create_event(None,True,False,'Local\\'+token+'_stop')
        require(stop and c.get_last_error()!=183,'event_failure')
        original=win.inputdesk(0,False,0x41)
        desk=win.create(token,None,None,0,0x43,None)
        require(desk and original and win.name(desk)==token and win.name(original)!=token,'not_isolated')
        report['separate']=True
        escape=proto(u,'GetAsyncKeyState',c.c_short,c.c_int)
        last_input=proto(u,'GetLastInputInfo',w.BOOL,H)

        def monitor():
            stamp=(D*2)(8,0)
            previous=None
            if cfg.get('web') or cfg.get('inventory'):
                query=proto(k,'QueryInformationJobObject',w.BOOL,H,c.c_int,H,D,H)
                members=(c.c_size_t*129)()
            while not finished.wait(.01):
                report['samples']+=1
                if last_input(stamp):
                    report['input_changes']+=int(previous is not None and previous!=stamp[1])
                    previous=stamp[1]
                if app:
                    front=win.owner(win.fg())
                    if cfg.get('web') or cfg.get('inventory'):
                        if not query(job,3,members,c.sizeof(members),None):
                            signal(stop)
                            return
                        if front in members[1:1+(members[0]>>32)]:
                            report['foreground_hits']+=1
                    elif front==app.pid:
                        report['foreground_hits']+=1
                if escape(27)<0 or win.wait(lock,0)!=258 or report['foreground_hits']:
                    signal(stop)
                    return

        watcher=threading.Thread(target=monitor,daemon=True)
        watcher.start()

        def guard():
            require(win.wait(stop,0)==258 and watcher.is_alive(),'stopped')
            if app:
                require(win.wait(app.process,0)==258,'app_exited')
                require(not win.windows(original,app.pid),'window_on_primary')

        with tempfile.TemporaryDirectory(prefix='desktop-session-') as tmp:
            folder=Path(tmp)
            tk=cfg.get('factory')
            if cfg.get('web'):
                report['driver']=cfg['web']
            elif tk:
                save(folder/'bootstrap.json',dict(desktop=token,allow=cfg['allow'],factory=tk,size=cfg['size'],
                                                   capture=cfg['capture']))
                cfg['args']=['-I','-B','-S',paths/'tk_host.py',folder]
                report['driver']='tkinter'
            else:
                report['driver']='uia'
                worker=compile_worker(folder)
                if cfg.get('wpf'):
                    cfg['args']=['--desktop-qa',folder]
            guard()
            app=spawn(job,token,cfg['exe'],cfg['cwd'],cfg['args'],cfg.get('environment'))
            times=(c.c_ulonglong*4)()
            require(proto(k,'GetProcessTimes',w.BOOL,H,H,H,H,H)(app.process,*[c.byref(times,8*i) for i in range(4)]),'start_time')
            get_title=proto(u,'GetWindowTextW',c.c_int,H,P,c.c_int)
            title=c.create_unicode_buffer(256)
            def application_windows():
                return [h for h in win.windows(desk,app.pid)
                        if win.klass(h) not in ('UAC_InputIndicatorOverlayWnd','UAC Input Indicator')]
            for attempt in range(300 if cfg.get('installed') else 100):
                guard()
                wins=application_windows()
                if len(wins)==1 and get_title(wins[0],title,256) and (not cfg['title'] or cfg['title']==title.value):
                    break
                time.sleep(.1)
            else:
                raise RuntimeError('no_unique_window')
            time.sleep(.45)
            guard()
            report['classes']=[win.klass(h) for h in win.windows(desk,app.pid)]
            require(application_windows()==wins,'unstable_main')
            binding=dict(pid=app.pid,main=wins[0],started=times[0],title=title.value,
                         desktop=token,exe=cfg['exe'],allow=cfg['allow'],inventory=cfg.get('inventory',False))
            report.update(pid=app.pid,allow=cfg['allow'],capture=cfg['capture'])
            if cfg.get('web'):
                require(cfg['capture'] and not cfg['allow'],'invalid_web_session')
                if cfg.get('installed'):
                    import apps
                    inspect=apps.inspect_electron
                    if cfg.get('lab'):
                        import lab
                        inspect=lab.inspect_lab
                    inspect(cfg,base,report,guard,application_windows,wins,app.pid,job,token,folder)
                    report['ok']=True
                    return
                def check_web():
                    guard()
                    active=win.inputdesk(0,False,1)
                    try:
                        require(active and win.name(active)!=token,'desktop_active')
                    finally:
                        if active:win.close(active)
                    require(application_windows()==wins and get_title(wins[0],title,256)
                            and title.value==cfg['title'],'web_window_changed')
                check_web()
                (base/'start').touch(exist_ok=False)
                limit=time.monotonic()+(65 if cfg.get('journey') else 25)
                while not (base/'done').exists():
                    check_web()
                    require(not (base/'failed').exists(),'web_host_failed')
                    require(time.monotonic()<limit,'web_timeout')
                    time.sleep(.04)
                check_web()
                report['ok']=True
                return
            if tk:
                require((folder/'online.json').exists() and read(folder/'online.json')['pid']==app.pid,'tk_not_ready')
                report['size']=read(folder/'online.json')['size']
            save(base/'ready.json',dict(ok=True,session=base.name,pid=app.pid,windowClass=win.klass(wins[0]),title=title.value if cfg.get('inventory') else None,allow=cfg['allow'],
                                        driver='tkinter' if tk else 'uia',capture=cfg['capture'],evidence=str(base)))
            idle=time.monotonic()+180
            while True:
                guard()
                require(time.monotonic()<idle and time.time()-report['started']<900,'expired')
                path=base/'request.json'
                if not path.exists():
                    time.sleep(.04)
                    continue
                req=read(path)
                path.unlink()
                request=req['key']
                require(re.fullmatch('[0-9a-f]{32}',request),'bad_request')
                if req.get('close'):
                    report['ok']=True
                    break
                steps=validate(req['steps'],cfg['allow'],tk)
                if tk:
                    guard()
                    require(application_windows()==wins,'unexpected_window')
                    dest=folder/(request+'.json')
                    shot=req.get('capture',False)
                    if shot:
                        require(cfg['capture'] and steps==[dict(op='observe',window='main')],'capture_denied')
                    save(folder/'tk-request.json',dict(binding,key=request,steps=steps,capture=shot))
                    limit=time.monotonic()+min(60,10+4*len(steps))
                    while not dest.exists():
                        guard()
                        require(time.monotonic()<limit,'tk_timeout_unknown')
                        time.sleep(.03)
                    guard()
                    result=read(dest)
                    if shot and result['ok']:
                        png=folder/(request+'.png')
                        require(png.is_file() and not png.is_symlink(),'missing_screenshot')
                        import hashlib
                        pixels=png.read_bytes()
                        require(hashlib.sha256(pixels).hexdigest()==result['image']['sha256'],'image_changed')
                        guard()
                        target=base/(request+'.png')
                        with target.open('xb') as out:
                            out.write(pixels)
                        result['image']['path']=str(target)
                    report['commands']+=1
                    save(base/(request+'.json'),result)
                    require(result['ok'],result['error'])
                    idle=time.monotonic()+180
                    continue
                src=folder/'command.json'
                dest=folder/(request+'.json')
                shot=req.get('capture',False)
                if shot:
                    require(cfg['capture'] and steps==[dict(op='observe',window='main')],'capture_denied')
                    require(application_windows()==wins,'unexpected_window')
                save(src,dict(binding,steps=steps,capture=shot,size=cfg['size'],wpf=cfg.get('wpf',False)))
                guard()
                proc=spawn(job,token,worker,folder,[src,dest])
                try:
                    limit=time.monotonic()+min(60,10+4*len(steps))
                    while win.wait(proc.process,25)==258:
                        guard()
                        require(time.monotonic()<limit,'worker_timeout_unknown')
                    guard()
                    require(dest.exists(),'worker_exit_unknown')
                    result=read(dest)
                    if shot and result['ok']:
                        import hashlib
                        require(application_windows()==wins,'unexpected_window')
                        frame=result['results'][0]['data']
                        png=dest.with_suffix('.png')
                        require(png.is_file() and not png.is_symlink(),'missing_screenshot')
                        pixels=png.read_bytes()
                        require(hashlib.sha256(pixels).hexdigest()==frame['sha256'],'image_changed')
                        guard()
                        target=base/png.name
                        with target.open('xb') as f:
                            f.write(pixels)
                        frame['path']=str(target)
                        report['size']=frame['size']
                finally:
                    if win.wait(proc.process,0)==258:
                        signal(stop)
                        win.end(proc.process,3)
                        win.wait(proc.process,1500)
                    win.release(proc.process)
                report['commands']+=1
                save(base/(request+'.json'),result)
                require(result['ok'],result['error'])
                idle=time.monotonic()+180
    except Exception as ex:
        report['error']=str(ex) if type(ex)==RuntimeError else type(ex).__name__
    finally:
        if stop:
            signal(stop)
        if app:
            closing=time.monotonic()
            posted=set()
            # Close owned dialogs first, then the enabled application window.
            # Ignore Windows input indicator windows. UIA providers can take
            # several seconds to disconnect after the last worker exits.
            enabled=proto(u,'IsWindowEnabled',w.BOOL,H)
            while win.wait(app.process,0)==258 and time.monotonic()-closing<12:
                for h in win.windows(desk,app.pid):
                    if (h not in posted and win.owner(h)==app.pid and enabled(h)
                            and win.klass(h) not in ('UAC_InputIndicatorOverlayWnd','UAC Input Indicator')):
                        if win.post(h,16,0,0):
                            posted.add(h)
                if win.wait(app.process,100)==0:
                    break
            report['close_ms']=round((time.monotonic()-closing)*1000)
            report['close_posts']=len(posted)
            if win.wait(app.process,0)!=0:
                report['forced_exits']+=1
        if job:
            win.release(job)
        if app:
            report['exited']=win.wait(app.process,6000)==0
        finished.set()
        if watcher:
            watcher.join()
        if app:
            win.release(app.process)
        if original:
            win.close(original)
        if desk:
            report['closed']=bool(win.close(desk))
        if stop:
            win.release(stop)
        report['ok']=bool(report['ok'] and report['closed'] and report.get('exited') and report['samples']
                          and not report['foreground_hits'] and not report['forced_exits'])
        report['finished']=time.time()
        if lock and not batch_lock:
            win.release(lock)
        save(base/'run.json',report)

def directory(key):
    require(re.fullmatch('[0-9a-f]{32}',key),'bad_session')
    return store/key


def await_result(base,path,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if path.exists():
            return read(path)
        if path!=base/'run.json' and (base/'run.json').exists():
            if path.exists():return read(path)
            return dict(ok=False,error=read(base/'run.json').get('error','closed'),session=base.name)
        time.sleep(.05)
    raise RuntimeError('timeout_outcome_unknown')


def dispatch(argv):
    p=argparse.ArgumentParser()
    p.add_argument('cmd',choices=['launch','sessions','close','act','observe','capabilities','capture'])
    p.add_argument('--allow-capture',action='store_true')
    p.add_argument('--session')
    p.add_argument('--exe')
    p.add_argument('--tk-factory')
    p.add_argument('--tk-size')
    p.add_argument('--client-size')
    p.add_argument('--wpf-render',action='store_true')
    p.add_argument('--workdir')
    p.add_argument('--title')
    p.add_argument('--arg',action='append',default=[])
    p.add_argument('--allow',action='append',default=[])
    p.add_argument('--file')
    p.add_argument('--window',default='main')
    a=p.parse_args(argv)
    require(not a.wpf_render or (a.exe and a.allow_capture and not a.arg),'bad_render_mode')
    require(not a.allow_capture or a.cmd=='launch' and (a.tk_factory or (a.exe and a.title and not a.allow)),
            'capture_requires_trusted_launch')
    require(not a.client_size or (a.allow_capture and a.exe and re.fullmatch(
        '[1-9][0-9]{2,3}x[1-9][0-9]{2,3}',a.client_size)), 'bad_client_size')
    if a.cmd=='sessions':
        return dict(ok=True,sessions=[read(f) for f in store.glob('*/ready.json')
                                    if not (f.parent/'run.json').exists()])
    if a.cmd=='launch':
        require(bool(a.exe)!=bool(a.tk_factory),'choose_exe_or_factory')
        factory=None
        if a.tk_size:
            require(a.tk_factory and re.fullmatch('[1-9][0-9]{2,3}x[1-9][0-9]{2,3}',a.tk_size),'bad_size')
        if a.tk_factory:
            factory=Path(a.tk_factory).resolve(strict=True)
            require(factory.is_file() and factory.suffix.lower()=='.py' and not a.arg,'bad_factory')
        exe=Path(sys._base_executable if factory else a.exe).resolve(strict=True)
        cwd=Path(a.workdir).resolve(strict=True) if a.workdir else (factory or exe).parent
        require(exe.is_file() and exe.suffix.lower()=='.exe' and cwd.is_dir(),'bad_path')
        for grant in a.allow:
            parts=grant.split(':')
            require(len(parts)==3 and all(parts) and parts[1] in actions,'bad_grant')
        base=directory(uuid.uuid4().hex)
        base.mkdir(parents=True)
        data=dict(exe=str(exe),cwd=str(cwd),title=a.title,args=a.arg,allow=a.allow,
                  factory=str(factory) if factory else None,size=a.tk_size or a.client_size,
                  capture=a.allow_capture,wpf=a.wpf_render)
        # Send launch settings over an inherited pipe, never from a plan.
        proc=sp.Popen([sys.executable,'-I','-B',str(Path(__file__).resolve()),base.name],
                      creationflags=sp.CREATE_NO_WINDOW,stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        proc.stdin.write(json.dumps(data).encode())
        proc.stdin.close()
        return await_result(base,base/'ready.json',38)
    require(a.session,'missing_session')
    base=directory(a.session)
    require((base/'ready.json').exists() and not (base/'run.json').exists(),'inactive')
    key=uuid.uuid4().hex
    req=dict(key=key)
    if a.cmd=='close':
        req['close']=True
    else:
        ready=read(base/'ready.json')
        if a.cmd=='capture':
            require(ready.get('capture') and a.window=='main' and not a.file,'capture_denied')
            req['capture']=True
            steps=[dict(op='observe',window='main')]
        else:
            steps=read(Path(a.file)) if a.cmd=='act' and a.file else [dict(op=a.cmd,window=a.window)]
        req['steps']=validate(steps,ready['allow'],ready.get('driver')=='tkinter')
    gate=base/'inflight'
    try:
        gate.mkdir()
    except FileExistsError:
        raise RuntimeError('busy')
    try:
        save(base/'request.json',req)
        result=await_result(base,base/('run.json' if a.cmd=='close' else key+'.json'),68)
        return dict(result,session=base.name,evidence=str(base),request=key)
    finally:
        gate.rmdir()


if __name__=='__main__':
    serve(directory(sys.argv[1]),json.load(sys.stdin.buffer))
