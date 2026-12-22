// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Automation;
using E=System.Windows.Automation.AutomationElement;

// Runs on the target desktop, in a separate process with a bounded lifetime.
partial class Inspect {
    public class Step {
        public string op,id,value,window;
    }
    public class Request {
        public int pid;
        public long main,started;
        public string desktop,exe,title;
        public string[] allow;
        public Step[] steps;
        public bool capture,wpf,inventory;
        public string size;
    }
    [DllImport("user32")] static extern IntPtr GetThreadDesktop(uint thread);
    [DllImport("kernel32")] static extern uint GetCurrentThreadId();
    [DllImport("user32")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    [DllImport("user32")] static extern IntPtr GetWindow(IntPtr h,int cmd);
    [DllImport("user32")] static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32")] static extern IntPtr GetAncestor(IntPtr h,int flag);
    [DllImport("user32",EntryPoint="PostMessageW")] static extern bool PostMessage(IntPtr h,uint msg,IntPtr w,IntPtr l);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,StringBuilder name,int size);
    [DllImport("user32")] static extern IntPtr OpenInputDesktop(int flags,bool inherit,int access);
    [DllImport("user32")] static extern bool CloseDesktop(IntPtr h);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern bool GetUserObjectInformation(IntPtr h,int field,StringBuilder value,int size,out int need);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder text,int size);
    delegate bool Visitor(IntPtr h,IntPtr param);
    [DllImport("user32")] static extern bool EnumWindows(Visitor f,IntPtr p);
    static Request r;
    static Process app;
    static EventWaitHandle stop;
    static IntPtr main;
    static E primary;
    static E Root(IntPtr h){
        if(h!=main)return E.FromHandle(h);
        return primary??(primary=E.FromHandle(h));
    }
    static JavaScriptSerializer json=new JavaScriptSerializer{MaxJsonLength=524288};
    static List<object> results=new List<object>();
    static Dictionary<string,string> seen=new Dictionary<string,string>();
    static int index;
    static bool pending;
    static string error;
    class Failure:Exception{public Failure(string msg):base(msg){}}
    static void Need(bool ok,string msg){if(!ok)throw new Failure(msg);}
    static string Desk(IntPtr h){
        int n;var b=new StringBuilder(256);
        Need(h!=IntPtr.Zero && GetUserObjectInformation(h,2,b,512,out n),"desktop_unknown");
        return b.ToString();
    }
    static string Title(IntPtr h){
        var b=new StringBuilder(256);GetWindowText(h,b,256);return b.ToString();
    }
    static void Guard(){
        Need(!stop.WaitOne(0) && !app.HasExited,"stopped_or_exited");
        IntPtr d=OpenInputDesktop(0,false,1);
        try{Need(Desk(d)!=r.desktop,"desktop_active");}
        finally{if(d!=IntPtr.Zero)CloseDesktop(d);}
        int pid;
        Need(Desk(GetThreadDesktop(GetWindowThreadProcessId(main,out pid)))==r.desktop &&
            pid==r.pid && IsWindowVisible(main) && Title(main)==r.title,"main_changed");
    }
    static IntPtr Window(string title){
        Guard();
        var all=new List<IntPtr>();
        Need(EnumWindows(delegate(IntPtr h,IntPtr p){
            int pid;GetWindowThreadProcessId(h,out pid);
            if(pid==r.pid && IsWindowVisible(h)){
                var name=new StringBuilder(256);GetClassName(h,name,256);
                if(name.ToString()!="UAC_InputIndicatorOverlayWnd" && name.ToString()!="UAC Input Indicator")all.Add(h);
            }
            return true;
        },IntPtr.Zero),"enumeration_failed");
        Need(all.Contains(main),"wrong_desktop");
        all.Remove(main);
        if(all.Count==0)return title=="main" && IsWindowEnabled(main)?main:IntPtr.Zero;
        if(index>=2 && pending && r.steps[index-1].op=="window" && r.steps[index-2].op=="click"){
            string prior=r.steps[index-2].window;
            if(prior!=title && prior!="main" && all.Count<=3){
                IntPtr owner=main;
                var names=new List<string>();
                while(names.Count<all.Count){
                    var owned=all.Where(h=>GetWindow(h,4)==owner).ToArray();
                    if(owned.Length!=1)break;
                    owner=owned[0];names.Add(Title(owner));
                }
                if(names.Count==all.Count && prior.Split('>').SequenceEqual(names))return IntPtr.Zero;
            }
        }
        if(all.Count>1){
            var chain=title.Split('>');
            Need(all.Count<=3 && chain.Length==all.Count,"unexpected_window");
            IntPtr parent=main;
            foreach(string expected in chain){
                var next=all.Where(h=>GetWindow(h,4)==parent).ToArray();
                Need(next.Length==1 && !IsWindowEnabled(parent),"unexpected_window");
                parent=next[0];
                Need(expected.Length>0 && Title(parent)==expected,"unexpected_dialog");
            }
            return IsWindowEnabled(parent)?parent:IntPtr.Zero;
        }
        Need(GetWindow(all[0],4)==main,"unexpected_window");
        if(title=="main")return IntPtr.Zero;
        Need(Title(all[0])==title,"unexpected_dialog");
        return IsWindowEnabled(all[0])?all[0]:IntPtr.Zero;
    }
    static string Role(E e){return e.Current.ControlType.ProgrammaticName.Substring(12);}
    static IEnumerable<E> Elements(IntPtr h){
        var q=new Queue<E>();var walker=TreeWalker.ControlViewWalker;
        var root=Root(h);
        Need(root.Current.ProcessId==r.pid,"wrong_pid");
        q.Enqueue(root);
        int count=0;
        while(q.Count>0){
            Guard();
            E parent=q.Dequeue();
            for(E e=walker.GetFirstChild(parent);e!=null;e=walker.GetNextSibling(e)){
                Need(++count<=(r.inventory?1200:250),"tree_limit");
                if(e.Current.ProcessId!=r.pid || e.Current.IsPassword){
                    Need(!r.capture,"protected_widget");
                    continue;
                }
                if(Role(e)=="TitleBar")continue;
                q.Enqueue(e);
                yield return e;
            }
        }
    }
    static string Read(E e,string expected=null){
        object p;
        if(expected=="Expanded" || expected=="Collapsed")
            return ((ExpandCollapsePattern)e.GetCurrentPattern(ExpandCollapsePattern.Pattern)).Current.ExpandCollapseState.ToString();
        if(e.TryGetCurrentPattern(TogglePattern.Pattern,out p))return ((TogglePattern)p).Current.ToggleState.ToString();
        if(e.TryGetCurrentPattern(SelectionItemPattern.Pattern,out p))return ((SelectionItemPattern)p).Current.IsSelected?"selected":"unselected";
        if(e.TryGetCurrentPattern(ExpandCollapsePattern.Pattern,out p))return ((ExpandCollapsePattern)p).Current.ExpandCollapseState.ToString();
        if(e.TryGetCurrentPattern(ValuePattern.Pattern,out p))return ((ValuePattern)p).Current.Value;
        return e.Current.Name;
    }
    static string Short(string s){return s==null?null:s.Substring(0,Math.Min(96,s.Length));}
    static object Describe(E e){
        return new{id=e.Current.AutomationId,role=Role(e),name=Role(e)=="Edit"?null:Short(e.Current.Name),
            enabled=e.Current.IsEnabled,visible=!e.Current.IsOffscreen,
            patterns=e.GetSupportedPatterns().Select(p=>p.ProgrammaticName.Split('.')[0]).ToArray()};
    }
    static E Find(IntPtr h,string id){
        bool byName=id.StartsWith("@");
        string key=byName?id.Substring(1):id,role=null;
        if(byName && key.IndexOf('=')>0){
            role=key.Substring(0,key.IndexOf('='));
            key=key.Substring(role.Length+1);
        }
        var root=Root(h);
        Need(root.Current.ProcessId==r.pid,"wrong_pid");
        var match=new PropertyCondition(byName?E.NameProperty:E.AutomationIdProperty,key);
        var hits=root.FindAll(TreeScope.Descendants,match).Cast<E>()
            .Where(e=>role==null || Role(e)==role).Take(2).ToArray();
        Need(hits.Length<2,"ambiguous_target");
        if(hits.Length==1)Need(hits[0].Current.ProcessId==r.pid && !hits[0].Current.IsPassword,"protected");
        return hits.FirstOrDefault();
    }
    static void Act(Step s,E e,IntPtr h){
        Need(r.allow.Contains(s.window+":"+s.op+":"+s.id),"not_allowed");
        Need(e.Current.IsEnabled && !e.Current.IsOffscreen && e.Current.ProcessId==r.pid && !e.Current.IsPassword,"unavailable");
        Action send;
        double before=-1;
        var handle=new IntPtr(e.Current.NativeWindowHandle);
        var cls=new StringBuilder(256);
        if(handle!=IntPtr.Zero)GetClassName(handle,cls,256);
        if((s.op=="click" && Role(e)=="Button" || s.op=="toggle" && Role(e)=="CheckBox")
            && (cls.ToString().StartsWith("WindowsForms10.BUTTON.",StringComparison.OrdinalIgnoreCase)
                || (h!=main && cls.ToString()=="Button" && s.op=="click"))){
            if(s.op=="toggle" && Read(e)==s.value)return;
            send=delegate{
                int pid;
                Need(GetWindowThreadProcessId(handle,out pid)!=0 && pid==r.pid && GetAncestor(handle,2)==h &&
                     IsWindowEnabled(handle) && IsWindowVisible(handle),"wrong_button");
                Need(PostMessage(handle,0xf5,IntPtr.Zero,IntPtr.Zero),"button_rejected");
            };
        }else switch(s.op){
        case "input":
            Need(Role(e)=="Edit","not_edit");
            var input=(ValuePattern)e.GetCurrentPattern(ValuePattern.Pattern);
            Need(!input.Current.IsReadOnly,"read_only");
            send=()=>input.SetValue(s.value);break;
        case "click":
            Need(Role(e)=="Button","not_button");
            var b=(InvokePattern)e.GetCurrentPattern(InvokePattern.Pattern);
            send=()=>b.Invoke();break;
        case "toggle":
            var t=(TogglePattern)e.GetCurrentPattern(TogglePattern.Pattern);
            if(Read(e)==s.value)return;
            send=()=>t.Toggle();break;
        case "select":
            var item=(SelectionItemPattern)e.GetCurrentPattern(SelectionItemPattern.Pattern);
            send=()=>item.Select();break;
        case "expand":
            var exp=(ExpandCollapsePattern)e.GetCurrentPattern(ExpandCollapsePattern.Pattern);
            send=()=>exp.Expand();break;
        case "scroll":
            var scroll=(ScrollPattern)e.GetCurrentPattern(ScrollPattern.Pattern);
            before=scroll.Current.VerticalScrollPercent;
            Need(before>=0,"not_scrollable");
            send=()=>scroll.Scroll(ScrollAmount.NoAmount,s.value=="down"?ScrollAmount.SmallIncrement:ScrollAmount.SmallDecrement);break;
        default:throw new Failure("bad_action");
        }
        Need(Window(s.window)==h,"window_changed");
        Guard();pending=true;send();
        if(s.op=="scroll"){
            var scroll=(ScrollPattern)e.GetCurrentPattern(ScrollPattern.Pattern);
            for(int i=0;i<20;i++){
                Guard();
                double now=scroll.Current.VerticalScrollPercent;
                if(now>=0 && (s.value=="down"?now>before:now<before)){pending=false;return;}
                Thread.Sleep(50);
            }
            throw new Failure("scroll_unverified");
        }
    }
    static object Run(Step s){
        var timer=Stopwatch.StartNew();
        do{
            IntPtr h=Window(s.window);
            if(h!=IntPtr.Zero){
                if(s.op=="observe"||s.op=="capabilities")return Elements(h).Select(Describe).ToArray();
                if(s.op=="window")return s.window;
                E e=Find(h,s.id);
                if(e!=null){
                    if(s.op=="read" || s.op=="diff"){
                        string key=s.window+":"+s.id,old;
                        string value=Read(e);
                        bool known=seen.TryGetValue(key,out old);
                        seen[key]=value;
                        if(s.op=="read")return Short(value);
                        Need(known,"missing_baseline");
                        return new{changed=old!=value};
                    }
                    if(s.op=="assert"||s.op=="wait_for"){
                        if(Read(e,s.value)==s.value)return true;
                        Need(s.op!="assert","assert_failed");
                    }else{
                        Act(s,e,h);
                        if(s.op!="click" && s.op!="scroll"){
                            string expected=s.op=="select"?"selected":s.op=="expand"?"Expanded":s.value;
                            Need((bool)Run(new Step{op="wait_for",window=s.window,id=s.id,value=expected}),"unverified");
                            pending=false;
                        }
                        return null;
                    }
                }else Need(s.op=="wait_for","missing_target");
            }
            Thread.Sleep(60);
        }while(timer.ElapsedMilliseconds<3000);
        throw new Failure("window_or_value_timeout");
    }
    [MTAThread] static int Main(string[] args){
        try{
            r=json.Deserialize<Request>(File.ReadAllText(args[0]));
            main=new IntPtr(r.main);
            Need(Desk(GetThreadDesktop(GetCurrentThreadId()))==r.desktop,"wrong_desktop");
            stop=EventWaitHandle.OpenExisting(@"Local\"+r.desktop+"_stop");
            app=Process.GetProcessById(r.pid);
            Need(app.StartTime.ToFileTimeUtc()==r.started && String.Equals(app.MainModule.FileName,r.exe,StringComparison.OrdinalIgnoreCase),"wrong_app");
            foreach(var s in r.steps){
                index++;
                var timer=Stopwatch.StartNew();
                var data=r.capture?Capture(args[1]):Run(s);
                Guard();
                if(s.op=="wait_for"||s.op=="assert"||s.op=="window")pending=false;
                results.Add(new{step=index,op=s.op,data=data,ms=timer.ElapsedMilliseconds});
            }
            Need(!pending,"missing_postcondition");
        }catch(Failure ex){error=ex.Message;}
        catch(Exception ex){error=ex.GetType().Name;}
        File.WriteAllText(args[1],json.Serialize(new{ok=error==null,error=error,step=index,unconfirmed=pending,results=results}));
        return error==null?0:2;
    }
}
