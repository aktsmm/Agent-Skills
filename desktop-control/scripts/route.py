# Copyright (c) yamapan (https:#github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Choose a service check or bind to one existing background window."""
import argparse, ctypes as c, hashlib, json, os, re, subprocess as sp, tempfile, time
from pathlib import Path
import sessions as s
from sessions import win as w, proto, H, D, require, save, read

thread=proto(w.k,'GetCurrentThreadId',D)
desktop=proto(w.u,'GetThreadDesktop',H,D)
opened=proto(w.k,'OpenProcess',H,D,D,D)
image=proto(w.k,'QueryFullProcessImageNameW',D,H,D,w.P,c.POINTER(D))
times=proto(w.k,'GetProcessTimes',D,H,H,H,H,H)
enabled=proto(w.u,'IsWindowEnabled',D,H)
iconic=proto(w.u,'IsIconic',D,H)
title=proto(w.u,'GetWindowTextW',c.c_int,H,w.P,c.c_int)
esc=proto(w.u,'GetAsyncKeyState',c.c_short,c.c_int)
ancestor=proto(w.u,'GetAncestor',H,H,D)
owner=proto(w.u,'GetWindow',H,H,D)

def identity(h,exe):
    pid=w.owner(h)
    process=opened(0x1000,False,pid)
    if not process:return None
    try:
        path=c.create_unicode_buffer(2048)
        stamp=(c.c_ulonglong*4)()
        if (image(process,0,path,c.byref(D(2048))) and Path(path.value)==exe and
            times(process,*[c.byref(stamp,8*i) for i in range(4)])):
            return f'{pid}-{h}-{stamp[0]}'
    finally:w.release(process)

def inventory(exe):
    handles=[]
    @w.cb
    def visit(h,_):
        if w.visible(h) and not owner(h,4):handles.append(h)
        return True
    require(w.enum(desktop(thread()),visit,None),'enumeration_failed')
    result=[]
    for h in handles:
        token=identity(h,exe)
        if token and w.klass(h) not in {
                'UAC_InputIndicatorOverlayWnd','UAC Input Indicator','Progman','WorkerW','Shell_TrayWnd',
                'Shell_SecondaryTrayWnd','ThumbnailDeviceHelperWnd','EdgeUiInputTopWndClass','DummyDWMListenerWindow'}:
            result.append(dict(binding=token,minimized=bool(iconic(h)),foreground=ancestor(w.fg(),3)==h,
                               enabled=bool(enabled(h)),window_class=w.klass(h)))
    return result

def check_cancel(lock):
    require(w.wait(lock,0)==258 and esc(27)>=0,'stopped')

def existing(a,exe,report,base,lock):
    if a.wait_pid:
        deadline=time.monotonic()+a.wait_ready
        process=opened(0x100000,False,a.wait_pid)
        require(process,'wait_process_unavailable')
        try:
            report['readiness_polls']=0
            while True:
                check_cancel(lock)
                require(w.wait(process,0)==258,'wait_process_exited')
                report['readiness_polls']+=1
                if w.windows(desktop(thread()),a.wait_pid):
                    items=[i for i in inventory(exe) if int(i['binding'].split('-')[0])==a.wait_pid]
                    if items:break
                require(time.monotonic()<deadline,'ready_timeout')
                time.sleep(.08)
            require(w.wait(process,0)==258,'wait_process_exited')
        finally:w.release(process)
    else:items=inventory(exe)
    report.update(windows=items,running_window=bool(items),uia='unknown',capture='unverified',
                  authentication='unknown',foreground_hits=0,samples=0)
    if exe.name.lower()=='gh.exe':
        report.update(cli=['version'],api=['github_authenticated_user'],auth_check='requires_allow_api')
    if exe.name.lower() in ('code.exe','code - insiders.exe'):
        report['dedicated_lab']=['chat_readiness','copilot_terminal','github_terminal']
    if not items:
        report.update(route='cli_available' if report.get('cli') else 'none',reason='no_visible_window')
        return a.goal=='inspect'
    if a.live and not a.binding and len(items)>1:
        def exact(item):
            buf=c.create_unicode_buffer(1024)
            h=int(item['binding'].split('-')[1])
            return title(h,buf,1024)>0 and buf.value==a.title
        items=[i for i in items if exact(i)]
        report['matching_titles']=len(items)
        require(items,'wrong_window')
    if len(items)>1 and not a.binding:
        report.update(route='choose_binding',reason='multiple_windows')
        return a.goal=='inspect'
    matches=[i for i in items if not a.binding or i['binding']==a.binding]
    require(len(matches)==1,'stale_binding')
    item=matches[0]
    token=item['binding']
    pid,h,start=map(int,token.split('-'))
    report.update(binding=token,route='printwindow' if a.goal=='capture' else 'uia')
    if item['foreground'] or item['minimized'] or not item['enabled']:
        report.update(route='blocked',reason='foreground_minimized_or_disabled')
        return a.goal=='inspect'
    def check():
        check_cancel(lock)
        report['samples']+=1
        if ancestor(w.fg(),3)==h:
            report['foreground_hits']+=1
            raise RuntimeError('target_foreground')
        require(w.visible(h) and enabled(h) and not iconic(h) and not owner(h,4) and
                identity(h,exe)==token,'window_changed')
        if a.title:
            buf=c.create_unicode_buffer(1024)
            require(title(h,buf,1024) and buf.value==a.title,'wrong_window')
    check()
    with tempfile.TemporaryDirectory(prefix='dc-existing-') as tmp:
        work=Path(tmp)
        worker=s.compile_worker(work,existing=True)
        check()
        save(work/'policy.json',a.policy)
        if a.goal in ('toggle','act') or (a.goal=='inspect' and (a.live or a.dedicated_test) and a.title):(work/'expected.txt').write_text(a.title,encoding='utf8')
        proc=sp.Popen([worker,str(h),str(pid),str(start),exe,a.goal,a.toggle_id or '',
                       'yes' if a.allow_capture else 'no','discard' if a.probe_pixels else 'full'],cwd=work,creationflags=sp.CREATE_NO_WINDOW,
                       stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        try:
            end=time.monotonic()+18
            while proc.poll() is None:
                check()
                require(time.monotonic()<end,'provider_timeout')
                time.sleep(.02)
            check()
        finally:
            if proc.poll() is None:
                s.signal(lock)
                proc.kill()
                proc.wait(3)
            report['attempted']=(work/'attempt').exists()
            if report['attempted']:report['recovery']='verify_state_no_replay'
        require((work/'result.json').is_file(),'no_result')
        r=read(work/'result.json')
        report['result']=r
        require(r['ok'] and proc.returncode==0,r.get('error','provider_failure'))
        if a.goal=='inspect':
            report.update(uia='partial' if any(r.get(k) for k in ('truncated','protected','foreign')) else 'observed',
                          candidates=[key for key in ('Invoke','SelectionItem','Value','Toggle','Scroll','ExpandCollapse')
                                      if r['patterns'].get(key)],writes_authorized=False)
        if a.goal=='act':
            require(len(r['steps'])==len(a.policy['steps']) and all(i['verified'] for i in r['steps']),'unverified')
            report.update(uia='observed',route='control_patterns')
        if a.goal=='toggle':
            report.update(uia='observed',route=r['action_route'])
        if a.probe_pixels:
            require(not r['saved'] and not (work/'window.png').exists(),'unexpected_capture')
            report.update(capture='nonblank_discarded')
        elif a.allow_capture:
            frames={}
            for name in (['window'] if a.goal=='capture' else ['before','after'] if a.goal=='act' else ['before','on','restored']):
                data=(work/(name+'.png')).read_bytes()
                require(data.startswith(b'\x89PNG\r\n\x1a\n'),'bad_frame')
                check()
                frames[name]=hashlib.sha256(data).hexdigest()
                (base/(name+'.png')).write_bytes(data)
            report.update(frames=frames,capture='pixels_only')
            if a.goal=='toggle':
                require(frames['before']!=frames['on'] and frames['on']!=frames['restored'],'unchanged_pixels')
                report.update(capture='changed',exact_restore=frames['before']==frames['restored'])
    check()
    return True

def service(a,exe,report,lock):
    version=a.goal=='version'
    args=['--version'] if version else ['api','--hostname','github.com','--method','GET','user','--jq','.type']
    report.update(route='cli' if version else 'api_via_cli',authentication='unknown')
    env={k:v for k,v in os.environ.items() if k.upper() in
         ('PATH','APPDATA','LOCALAPPDATA','USERPROFILE','SYSTEMROOT','TEMP','TMP','WINDIR','PROGRAMDATA')}
    env.update(GH_PROMPT_DISABLED='1',GH_NO_UPDATE_NOTIFIER='1',GH_NO_EXTENSION_UPDATE_NOTIFIER='1')
    check_cancel(lock)
    with tempfile.TemporaryDirectory() as tmp:
        proc=sp.Popen([exe,*args],env=env,cwd=tmp,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.DEVNULL,
                      creationflags=sp.CREATE_NO_WINDOW)
        try:
            end=time.monotonic()+20
            while True:
                check_cancel(lock)
                require(time.monotonic()<end,'service_timeout')
                try:
                    data=proc.communicate(timeout=.1)[0].decode().strip()
                    break
                except sp.TimeoutExpired:pass
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
    require(proc.returncode==0,'service_failed_no_retry')
    if version:
        m=re.match(r'gh version (\d+\.\d+\.\d+)',data)
        require(m,'unexpected_version')
        report.update(version=m.group(1))
    else:
        require(data=='User','unexpected_account_type')
        report.update(authentication='verified_github_cli',account_type=data)
    return True

def file_version(exe,report,lock):
    # No execution of an unknown CLI to learn its version.
    check_cancel(lock)
    lib=c.WinDLL('version')
    size=proto(lib,'GetFileVersionInfoSizeW',D,w.P,H)(str(exe),None)
    require(0<size<=4194304,'version_unavailable')
    buf=c.create_string_buffer(size)
    require(proto(lib,'GetFileVersionInfoW',D,w.P,D,D,H)(str(exe),0,size,buf),'version_read')
    ptr=H()
    length=D()
    require(proto(lib,'VerQueryValueW',D,H,w.P,H,H)(buf,chr(92),c.byref(ptr),c.byref(length))
            and length.value>=16,'version_format')
    words=(D*4).from_address(ptr.value)
    require(words[0]==0xFEEF04BD,'version_signature')
    report.update(route='win32_version',version='.'.join(str(x) for v in words[2:4] for x in (v>>16,v&65535)))
    return True

def policy(a):
    def selector(v):
        return isinstance(v,str) and 0<len(v)<=100 and v.isprintable() and ':' not in v and v!='@'
    def rectangle(v):
        require(re.fullmatch(r'\d{1,4}(,\d{1,4}){3}',v),'rectangle_format')
        r=list(map(int,v.split(',')))
        require(max(r)<=4096 and min(r[2:])>0,'bad_rectangle')
        return r
    require(len(a.mask)+len(a.mask_id)<=32 and all(selector(v) for v in a.mask_id),'mask_limit')
    if a.crop or a.mask or a.mask_id:
        require(a.allow_capture and not a.probe_pixels and a.goal in ('act','toggle','capture'),'image_scope')
    steps=[]
    if a.goal=='act':
        require((a.live or a.dedicated_test) and a.title and len(a.title)<512 and a.plan and a.grant,'explicit_plan_required')
        steps=read(a.plan)
        # Normalize the portable shape before the existing policy and exact grant checks.
        if type(steps)==dict and set(steps)=={'steps'}:
            steps=steps['steps']
            require(type(steps)==list,'expected_steps')
        if type(steps)==list:
            normalized=[]
            for raw in steps:
                if type(raw)==dict and 'action' in raw:
                    require('target' in raw and not set(raw).intersection({'op','id','expected'}),'mixed_plan')
                    op={'click':'button','fill':'input','tab':'tab'}.get(raw['action'])
                    require(op,'unsupported_action')
                    item={k:v for k,v in raw.items() if k not in ('target','action','prior')}
                    if 'prior' in raw:item['expected']=raw['prior']
                    raw=dict(item,op=op,id=raw['target'])
                normalized.append(raw)
            steps=normalized
        # PowerShell pipelines unwrap singleton arrays. Validate either shape identically.
        if type(steps)==dict:steps=[steps]
        require(type(steps)==list,'expected_step_or_array')
        require(1<=len(steps)<=8,'step_limit')
        grants=set()
        for step in steps:
            require(type(step)==dict and selector(step.get('id')),'invalid_step')
            op=step.get('op')
            require(op in ('input','button','tab'),'unsupported_operation')
            fields={'input':{'value'},'button':{'check','expect'},'tab':set()}[op]
            replacing=a.live and op=='input' and 'expected' in step
            if replacing:
                fields.add('expected')
                require(step.get('value')!=step['expected'],'already_satisfied')
            require(set(step)=={'op','id'}|fields,'invalid_fields')
            require(all(type(v)==str and v.isprintable() and 0<len(v)<=(4096 if k in ('value','expected') and a.live else 128) for k,v in step.items()),'bad_value')
            if op=='button':require(selector(step['check']) and not step['check'].startswith('@'),'bad_status_id')
            if op=='input':
                require(not step['id'].startswith('@'),'stable_input_id_required')
            grants.add(('replace' if replacing else op)+':'+step['id'])
        require(set(a.grant)==grants,'grant_mismatch')
    else:require(not a.plan and not a.grant,'plan_scope')
    return dict(live=a.live,readIds=a.read_id,steps=steps,crop=rectangle(a.crop) if a.crop else None,
                masks=[rectangle(v) for v in a.mask],hide=a.mask_id)

def main(argv):
    p=argparse.ArgumentParser()
    p.add_argument('--exe',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--goal',choices=['inspect','capture','toggle','act','account','version'],default='inspect')
    p.add_argument('--plan',type=Path)
    p.add_argument('--grant',action='append',default=[])
    p.add_argument('--crop')
    p.add_argument('--mask',action='append',default=[])
    p.add_argument('--mask-id',action='append',default=[])
    p.add_argument('--binding')
    p.add_argument('--title')
    p.add_argument('--wait-ready',type=int,default=0)
    p.add_argument('--wait-pid',type=int)
    p.add_argument('--visual-button',nargs=2,metavar=('ID','SHA256'))
    p.add_argument('--toggle-id')
    p.add_argument('--allow-capture',action='store_true')
    p.add_argument('--allow-api',action='store_true')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--dedicated-test',action='store_true')
    mode.add_argument('--live',action='store_true')
    p.add_argument('--read-id',action='append',default=[])
    p.add_argument('--probe-pixels',action='store_true')
    p.add_argument('--terminal',type=Path)
    p.add_argument('--name')
    p.add_argument('--ocr',type=Path)
    a=p.parse_args(argv)
    require(not a.live or (a.goal in ('inspect','capture','act') and a.title and len(a.title)<512),'live_title_required')
    require(not a.read_id or a.binding,'inspect_first_then_bind_for_read')
    require(not a.read_id or (a.live and a.binding and a.goal in ('inspect','act') and
            len(a.read_id)<=8 and all(re.fullmatch(r'[a-zA-Z0-9_.-]{1,64}',i) for i in a.read_id)),'read_scope')
    require((a.wait_ready==0 and a.wait_pid is None) or
            (a.goal=='inspect' and (a.live or a.dedicated_test) and a.title and not a.binding and
             1<=a.wait_ready<=30 and a.wait_pid and a.wait_pid>0),'wait_scope')
    a.policy=policy(a)
    if a.visual_button:
        key,digest=a.visual_button
        require(a.goal=='act' and (a.live or a.dedicated_test) and a.binding and a.title and
                re.fullmatch(r'[a-zA-Z0-9_.-]{1,100}',key) and re.fullmatch('[a-f0-9]{64}',digest) and
                len(a.policy['steps'])==1 and a.policy['steps'][0]['op']=='button' and
                a.policy['steps'][0]['id']==key,'visual_scope')
        a.policy['visualDigest']=digest
    exe=a.exe.resolve(strict=True)
    base=a.out.resolve()
    require(exe.is_file() and exe.suffix.lower()=='.exe' and not base.exists(),'bad_target_or_output')
    require(not a.probe_pixels or a.goal=='capture','pixel_probe_scope')
    require(a.allow_api==(a.goal=='account'),'account_scope')
    require(not a.allow_capture or a.goal in ('capture','toggle','act','account'),'capture_scope')
    require(a.goal!='capture' or a.allow_capture,'capture_required')
    require(a.goal not in ('toggle','capture','act') or a.binding,'inspect_first')
    require(a.goal!='toggle' or (a.dedicated_test and a.title and len(a.title)<512 and a.toggle_id
            and re.fullmatch(r'[\w.-]{1,100}',a.toggle_id)),'explicit_test_checkbox_required')
    api=a.goal in ('account','version')
    require(a.goal!='account' or exe.name.lower()=='gh.exe','no_service_adapter')
    if a.goal=='account' and a.allow_capture:
        require(a.terminal and a.name and a.ocr,'terminal_lab_required')
        import lab
        return lab.main(['github','--name',a.name,'--exe',str(a.terminal),'--gh',str(exe),'--allow-api',
                         '--allow-capture','--ocr',str(a.ocr),'--out',str(base)])
    require(not (a.terminal or a.name or a.ocr),'unexpected_lab_options')
    base.mkdir(parents=True)
    report=dict(ok=False,target=exe.name,goal=a.goal,retry=False)
    if a.live:report['mode']='live'
    lock=s.create_event(None,True,False,s.event_name)
    try:
        busy=c.get_last_error()==183
        # Queue only discovery. A delayed write could invalidate user intent.
        if busy and a.goal=='inspect':
            deadline=time.monotonic()+8
            report['waited_for_inventory']=True
            while busy and time.monotonic()<deadline:
                require(lock,'busy')
                check_cancel(lock)
                w.release(lock)
                lock=None
                time.sleep(.15)
                lock=s.create_event(None,True,False,s.event_name)
                busy=c.get_last_error()==183
        require(lock and not busy,'busy')
        if not api:report['ok']=existing(a,exe,report,base,lock)
        elif exe.name.lower()=='gh.exe':report['ok']=service(a,exe,report,lock)
        else:report['ok']=file_version(exe,report,lock)
    except Exception as e:
        report.update(ok=False,error=str(e) if type(e)==RuntimeError else type(e).__name__)
    finally:
        if lock:w.release(lock)
        save(base/'run.json',report)
    print(json.dumps(report))
    return 0 if report['ok'] else 2
