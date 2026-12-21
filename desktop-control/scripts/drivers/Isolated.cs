// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;

partial class Desktop {
    public class Binding {
        public string desktop{get;set;}
        public int pid{get;set;}
        public long window{get;set;}
        public string started{get;set;}
    }
    [DllImport("kernel32")]static extern uint GetCurrentThreadId();
    [DllImport("user32")]static extern IntPtr GetThreadDesktop(uint thread);
    [DllImport("user32")]static extern IntPtr OpenInputDesktop(uint flags,bool inherit,uint access);
    [DllImport("user32")]static extern bool CloseDesktop(IntPtr d);
    [DllImport("user32",CharSet=CharSet.Unicode)]static extern bool GetUserObjectInformation(IntPtr h,int index,StringBuilder buffer,int bytes,out int size);
    [DllImport("user32",CharSet=CharSet.Unicode)]static extern int GetClassName(IntPtr h,StringBuilder buffer,int size);
    [DllImport("user32")]static extern int GetDlgCtrlID(IntPtr h);
    delegate bool Visitor(IntPtr h,IntPtr data);
    [DllImport("user32")]static extern bool EnumChildWindows(IntPtr h,Visitor visit,IntPtr data);
    [DllImport("user32",EntryPoint="SendMessageTimeoutW")]static extern IntPtr Message(IntPtr h,uint msg,IntPtr w,IntPtr l,uint flags,uint ms,out IntPtr result);
    [DllImport("user32",EntryPoint="PostMessageW")]static extern bool PostKey(IntPtr h,uint msg,IntPtr w,IntPtr l);
    static string Desk(IntPtr h){
        int n;var b=new StringBuilder(256);
        Require(h!=IntPtr.Zero && GetUserObjectInformation(h,2,b,512,out n),"no_desktop");
        return b.ToString();
    }
    static string ClassName(IntPtr h){
        var b=new StringBuilder(128);Require(GetClassName(h,b,128)>0,"no_class");return b.ToString();
    }
    static EventWaitHandle isolatedStop;
    static bool chars;
    static string deskName;
    static IntPtr control;
    static void VerifyNative(){
        Check();
        int id;
        uint tid=GetWindowThreadProcessId(hwnd,out id);
        Require(id==proc.Id && Desk(GetThreadDesktop(tid))==deskName && GetAncestor(hwnd,2)==hwnd &&
            ClassName(hwnd)==(chars?"#32770":"7-Zip::FM"),"window_replaced");
        Require(GetWindowThreadProcessId(control,out id)!=0 && id==proc.Id && GetAncestor(control,2)==hwnd &&
            ClassName(control)==(chars?"RICHEDIT50W":"SysListView32") && GetDlgCtrlID(control)==(chars?104:1001) &&
            IsWindowVisible(control) && IsWindowEnabled(control),"control_replaced");
    }
    static void CheckIsolation(){
        Require(!isolatedStop.WaitOne(0),"stopped");
        IntPtr active=OpenInputDesktop(0,false,1);
        try{Require(!String.Equals(Desk(active),deskName,StringComparison.OrdinalIgnoreCase),"desktop_active");}
        finally{if(active!=IntPtr.Zero)CloseDesktop(active);}
    }
    static void BindIsolation(Plan p){
        Binding b=p.binding;
        Require(b!=null && b.desktop!=null && System.Text.RegularExpressions.Regex.IsMatch(b.desktop,@"^DesktopControl_[a-f0-9]{32}$"),"invalid_binding");
        deskName=b.desktop;
        Require(Desk(GetThreadDesktop(GetCurrentThreadId()))==deskName,"not_isolated");
        Require(EventWaitHandle.TryOpenExisting(@"Local\"+deskName+"_stop",out isolatedStop),"no_supervisor");
        CheckIsolation();
        proc=Process.GetProcessById(b.pid);
        string path=p.app=="ControlLab"?labPath:chars?Path.Combine(Environment.SystemDirectory,"charmap.exe"):
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),@"7-Zip\7zFM.exe");
        Require(proc.StartTime.ToFileTimeUtc().ToString()==b.started && String.Equals(proc.MainModule.FileName,path,StringComparison.OrdinalIgnoreCase),"wrong_app");
        hwnd=new IntPtr(b.window);
        Check();
        int actual;
        uint tid=GetWindowThreadProcessId(hwnd,out actual);
        Require(actual==proc.Id && Desk(GetThreadDesktop(tid))==deskName && GetAncestor(hwnd,2)==hwnd,"wrong_window");
    }
    static void BindNative(Plan p){
        BindIsolation(p);
        var hits=new List<IntPtr>();
        EnumChildWindows(hwnd,delegate(IntPtr h,IntPtr data){
            if(GetDlgCtrlID(h)==(chars?104:1001))hits.Add(h);
            return true;
        },IntPtr.Zero);
        Require(hits.Count==1,"ambiguous_control");
        control=hits[0];VerifyNative();
    }
    static long Msg(uint m,long w,long l){
        IntPtr reply;
        Require(Message(control,m,new IntPtr(w),new IntPtr(l),34,500,out reply)!=IntPtr.Zero,"message_timeout");
        return reply.ToInt64();
    }
    static string TextValue(IntPtr h,int max){
        IntPtr old=control;
        IntPtr buf=Marshal.AllocHGlobal((max+1)*2);
        try{
            control=h;
            long size=Msg(14,0,0);Require(size>=0 && size<=max,"unexpected_length");
            int count=(int)Msg(13,max+1,buf.ToInt64());
            Require(count==size,"text_changed");
            return Marshal.PtrToStringUni(buf,count);
        }finally{control=old;Marshal.FreeHGlobal(buf);}
    }
    static Dictionary<string,string> State(){
        VerifyNative();
        var d=new Dictionary<string,string>();
        if(chars)d["Text"]=TextValue(control,64);
        else{
            string expected=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"phase35-fixture");
            Require(TextValue(hwnd,512).TrimEnd('\\').Equals(expected,StringComparison.OrdinalIgnoreCase),"unexpected_folder");
            long count=Msg(0x1004,0,0);
            Require(count==3,"unexpected_count");
            d["Count"]=count.ToString();
            d["Selected"]=Msg(0x100c,-1,2).ToString();
            d["SelectedCount"]=Msg(0x1032,0,0).ToString();
        }
        return d;
    }
    static void DispatchNative(Step s,Dictionary<string,string> before){
        if(chars){
            Require(before["Text"]=="","occupied");
            IntPtr value=Marshal.StringToHGlobalUni(s.value);
            try{VerifyNative();pending=true;Msg(0xc2,1,value.ToInt64());}
            finally{Marshal.FreeHGlobal(value);}
        }else{
            int key=s.value=="0"?36:35;
            VerifyNative();pending=true;
            Require(PostKey(control,256,new IntPtr(key),new IntPtr(1)),"post_failed");
            VerifyNative();
            Require(PostKey(control,257,new IntPtr(key),new IntPtr(unchecked((int)0xc0000001))),"post_failed");
        }
    }
    static object NativePlan(Plan p){
        Require(p.app=="7zFM"||p.app=="charmap","unsupported_app");
        chars=p.app=="charmap";
        foreach(var s in p.steps){
            Require(s.name==null && s.role==null && s.expect_id==null,"bad_selector");
            if(s.Changes())Require(chars?s.op=="input" && s.id=="Text" && s.value.Length>0 && !s.value.Any(Char.IsControl):
                s.op=="select" && s.id=="Selected" && (s.value=="0"||s.value=="2"),"action_not_allowed");
            if(s.id!=null)Require(chars?s.id=="Text":new[]{"Selected","Count","SelectedCount"}.Contains(s.id),"unknown_field");
        }
        BindNative(p);
        var baseline=State();
        foreach(var s in p.steps){
            index++;long t=clock.ElapsedMilliseconds;
            var state=State();object data=null;string outcome="verified";
            if(s.op=="capabilities")data=new{mode="isolated",app=p.app,action=chars?"input":"select",global_input=false};
            else if(s.op=="observe"||s.op=="find")data=state.Where(a=>s.id==null||a.Key==s.id).Select(a=>new{id=a.Key,value=chars?null:a.Value}).ToArray();
            else if(s.op=="diff"){data=state.Keys.Where(x=>baseline[x]!=state[x]).ToArray();baseline=state;}
            else if(s.op=="evidence")data=new{completed=log.Count};
            else if(p.dry_run)outcome="not_executed";
            else{
                if(s.Changes()){
                    if(state[s.id]==s.value && (chars||state["SelectedCount"]=="1"))outcome="already_satisfied";
                    else DispatchNative(s,state);
                }
                long deadline=clock.ElapsedMilliseconds+(s.timeout_ms==0?2000:s.timeout_ms);
                while(true){
                    state=State();
                    if(state[s.id]==s.value && (!s.Changes()||chars||state["SelectedCount"]=="1"))break;
                    Require(s.op!="assert","assert_failed");
                    Require(clock.ElapsedMilliseconds<deadline,"timeout");
                    Thread.Sleep(40);
                }
                pending=false;
            }
            VerifyNative();
            log.Add(new{step=index,op=s.op,outcome=outcome,ms=clock.ElapsedMilliseconds-t,data=data});
        }
        return new{app=p.app,mode=p.mode,steps=log.Count,dry_run=p.dry_run};
    }
}
