// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Threading;
using System.Runtime.InteropServices;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using System.Windows.Automation;
using E=System.Windows.Automation.AutomationElement;

partial class Desktop {
    [DllImport("user32")]static extern IntPtr GetForegroundWindow();
    [DllImport("user32")]static extern IntPtr GetAncestor(IntPtr h,uint flag);
    [DllImport("user32")]static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32")]static extern bool IsIconic(IntPtr h);
    [DllImport("user32")]static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32")]static extern short GetAsyncKeyState(int k);
    [DllImport("user32")]static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    [StructLayout(LayoutKind.Sequential)] struct Point { public int x,y; }
    [DllImport("user32")]static extern bool GetCursorPos(out Point p);
    [DllImport("user32")]static extern IntPtr WindowFromPoint(Point p);
    static IntPtr hwnd;
    static Process proc;
    static bool lab,writing;
    static string halted;
    static Thread guard;
    static volatile bool watching;
    static E root;
    static readonly string labPath=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"ControlLab.exe");
    static void Bind(string app){
        Require(app.Length>0,"missing_app");
        var found=new List<Process>();
        foreach(var p in Process.GetProcessesByName(app))
            if(p.MainWindowHandle!=IntPtr.Zero)found.Add(p);
        Require(found.Count==1,found.Count==0?"missing_window":"ambiguous_window");
        proc=found[0];
        hwnd=proc.MainWindowHandle;
        lab=String.Equals(proc.MainModule.FileName,labPath,StringComparison.OrdinalIgnoreCase);
        Require(lab || !writing,"unapproved_app");
        Require(GetAncestor(hwnd,2)==hwnd && hwnd!=IntPtr.Zero,"not_top_level");
        var tops=E.RootElement.FindAll(TreeScope.Children,new PropertyCondition(E.ProcessIdProperty,proc.Id));
        Require(tops.Count==1 && tops[0].Current.NativeWindowHandle==hwnd.ToInt32(),"ambiguous_window");
        root=tops[0];
        if(lab)Require(root.Current.Name=="Desktop Control · 操作テスト","wrong_window");
        Check();
    }
    static void Poll(){
        if(stop.WaitOne(0)||GetAsyncKeyState(27)<0)Interlocked.CompareExchange(ref halted,"stopped",null);
        if(writing && hwnd!=IntPtr.Zero){
            Point pt;IntPtr fg=GetForegroundWindow();
            if(fg==IntPtr.Zero || !GetCursorPos(out pt))Interlocked.CompareExchange(ref halted,"desktop_unknown",null);
            else if(GetAncestor(fg,3)==hwnd || GetAncestor(WindowFromPoint(pt),3)==hwnd)
                Interlocked.CompareExchange(ref halted,"manual_takeover",null);
        }
    }
    static void Watch(){
        watching=true;
        guard=new Thread(delegate(){
            try{
                while(watching){
                    Poll();
                    if(clock.ElapsedMilliseconds>17000)Environment.Exit(4);
                    Thread.Sleep(8);
                }
            }catch{Interlocked.CompareExchange(ref halted,"monitor_failed",null);}
        });
        guard.IsBackground=true;guard.Start();
    }
    static void Check(){
        if(isolatedStop!=null)CheckIsolation();
        Poll();string why=Volatile.Read(ref halted);
        Require(why==null,why);Require(guard.IsAlive,"monitor_failed");
        Require(clock.ElapsedMilliseconds<15000,"deadline");
        int pid;
        Require(!proc.HasExited && GetWindowThreadProcessId(hwnd,out pid)!=0 && pid==proc.Id &&
            IsWindowVisible(hwnd) && !IsIconic(hwnd) && IsWindowEnabled(hwnd),"window_changed");
    }
    static List<E> Nodes(){
        Check();
        var nodes=new List<E>();
        var walker=TreeWalker.ControlViewWalker;
        var q=new Queue<E>();q.Enqueue(root);
        while(q.Count>0){
            var p=q.Dequeue();
            for(var e=walker.GetFirstChild(p);e!=null;e=walker.GetNextSibling(e)){
                Require(nodes.Count<250,"tree_limit");
                if(e.Current.ProcessId!=proc.Id || e.Current.IsPassword)continue;
                nodes.Add(e);q.Enqueue(e);
                Check();
            }
        }
        return nodes;
    }
    static string Role(E e){return e.Current.ControlType.ProgrammaticName.Substring(12);}
    static E Find(Step s,bool optional){
        Check();
        Condition match=new PropertyCondition(s.id!=null?E.AutomationIdProperty:E.NameProperty,s.id??s.name);
        var found=root.FindAll(TreeScope.Descendants,match);
        E result=null;
        foreach(E e in found){
            if(s.role!=null && Role(e)!=s.role)continue;
            Require(e.Current.ProcessId==proc.Id && !e.Current.IsPassword,"protected_target");
            Require(result==null,"ambiguous_target");result=e;
        }
        Require(optional || result!=null,"missing_target");
        return result;
    }
    static string Read(E e){
        object p;
        if(e.TryGetCurrentPattern(TogglePattern.Pattern,out p))
            return ((TogglePattern)p).Current.ToggleState.ToString();
        if(e.TryGetCurrentPattern(SelectionPattern.Pattern,out p)){
            E[] items=((SelectionPattern)p).Current.GetSelection();
            Require(items.Length<=1,"multiple_selection");return items.Length==0?"":items[0].Current.Name;
        }
        if(e.TryGetCurrentPattern(ValuePattern.Pattern,out p))return ((ValuePattern)p).Current.Value;
        return e.Current.Name;
    }
    static object Describe(E e){
        var v=e.Current;
        return new {id=v.AutomationId,role=Role(e),name=lab?v.Name:null,enabled=v.IsEnabled,visible=!v.IsOffscreen,
            state=lab && Role(e)!="Edit"?Read(e):null};
    }
    static Dictionary<string,string> Snapshot(){
        var d=new Dictionary<string,string>();
        foreach(var e in Nodes()){
            string id=e.Current.AutomationId;
            if(id.Length==0 || e.Current.IsOffscreen)continue;
            Require(!d.ContainsKey(id),"duplicate_snapshot_id");
            d.Add(id,Read(e)+"|"+e.Current.IsEnabled);
        }
        return d;
    }
    [StructLayout(LayoutKind.Sequential)]struct Packet{public IntPtr kind;public int size;public IntPtr data;}
    [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW",SetLastError=true)]
    static extern IntPtr Send(IntPtr h,uint msg,IntPtr sender,ref Packet data,uint options,uint ms,out IntPtr result);
    static void Act(Step s,E e){
        string id=e.Current.AutomationId;
        Require(lab && Allowed(s.op,id),"action_not_allowed");
        Require(e.Current.IsEnabled && !e.Current.IsOffscreen,"unavailable");
        if(s.op!="click"){
            string old=Read(e);
            if(old==s.value)return;
            if(s.op=="input")Require(old=="","occupied");
        }
        string payload=s.op+(char)31+id+(char)31+(s.op=="click"?"":s.value);
        var packet=new Packet{kind=new IntPtr(3025),size=payload.Length*2,data=Marshal.StringToHGlobalUni(payload)};
        try{
            IntPtr result;
            Check();pending=true;
            Require(Send(hwnd,0x4a,IntPtr.Zero,ref packet,34,900,out result)!=IntPtr.Zero,"send_unknown");
            if(result.ToInt64()!=1){pending=false;throw new Failure("app_rejected");}
        }finally{Marshal.FreeHGlobal(packet.data);}
    }
    static bool Allowed(string op,string id){
        return (op=="input"&&id=="Name") || (op=="toggle"&&id=="Confirmed") ||
               (op=="select"&&id=="Environment") ||
               (op=="click"&&(id=="Submit"||id=="Left"||id=="Right"||id=="Disabled"));
    }
}
