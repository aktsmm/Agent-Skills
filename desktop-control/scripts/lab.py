# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Private, operator-provisioned app profiles. No debugger or global input."""
import argparse, ctypes as c, subprocess, hashlib, json, os, re, secrets, shutil, sys, tempfile, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sessions as s
from sessions import win, require, save, read

def location(key):
    require(re.fullmatch('[a-z][a-z0-9-]{2,39}',key),'bad_lab_name')
    root=Path(os.environ['LOCALAPPDATA'])/'DesktopControl'/'Labs'
    lab=root/key
    for item in (root.parent,root,lab,lab/'profile',lab/'extensions',lab/'lab.json'):
        require(item.resolve()==item.absolute(),'redirected_lab')
    return lab

def arguments(lab):
    return ['--user-data-dir='+str(lab/'profile'),'--extensions-dir='+str(lab/'extensions'),
            '--new-window','--skip-welcome','--skip-release-notes','--locale=en']

def main(argv):
    p=argparse.ArgumentParser()
    p.add_argument('operation',choices=['prepare','check','ask','terminal','github'])
    p.add_argument('--name',required=True)
    p.add_argument('--exe',type=Path,required=True)
    p.add_argument('--ocr',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--allow-capture',action='store_true')
    p.add_argument('--allow-send',action='store_true')
    p.add_argument('--copilot',type=Path)
    p.add_argument('--reviewed-electron',action='store_true')
    p.add_argument('--expect')
    p.add_argument('--gh',type=Path)
    p.add_argument('--allow-api',action='store_true')
    a=p.parse_args(argv)
    github=a.operation=='github'
    require(github==a.allow_api,'api_scope')
    if github:require(a.gh and a.gh.resolve(strict=True).name.lower()=='gh.exe','gh_required')
    via_cli=a.operation=='terminal'
    lab=location(a.name)
    exe=a.exe.resolve(strict=True)
    code=exe.name.lower() in ('code.exe','code - insiders.exe')
    require(exe.is_file() and exe.suffix.lower()=='.exe','invalid_exe')
    require(code != a.reviewed_electron,'unsupported_adapter')
    if not code:
        require((exe.parent/'resources/app.asar').is_file(),'review_packaged_app')
        require(a.operation in ('check','prepare') and not a.allow_send,'read_only')
        if a.operation=='check':
            require(a.expect and a.expect.isprintable() and 3<=len(a.expect)<=60,'expected_label')
    spec=dict(exe=str(exe),adapter='vscode' if code else 'electron',version=1)
    launch=arguments(lab) if code else ['--user-data-dir='+str(lab/'profile'),'--lang=en-US']
    if exe.name.lower()=='draw.io.exe':launch+=['--disable-update']
    if a.operation=='prepare':
        require(not lab.exists(),'lab_exists')
        lab.mkdir(parents=True)
        user=lab/'profile'/'User'
        user.mkdir(parents=True)
        (lab/'extensions').mkdir()
        if code:save(user/'settings.json',{'telemetry.telemetryLevel':'off','update.mode':'none',
              'extensions.autoUpdate':False,'window.title':'Desktop QA 810','window.restoreWindows':'none',
              'workbench.startupEditor':'none','workbench.tips.enabled':False,'window.commandCenter':False,
              'chat.commandCenter.enabled':False,'workbench.secondarySideBar.defaultVisibility':'visible',
              'editor.accessibilitySupport':'on'})
        save(lab/'lab.json',spec)
        print(json.dumps(dict(ok=True,manual_launch=[str(exe),*launch])))
        return 0
    require(read(lab/'lab.json')==spec and (lab/'profile').is_dir() and (lab/'extensions').is_dir(),'wrong_lab')
    require(a.out and not a.out.exists() and a.allow_capture and a.ocr,'new_output_and_capture_required')
    require((via_cli or a.allow_send==(a.operation=='ask')),'send_scope')
    ocr=a.ocr.resolve(strict=True)
    require(ocr.name.lower()=='tesseract.exe','ocr_required')
    base=a.out.resolve()
    require(not base.is_relative_to(lab),'private_output_required')
    # No handoff to a running instance. Only the exit status leaves PowerShell.
    probe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    cmd=r"""$ErrorActionPreference='Stop'
$items=Get-CimInstance Win32_Process -Filter "Name='$env:LAB_EXE'"
foreach($item in $items){
 if(!$item.CommandLine -or $item.CommandLine.Replace('/','\').IndexOf($env:LAB_PROFILE,[StringComparison]::OrdinalIgnoreCase) -ge 0){exit 2}
}
exit 0"""
    require(re.fullmatch(r'[\w. -]+\.exe',exe.name,re.I),'unsupported_name')
    result=subprocess.run([probe,'-NonInteractive','-NoProfile','-Command',cmd],
         env=dict(os.environ,LAB_EXE=exe.name,LAB_PROFILE=str(lab/'profile')),
         creationflags=subprocess.CREATE_NO_WINDOW,timeout=15,capture_output=True)
    require(result.returncode==0,'profile_busy_or_unknown')
    base.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='desktop-lab-') as tmp:
        bridge=Path(tmp)/'bridge'
        bridge.mkdir()
        save(bridge/'package.json',dict(name='lab-check',publisher='desktop-qa',version='0.0.1',
             engines={'vscode':'^1.100.0'},main='./lab.cjs',activationEvents=['onStartupFinished']))
        if github:
            save(bridge/'github.json',dict(exe=str(a.gh.resolve())))
        if via_cli:
            require(a.copilot and a.copilot.resolve(strict=True).name.lower()=='copilot.exe','cli_required')
            servers=Path.home()/'.copilot/mcp-config.json'
            names=list(read(servers)['mcpServers']) if servers.exists() else []
            require(all(re.fullmatch(r'[a-zA-Z0-9_.-]+',n) for n in names),'invalid_server_name')
            save(bridge/'cli.json',dict(exe=str(a.copilot.resolve()),servers=names,route=a.operation))
        shutil.copyfile(s.paths/'drivers/lab.cjs',bridge/'lab.cjs')
        args=launch+['--disable-gpu','--disable-renderer-backgrounding',
              '--disable-backgrounding-occluded-windows']
        if code:args.append('--extensionDevelopmentPath='+str(bridge))
        env={k:v for k,v in os.environ.items() if k.upper() in
             ('WINDIR','SYSTEMROOT','COMSPEC','SYSTEMDRIVE','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMDATA',
              'USERPROFILE','USERNAME','APPDATA','LOCALAPPDATA','HOMEDRIVE','HOMEPATH','PROCESSOR_ARCHITECTURE',
              'NUMBER_OF_PROCESSORS','PATH','PATHEXT','OS')}
        env.update(TEMP=tmp,TMP=tmp)
        s.serve(base,dict(exe=str(exe),cwd=tmp,args=args,environment=env,installed=True,web=spec['adapter']+'-lab',expect=a.expect,
                title=None,allow=[],capture=True,lab=str(bridge),route=a.operation,send=a.allow_send,ocr=str(ocr)))
    report=read(base/'run.json')
    print(json.dumps(report))
    return 0 if report['ok'] else 2

def inspect_lab(cfg,base,report,guard,windows,wins,pid,job,token,folder):
    bridge=Path(cfg['lab'])
    report.update(dispatch='none',frames=0)
    def check():
        guard()
        require(windows()==wins,'unexpected_window')
        active=win.inputdesk(0,False,1)
        try:require(active and win.name(active)!=token,'desktop_active')
        finally:
            if active:win.close(active)
        if cfg['route']=='github' and (bridge/'dispatch').exists():
            report['dispatch']='attempted'
        if (bridge/'cli_failed').exists() and (bridge/'failure.json').exists():
            report['cli_failure']=read(bridge/'failure.json')
        for err in ('unexpected_content','sign_in_required','ambiguous_account','command_failed','context_changed','cli_failed','invalid_response'):
            require(not (bridge/err).exists(),err)
    def pause(seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            check()
            time.sleep(.08)
    def worker(exe,args):
        check()
        proc=s.spawn(job,token,exe,folder,args,cfg['environment'])
        try:
            end=time.monotonic()+10
            while win.wait(proc.process,50)==258:
                check()
                require(time.monotonic()<end,'worker_timeout')
        finally:win.release(proc.process)
        check()
    def snapshot():
        frame=folder/secrets.token_hex(6)
        frame.mkdir()
        png=frame/'client.png'
        txt=frame/'ocr.txt'
        worker(sys.executable,['-I','-B',__file__,wins[0],pid,token,png])
        require(png.exists(),'capture_failed')
        worker(cfg['ocr'],[png,frame/'ocr','-l','eng','--psm','11'])
        require(txt.exists(),'ocr_failed')
        text=txt.read_text(encoding='utf8')
        require(len(text.strip())>20,'unreadable')
        require(not re.search(r'sign in|log in|authorize|consent|allow access|password|trust the authors|verification code|cancel\b',text,re.I),'interaction_required')
        return text,png.read_bytes()
    def record(png):
        i=report['frames']
        (base/f'{i}.png').write_bytes(png)
        report['frames']+=1
        report.setdefault('hashes',[]).append(hashlib.sha256(png).hexdigest())
    if cfg['web']=='electron-lab':
        report['route']='electron-read-only'
        pause(3)
        text,png=snapshot()
        require(cfg['expect'].casefold() in text.casefold(),'expected_label_missing')
        record(png)
        report['label_verified']=True
        return
    end=time.monotonic()+30
    while not (bridge/'opened').exists():
        check()
        require(time.monotonic()<end,'chat_not_ready')
        pause(.2)
    report['route']=cfg['route']
    if cfg['route'] in ('check','ask'):report['github_account']=True
    pause(2)
    text,png=snapshot()
    record(png)
    if cfg['route']=='github':
        require('terminal' in text.lower() and (bridge/'verified').exists(),'terminal_unverified')
        require(re.search(r'(?m)^\s*User\s*$',text) and 'github' in text.lower(),'account_not_visible')
        report.update(authentication='verified_github_cli',account_type='User',evidence='ocr',
                      dispatch='verified',service='api_via_cli')
        return
    if cfg['route']=='terminal':
        require('terminal' in text.lower(),'terminal_not_visible')
    else:require(re.search(r'\bchat\b',text,re.I),'chat_not_visible')
    if not cfg['send']:return
    a,b=[10000+secrets.randbelow(30000) for _ in range(2)]
    require(str(a+b) not in text,'ambiguous_answer')
    check()
    report.update(question=f'{a} + {b}',dispatch='unknown_do_not_retry')
    save(base/'request.json',dict(question=report['question'],automatic_retry=False))
    save(bridge/'send.json',dict(a=a,b=b))
    end=time.monotonic()+60
    while time.monotonic()<end:
        pause(1)
        if not (bridge/'dispatch').exists():continue
        report['dispatch']='attempted'
        if (bridge/'actual').exists():
            actual=(bridge/'actual').read_text()
            require(actual==str(a+b),'incorrect_answer')
            report['cli_answer']=actual
        if cfg['route']=='terminal' and 'cli_answer' not in report:continue
        text,png=snapshot()
        if report['frames']==1 and cfg['route']=='terminal':record(png)
        if str(a) in text and str(b) in text and re.search(r'(?m)^\s*'+str(a+b)+r'\s*$',text):
            if report['hashes'][-1]!=hashlib.sha256(png).hexdigest():record(png)
            report.update(answer=str(a+b),dispatch='verified',evidence='ocr')
            return
    raise RuntimeError('answer_unverified')

if __name__=='__main__':
    import window_png as cap
    hwnd,pid,token=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
    require(win.owner(hwnd)==pid and token.startswith('DesktopControl_') and
            win.name(cap.desk(cap.thread()))==token and win.name(cap.desk(win.tidpid(hwnd,None)))==token,'wrong_window')
    bounds=win.w.RECT()
    require(cap.rect(hwnd,c.byref(bounds)),'bounds')
    Path(sys.argv[4]).write_bytes(cap.render_client(hwnd,bounds.right,bounds.bottom,3))
