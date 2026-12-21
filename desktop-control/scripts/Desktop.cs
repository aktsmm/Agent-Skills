// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using E=System.Windows.Automation.AutomationElement;

partial class Desktop {
    const string LockName=@"Local\DesktopControl.Phase2.Lock";
    const string StopName=@"Local\DesktopControl.Phase2.Stop";
    static EventWaitHandle stop;
    static readonly Stopwatch clock=Stopwatch.StartNew();
    static readonly JavaScriptSerializer json=new JavaScriptSerializer{MaxJsonLength=65536,RecursionLimit=10};
    static readonly List<object> log=new List<object>();
    static int index;
    static bool pending;
    static object output;
    static string error;
    class Failure:Exception {public Failure(string s):base(s){}}
    static void Require(bool ok,string s){if(!ok)throw new Failure(s);}
    public class Plan {
        public string app{get;set;}
        public string mode{get;set;}
        public Binding binding{get;set;}
        public bool dry_run{get;set;}
        public Step[] steps{get;set;}
    }
    public class Step {
        public string op{get;set;}
        public string id{get;set;}
        public string name{get;set;}
        public string role{get;set;}
        public string value{get;set;}
        public string expect_id{get;set;}
        public int timeout_ms{get;set;}
        public bool Changes(){return op=="input"||op=="click"||op=="toggle"||op=="select";}
    }
    static void Validate(Plan p){
        Require(p!=null && !String.IsNullOrWhiteSpace(p.app) && p.steps!=null && p.steps.Length>0 && p.steps.Length<=20,"bad_plan");
        foreach(var s in p.steps){
            Require(s!=null && new[]{"input","click","toggle","select","assert","wait_for","find","observe","diff","evidence","capabilities"}.Contains(s.op),"unknown_op");
            if(new[]{"observe","diff","evidence","capabilities"}.Contains(s.op))continue;
            Require((!String.IsNullOrEmpty(s.id))^(!String.IsNullOrEmpty(s.name)),"bad_selector");
            Require(s.timeout_ms>=0 && s.timeout_ms<=5000,"bad_timeout");
            if(s.op!="find")Require(s.value!=null && s.value.Length<=64,"bad_value");
            if(s.op=="click")Require(!String.IsNullOrWhiteSpace(s.expect_id),"missing_postcondition");
            if(s.op=="toggle")Require(s.value=="On"||s.value=="Off","bad_toggle");
            if(p.mode!="isolated" && s.Changes() && s.id!=null)Require(Allowed(s.op,s.id),"action_not_allowed");
        }
    }
    static void Await(Step s,bool once){
        long end=clock.ElapsedMilliseconds+(s.timeout_ms==0?2000:s.timeout_ms);
        do{
            Check();E e=Find(s,true);
            if(e!=null && Read(e)==s.value){Check();return;}
            if(once)throw new Failure("assert_failed");
            Thread.Sleep(45);
        }while(clock.ElapsedMilliseconds<end);
        throw new Failure("timeout");
    }
    static object Run(Plan p){
        Validate(p);
        if(p.mode=="isolated" && p.app!="ControlLab")return NativePlan(p);
        if(p.mode=="isolated"){
            BindIsolation(p);
            lab=true;
            root=E.FromHandle(hwnd);
            Require(root.Current.ProcessId==proc.Id && root.Current.Name=="Desktop Control · 操作テスト","wrong_window");
            foreach(var s in p.steps)if(s.Changes() && s.id!=null)Require(Allowed(s.op,s.id),"action_not_allowed");
        }else{
        Require(p.binding==null,"unexpected_binding");
        writing=p.steps.Any(s=>s.Changes())&&!p.dry_run;
        Require(p.mode==null || p.mode=="background","bad_mode");


        Bind(p.app);
        }
        var baseline=p.steps.Any(s=>s.op=="diff")?Snapshot():null;
        foreach(var s in p.steps){
            index++;Check();
            long t=clock.ElapsedMilliseconds;
            object data=null;
            string outcome="verified";
            if(s.op=="observe")data=Nodes().Where(e=>!e.Current.IsOffscreen).Select(Describe).ToArray();
            else if(s.op=="find")data=Describe(Find(s,false));
            else if(s.op=="capabilities")data=new{read=true,background_input=lab,mode=lab?"lab_adapter":"read_only",actions=lab?new[]{"input","toggle","select","click"}:new string[0],global_input=false};
            else if(s.op=="diff"){
                var now=Snapshot();
                data=baseline.Keys.Union(now.Keys).Where(k=>!now.ContainsKey(k)||!baseline.ContainsKey(k)||now[k]!=baseline[k]).OrderBy(k=>k).ToArray();
                baseline=now;
            }else if(s.op=="evidence")data=new{completed=log.Count,elapsed_ms=clock.ElapsedMilliseconds};
            else if(p.dry_run){
                if(s.Changes()){
                    var target=Find(s,false);
                    Require(lab && Allowed(s.op,target.Current.AutomationId),"action_not_allowed");
                }
                outcome="not_executed";
            }else if(s.Changes()){
                E target=Find(s,false);
                var post=s.op=="click"?new Step{id=s.expect_id,value=s.value,timeout_ms=s.timeout_ms}:s;
                if(s.op=="click")Require(Read(Find(post,false))!=post.value,"already_satisfied");
                Act(s,target);
                Await(post,false);
                if(!pending)outcome="already_satisfied";
                pending=false;
            }else Await(s,s.op=="assert");
            Check();
            log.Add(new{step=index,op=s.op,outcome=outcome,ms=clock.ElapsedMilliseconds-t,data=data});
        }
        return new{dry_run=p.dry_run,steps=log.Count};
    }
    static Plan Parse(string raw){
        var map=json.DeserializeObject(raw) as Dictionary<string,object>;
        Require(map!=null && map.Keys.All(k=>new[]{"app","steps","dry_run","mode","binding"}.Contains(k)) &&
            map.ContainsKey("steps") && map["steps"] is object[] && (!map.ContainsKey("dry_run")||map["dry_run"] is bool),"bad_schema");
        foreach(var x in (object[])map["steps"]){
            var item=x as Dictionary<string,object>;
            Require(item!=null && item.All(k=>k.Key=="timeout_ms"? k.Value is int:
                new[]{"op","id","name","role","value","expect_id"}.Contains(k.Key)&&k.Value is string),"bad_schema");
        }
        return json.ConvertToType<Plan>(map);
    }
    static void Execute(string[] args){
        Require(args.Length>=1,"usage");
        if(args[0]=="status"||args[0]=="stop"){
            EventWaitHandle e;
            bool running=EventWaitHandle.TryOpenExisting(StopName,out e);
            using(e){if(running && args[0]=="stop")e.Set();}
            output=new{running=running,stop_requested=running&&args[0]=="stop"};return;
        }
        if(args[0]=="list_apps"){
            output=Process.GetProcesses().Where(a=>a.MainWindowHandle!=IntPtr.Zero).Select(a=>a.ProcessName).Distinct().OrderBy(x=>x).ToArray();return;
        }
        Require(args.Length==2 && args[0]=="run_plan","usage");
        Plan plan=Parse(args[1]=="-"?Console.In.ReadToEnd():File.ReadAllText(args[1],Encoding.UTF8));
        using(var mutex=new Mutex(false,LockName)){
            Require(mutex.WaitOne(0),"busy");
            try{
                bool created;
                using(stop=new EventWaitHandle(false,EventResetMode.ManualReset,StopName,out created)){
                    Require(created,"stale_stop");
                    Watch();
                    try{output=Run(plan);}
                    finally{watching=false;guard.Join(200);}
                }
            }finally{mutex.ReleaseMutex();}
        }
    }
    [MTAThread]static int Main(string[] args){
        Console.InputEncoding=new UTF8Encoding(false);Console.OutputEncoding=new UTF8Encoding(false);
        try{Execute(args);}
        catch(Failure e){error=e.Message;}
        catch(Exception e){error=e.GetType().Name;}
        string file=null;
        if(args.Length>0 && args[0]=="run_plan"){
            string dir=Path.GetFullPath(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"../results/phase3"));
            Directory.CreateDirectory(dir);
            file=Path.Combine(dir,DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")+"-"+Process.GetCurrentProcess().Id+".json");
        }
        var report=new{ok=error==null,error=error,step=index,unconfirmed=pending,elapsed_ms=clock.ElapsedMilliseconds,output=output,results=log,evidence=file};
        string text=json.Serialize(report);
        if(file!=null)File.WriteAllText(file,text,new UTF8Encoding(false));
        Console.WriteLine(text);return error==null?0:2;
    }
}
