# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Ephemeral, non-interactive Windows desktop for approved local test programs."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess as sp
import os, time, uuid, json, threading
from datetime import datetime

assets=Path(__file__).resolve().parents[1]/'assets'
u=c.WinDLL('user32',use_last_error=True)
k=c.WinDLL('kernel32',use_last_error=True)
H=w.HANDLE
D=w.DWORD
P=w.LPWSTR
def proto(dll,name,result,*args):
    f=getattr(dll,name)
    f.restype=result
    f.argtypes=args
    return f

class SI(c.Structure):
    _fields_=[('cb',D),('reserved',P),('desktop',P),('title',P),('settings',D*8),
              ('show',w.WORD),('size',w.WORD),('other',H),('stdin',H),('stdout',H),('stderr',H)]
class PI(c.Structure):
    _fields_=[('process',H),('thread',H),('pid',D),('tid',D)]
create=proto(u,'CreateDesktopW',H,P,P,H,D,D,H)
close=proto(u,'CloseDesktop',w.BOOL,H)
inputdesk=proto(u,'OpenInputDesktop',H,D,w.BOOL,D)
nameinfo=proto(u,'GetUserObjectInformationW',w.BOOL,H,c.c_int,H,D,c.POINTER(D))
launch=proto(k,'CreateProcessW',w.BOOL,P,P,H,H,w.BOOL,D,H,P,c.POINTER(SI),c.POINTER(PI))
wait=proto(k,'WaitForSingleObject',D,H,D)
release=proto(k,'CloseHandle',w.BOOL,H)
end=proto(k,'TerminateProcess',w.BOOL,H,D)
tidpid=proto(u,'GetWindowThreadProcessId',D,H,c.POINTER(D))
fg=proto(u,'GetForegroundWindow',H)
cb=c.WINFUNCTYPE(w.BOOL,H,H)
enum=proto(u,'EnumDesktopWindows',w.BOOL,H,cb,H)
children=proto(u,'EnumChildWindows',w.BOOL,H,cb,H)
cls=proto(u,'GetClassNameW',c.c_int,H,P,c.c_int)
cid=proto(u,'GetDlgCtrlID',c.c_int,H)
visible=proto(u,'IsWindowVisible',w.BOOL,H)
post=proto(u,'PostMessageW',w.BOOL,H,w.UINT,w.WPARAM,w.LPARAM)

def require(ok,why):
    if not ok: raise RuntimeError(why)
def name(h):
    buf=c.create_unicode_buffer(256)
    require(nameinfo(h,2,buf,c.sizeof(buf),None),'desktop identity unavailable')
    return buf.value
def owner(h):
    p=D()
    tidpid(h,c.byref(p))
    return p.value
def klass(h):
    text=c.create_unicode_buffer(160)
    cls(h,text,len(text))
    return text.value
def windows(desk,pid):
    items=[]
    @cb
    def visit(h,_):
        if owner(h)==pid and visible(h):items.append(h)
        return True
    enum(desk,visit,None)
    return items
def describe(h):
    items=[]
    @cb
    def visit(x,_):
        if visible(x):items.append([klass(x),cid(x)])
        return True
    children(h,visit,None)
    return [klass(h),items]

def spawn(root,desktop,exe,*args):
    si=SI();si.cb=c.sizeof(si);si.desktop=desktop
    pi=PI()
    line=c.create_unicode_buffer(sp.list2cmdline([str(exe),*map(str,args)]))
    if not launch(str(exe),line,None,None,False,sp.CREATE_NO_WINDOW,None,str(root/'private'),c.byref(si),c.byref(pi)):
        raise c.WinError(c.get_last_error())
    release(pi.thread)
    return pi

def run(root,out,target,plan,session):
    token='DesktopControl_'+uuid.uuid4().hex
    folder=root/'private'/'phase35-fixture'
    folder.mkdir(exist_ok=True)
    for filename in ('alpha.txt','beta.txt','gamma.txt'):
        path=folder/filename
        if not path.exists():path.write_text('Desktop Control\n',encoding='utf8')
    require({p.name for p in folder.iterdir()}=={'alpha.txt','beta.txt','gamma.txt'},'unexpected fixture')
    if session.exists(): raise RuntimeError('stop requested')
    desk=create(token,None,None,0,0x43,None)
    require(desk,'cannot create desktop')
    report={'foreground_hits':0,'samples':0,'apps':{},'separate':False}
    event=proto(k,'CreateEventW',H,H,w.BOOL,w.BOOL,P)(None,True,False,'Local\\'+token+'_stop')
    if not event:
        close(desk)
        raise RuntimeError('stop_event')
    signal=proto(k,'SetEvent',w.BOOL,H)
    escape=proto(u,'GetAsyncKeyState',c.c_short,c.c_int)
    owned=[]
    finished=threading.Event()
    def monitor():
        while not finished.wait(.01):
            report['samples']+=1
            if escape(27)<0 or session.exists() or report['foreground_hits']:
                signal(event)
                report['cancelled']=True
            if owner(fg()) in [p.pid for p in owned]: report['foreground_hits']+=1
    watcher=threading.Thread(target=monitor,daemon=True)
    watcher.start()
    try:
        original=inputdesk(0,False,1)
        require(original,'input desktop unavailable')
        try:
            report['separate']=name(desk)==token and name(original)!=token
            require(report['separate'],'not isolated')
            for app,exe,args in [('charmap',Path(os.environ['WINDIR'])/'System32/charmap.exe',[]),
                                  ('7zFM',Path(os.environ['ProgramFiles'])/'7-Zip/7zFM.exe',[folder]),
                                  ('ControlLab',root/'private/ControlLab.exe',[])]:
                if app!=target:continue
                require(wait(event,0)==258,'cancelled')
                require(exe.is_file(),'missing app')
                pi=spawn(root,token,exe,*args);owned.append(pi)
                for _ in range(70):
                    require(wait(event,0)==258,'cancelled')
                    wins=windows(desk,pi.pid)
                    if wins:break
                    require(wait(pi.process,0)==258,'app exited')
                    time.sleep(.1)
                time.sleep(.55)
                wins=windows(desk,pi.pid)
                wins=[x for x in wins if klass(x) not in ('UAC_InputIndicatorOverlayWnd','UAC Input Indicator')]
                require(len(wins)==1 and not windows(original,pi.pid),'wrong desktop or window count')
                h=wins[0]
                report['apps'][app]=dict(separate=True,controls=describe(h))
                times=(c.c_ulonglong*4)()
                gettimes=proto(k,'GetProcessTimes',w.BOOL,H,H,H,H,H)
                require(gettimes(pi.process,*[c.byref(times,8*i) for i in range(4)]),'no start time')
                plan['mode']='isolated'
                plan['binding']=dict(desktop=token,pid=pi.pid,window=h,started=str(times[0]))
                require(wait(event,0)==258 and watcher.is_alive(),'cancelled')
                path=root/'request.json'
                path.write_text(json.dumps(plan),encoding='utf8')
                cli=spawn(root,token,root/'private/Desktop.exe','run_plan',path)
                owned.append(cli)
                deadline=time.monotonic()+19
                while wait(cli.process,30)==258:
                    if time.monotonic()>deadline or not watcher.is_alive():
                        signal(event)
                        raise RuntimeError('worker interrupted; outcome unknown')
                records=list((root/'results/phase3').glob('*-'+str(cli.pid)+'.json'))
                require(len(records)==1,'missing evidence; outcome unknown')
                result=json.loads(records[0].read_text(encoding='utf8'))
                result['evidence']=str(out/'steps.json')
                (out/'steps.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
                require(result['ok'] and result['step']==len(plan['steps']) and not result['unconfirmed'],
                        result['error'] or 'unverified')
                report['steps']=result['step']
                report['ms']=result['elapsed_ms']
                report['dry_run']=result['output']['dry_run']
                require(not windows(original,pi.pid),'window on primary')
            require(target in report['apps'] and not report.get('cancelled'),'manual stop')
            report['plans_verified']=True
        finally:close(original)
    finally:
        report['exited']=[]
        report['forced_exits']=0
        for p in reversed(owned):
            if wait(p.process,0)==258:
                for h in windows(desk,p.pid):
                    if owner(h)==p.pid:post(h,16,0,0)
                if wait(p.process,2500)==258:
                    report['forced_exits']+=1
                    end(p.process,3)
            report['exited'].append(wait(p.process,2000)==0)
            release(p.process)
        finished.set();watcher.join();release(event)
        report['closed']=bool(close(desk))
        (out/'run.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    require(report['closed'] and report['forced_exits']==0 and all(report['exited']) and report['samples'] and not report['foreground_hits'],'cleanup or foreground')
    return report
