# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""One-shot probes of trusted, disposable Windows GUI instances."""
import argparse, ctypes as c, hashlib, json, os, socket, struct, tempfile, time, uuid
from pathlib import Path
import sessions as s
from sessions import win, require, read, save, proto, D, H

def check_port(pid,port):
    # Accept only the loopback listener owned by the freshly launched app.
    query=proto(c.WinDLL('iphlpapi'),'GetExtendedTcpTable',D,H,c.POINTER(D),D,D,D,D)
    n=D()
    require(query(None,c.byref(n),0,socket.AF_INET,3,0)==122,'tcp_table')
    table=c.create_string_buffer(n.value)
    require(query(table,c.byref(n),0,socket.AF_INET,3,0)==0,'tcp_query')
    for i in range(D.from_buffer(table).value):
        _,addr,p,_,_,owner=struct.unpack_from('<6I',table,4+24*i)
        if socket.ntohs(p&65535)==port and owner==pid:
            require(addr==0x0100007f,'non_loopback')
            return
    raise RuntimeError('unowned_listener')

def inspect_electron(cfg,base,report,guard,windows,wins,pid,job,token,folder):
    def check():
        guard()
        require(windows()==wins,'unexpected_window')
        active=win.inputdesk(0,False,1)
        try:require(active and win.name(active)!=token,'desktop_active')
        finally:
            if active:win.close(active)
    check()
    profile=Path(cfg['cwd'])/'profile'
    portfile=profile/'DevToolsActivePort'
    until=time.monotonic()+12
    while not portfile.is_file():
        check()
        require(time.monotonic()<until,'no_profile_port')
        time.sleep(.1)
    require(not portfile.is_symlink() and portfile.stat().st_size<512,'invalid_endpoint')
    port=int(portfile.read_text().splitlines()[0])
    require(1024<=port<=65535,'port_range')
    check_port(pid,port)
    save(folder/'job.json',dict(port=port,mode=cfg['web'],actions=cfg['actions'],url=cfg['url'],click=cfg['click'],expect=cfg['expect']))
    check()
    proc=s.spawn(job,token,cfg['node'],folder,[s.paths/'drivers/installed.cjs'],cfg['environment'])
    try:
        deadline=time.monotonic()+60
        while win.wait(proc.process,40)==258:
            check()
            require(time.monotonic()<deadline,'driver_timeout')
        check()
        require((folder/'result.json').exists(),'no_driver_result')
        result=read(folder/'result.json')
        save(base/'inspection.json',result)
        if not result['ok']:
            raise RuntimeError(result.get('error','driver_failed'))
        require(len(result['frames'])==len(cfg['actions'])+1,'incomplete_capture')
        for i,frame in enumerate(result['frames']):
            data=(folder/f'{i}.png').read_bytes()
            require(data.startswith(b'\x89PNG\r\n\x1a\n') and len(data)>1800 and
                    hashlib.sha256(data).hexdigest()==frame['sha256'],'bad_image')
            (base/f'{i}.png').write_bytes(data)
        report.update(actions=cfg['actions'],frames=len(result['frames']),listener_owner_verified=True)
    finally:
        if win.wait(proc.process,0)==258:
            win.end(proc.process,2)
            win.wait(proc.process,1500)
        win.release(proc.process)

def electron(a,base,exe,mode):
    require(a.node and not a.plan and not a.allow and not a.arg,'electron_options')
    node=Path(a.node).resolve(strict=True)
    require(node.name.lower()=='node.exe','node_required')
    if mode=='vscode':
        require(not a.click and not a.expect and not a.url and all(x in ('search','explorer','chat','copilotMenu') for x in a.action),'bad_action')
    else:
        require(a.url and a.url.startswith(('file:///','app://')) and not a.action,'local_renderer_only')
        if a.click or a.expect:
            require(all(v and len(v)<=80 and v.isprintable() for v in [a.click,a.expect]),'click_requires_expectation')
            a.action=['verifiedClick']
    require(len(a.action)<=6 and not set(a.action[:-1]).intersection({'chat','copilotMenu'}),'chat_last')
    with tempfile.TemporaryDirectory(prefix='dc-app-') as tmp:
        work=Path(tmp)
        user=work/'profile'/'User'
        user.mkdir(parents=True)
        ext=work/'extensions'
        ext.mkdir()
        args=['--user-data-dir='+str(user.parent),'--remote-debugging-port=0','--remote-debugging-address=127.0.0.1',
              '--disable-gpu','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows',
              '--disable-background-networking','--no-first-run']
        if exe.name.lower()=='draw.io.exe':
            args+=['--disable-update']
        if mode=='vscode':
            save(user/'settings.json',{'telemetry.telemetryLevel':'off','update.mode':'none',
                'extensions.autoCheckUpdates':False,'extensions.autoUpdate':False,'workbench.startupEditor':'none',
                'workbench.secondarySideBar.defaultVisibility':'hidden','window.restoreWindows':'none',
                'workbench.tips.enabled':False,'window.commandCenter':False,'chat.commandCenter.enabled':False,
                'breadcrumbs.enabled':False,'window.title':'Desktop QA','security.workspace.trust.enabled':True})
            args+=['--extensions-dir='+str(ext),'--new-window','--skip-welcome','--skip-release-notes','--locale=en']
        env={k:v for k,v in os.environ.items() if k.upper() in
             ('WINDIR','SYSTEMROOT','COMSPEC','SYSTEMDRIVE','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMDATA',
              'USERPROFILE','USERNAME','APPDATA','LOCALAPPDATA','HOMEDRIVE','HOMEPATH','PROCESSOR_ARCHITECTURE',
              'NUMBER_OF_PROCESSORS','PATH','PATHEXT','OS')}
        env.update(TEMP=tmp,TMP=tmp)
        if mode=='vscode':
            (work/'sample.txt').write_text('Desktop QA',encoding='utf8')
            args.append(str(work/'sample.txt'))
        cfg=dict(exe=str(exe),args=args,cwd=tmp,title=None,allow=[],capture=True,installed=True,web=mode,
                 actions=a.action,click=a.click,expect=a.expect,node=str(node),url=a.url,environment=env)
        s.serve(base,cfg)
    return read(base/'run.json')

def main(argv):
    p=argparse.ArgumentParser()
    p.add_argument('--exe',required=True,type=Path)
    p.add_argument('--mode',choices=['auto','vscode','electron','native'],default='auto')
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--node')
    p.add_argument('--url')
    p.add_argument('--title')
    p.add_argument('--click')
    p.add_argument('--expect')
    p.add_argument('--action',action='append',default=[])
    p.add_argument('--arg',action='append',default=[])
    p.add_argument('--allow',action='append',default=[])
    p.add_argument('--plan',type=Path)
    p.add_argument('--allow-capture',action='store_true',required=True)
    p.add_argument('--trusted-disposable',action='store_true',required=True)
    a=p.parse_args(argv)
    exe=a.exe.resolve(strict=True)
    require(exe.is_file() and exe.suffix.lower()=='.exe','bad_executable')
    code=exe.name.lower() in ('code.exe','code - insiders.exe','codium.exe')
    mode=a.mode
    if mode=='auto':
        mode='vscode' if code else 'electron' if (exe.parent/'resources/app.asar').exists() else 'native'
    require(not code or mode=='vscode','profile_required')
    require(mode!='vscode' or code,'not_code')
    require(mode!='native' or not (exe.parent/'resources/app.asar').is_file(),'profile_required')
    require(not any(x.lower().startswith(('--remote-debugging','--user-data-dir','--inspect'))
                    for x in a.arg),'reserved_flag')
    require(not a.title or mode=='native','title_native_only')
    base=a.out.resolve()
    require(not base.exists(),'use_new_output')
    base.mkdir(parents=True)
    if mode=='native':result=native(a,base,exe)
    else:result=electron(a,base,exe,mode)
    print(json.dumps(result))
    return 0 if result['ok'] else 2

def candidates(controls):
    """Suggest unique UIA selectors. Never turn a suggestion into a grant."""
    from collections import Counter
    ids=Counter(n['id'] for n in controls)
    labels=Counter((n['role'],n['name']) for n in controls)
    patterns={'Toggle':'toggle','SelectionItem':'select','Invoke':'click',
              'ExpandCollapse':'expand','Scroll':'scroll','Value':'input'}
    for n in controls:
        key=n['id']
        if not key or ids[key]!=1 or key.startswith('@'):
            if not n['name'] or labels[n['role'],n['name']]!=1:continue
            key='@'+n['role']+'='+n['name']
        if not n['enabled'] or not n['visible'] or ':' in key or len(key)>128:continue
        ops=[op for pat,op in patterns.items() if pat+'PatternIdentifiers' in n['patterns']
             and (op!='input' or n['role']=='Edit')]
        if ops:yield dict(selector=key,role=n['role'],possible=ops)


def native(a,base,exe):
    import threading
    require(not a.action and not a.url and not a.node,'native_options')
    require(not a.allow or (a.title and a.plan),'pin_title_and_plan')
    require(not a.click and not a.expect,'use_native_plan')
    steps=s.validate(read(a.plan),a.allow) if a.plan else []
    key=uuid.uuid4().hex
    work=s.directory(key)
    work.mkdir(parents=True)
    cfg=dict(exe=str(exe),cwd=str(exe.parent),title=a.title,args=a.arg,allow=a.allow,
             capture=True,size=None,inventory=True)
    thread=threading.Thread(target=s.serve,args=(work,cfg))
    thread.start()
    info=dict(driver='uia',frames=[],controls=[])
    def request(cmd,*args):
        data=s.dispatch([cmd,'--session',key,*args])
        require(data.get('ok'),data.get('error') or 'worker_error')
        return data['results'][0]['data']
    def capture():
        f=request('capture')
        image=Path(f['path']).read_bytes()
        require(hashlib.sha256(image).hexdigest()==f['sha256'],'image_changed')
        (base/(str(len(info['frames']))+'.png')).write_bytes(image)
        info['frames'].append(dict(size=f['size'],sha256=f['sha256'],nodes=f['nodes']))
    try:
        ready=s.await_result(work,work/'ready.json',38)
        require(ready.get('ok'),ready.get('error','not_ready'))
        nodes=request('capabilities')
        info.update(controls=nodes,candidates=list(candidates(nodes)),title=ready.get('title'),windowClass=ready.get('windowClass'),actions=sorted(
            set(p for n in nodes for p in n.get('patterns',[]))))
        save(base/'inspection.json',info)
        capture()
        if steps:
            # Only the prevalidated snapshot is passed to the worker.
            plan=base/'steps.json'
            save(plan,steps)
            outcome=s.dispatch(['act','--session',key,'--file',str(plan)])
            save(base/'actions.json',outcome)
            require(outcome['ok'],outcome.get('error') or 'action_failed')
            capture()
        info['ok']=True
    except Exception as ex:
        info['error']=str(ex) if isinstance(ex,RuntimeError) else type(ex).__name__
    finally:
        if (work/'ready.json').exists() and not (work/'run.json').exists():
            try:s.dispatch(['close','--session',key])
            except RuntimeError:pass
        thread.join(25)
        save(base/'inspection.json',info)
    run=read(work/'run.json') if (work/'run.json').exists() else dict(ok=False,error='cleanup_pending')
    if not info.get('ok'):
        run.update(ok=False,error=info.get('error','incomplete'))
    run.update(frames=len(info['frames']),controls=len(info['controls']))
    save(base/'run.json',run)
    return run
