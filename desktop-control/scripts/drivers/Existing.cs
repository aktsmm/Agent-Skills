// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Automation;
using E=System.Windows.Automation.AutomationElement;

// A single previously identified window. Never enumerate desktop UIA roots.
partial class Existing {
    [DllImport("user32")] static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    [DllImport("user32")] static extern bool PrintWindow(IntPtr h,IntPtr dc,uint flags);
    [DllImport("user32")] static extern bool GetClientRect(IntPtr h,out Rectangle rect);
    [DllImport("user32")] static extern short GetAsyncKeyState(int key);
    [DllImport("user32")] static extern bool SetProcessDPIAware();
    static IntPtr h;
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,System.Text.StringBuilder text,int size);
    static string title;
    static Process app;
    static EventWaitHandle stop;
    static Dictionary<string,object> info=new Dictionary<string,object>();
    static void Check(bool condition,string code){
        if(!condition){info["error"]=code;throw new InvalidOperationException();}
    }
    static void Guard(){
        int pid;
        GetWindowThreadProcessId(h,out pid);
        Check(!stop.WaitOne(0) && GetAsyncKeyState(27)>=0,"stopped");
        Check(!app.HasExited && pid==app.Id && IsWindowVisible(h) && IsWindowEnabled(h) && !IsIconic(h),"window_changed");
        Check(h!=GetAncestor(GetForegroundWindow(),3),"foreground");
        if(title!=null){
            var text=new System.Text.StringBuilder(1024);
            Check(GetWindowText(h,text,1024)>0 && text.ToString()==title,"title_changed");
        }
    }
    static bool discard,savingPixels;
    static void Capture(string path){
        Guard();
        Rectangle r;
        Check(GetClientRect(h,out r) && r.Width>=32 && r.Height>=32 && r.Width<=4096 && r.Height<=4096,"bad_size");
        var before=Privacy(r);
        using(var image=new Bitmap(r.Width,r.Height,PixelFormat.Format24bppRgb)){
            using(var g=Graphics.FromImage(image)){
                var dc=g.GetHdc();
                try{
                    Check(PrintWindow(h,dc,3),"capture_failed");}
                finally{g.ReleaseHdc(dc);}
            }
            Guard();
            Rectangle after;
            Check(GetClientRect(h,out after) && after==r,"resized");
            var colors=new HashSet<int>();
            for(int y=0;y<image.Height && colors.Count<8;y+=3)
                for(int x=0;x<image.Width;x+=3)colors.Add(image.GetPixel(x,y).ToArgb());
            // Sparse native controls can render a few flat colors. Resample
            // at full resolution and require spatial contrast plus UIA content.
            if(colors.Count<8){
                int changes=0;
                for(int y=0;y<image.Height && changes<100;y++){
                    int last=image.GetPixel(0,y).ToArgb();
                    for(int x=1;x<image.Width;x++){
                        int color=image.GetPixel(x,y).ToArgb();
                        if(color!=last)changes++;
                        last=color;
                    }
                }
                Check(changes>=100 && Complete().Count>1,"low_detail");
                info["captureQuality"]="sparse_review_required";
            }
            if(!discard)Filter(image,r,before,path);
            else info["size"]=new int[]{image.Width,image.Height};
            info["saved"]=!discard;
        }
    }
    static List<E> Walk(){
        Guard();
        var root=E.FromHandle(h);
        Check(root.Current.ProcessId==app.Id,"provider_mismatch");
        var list=new List<E>{root};
        var walker=TreeWalker.ControlViewWalker;
        for(int i=0;i<list.Count;i++){
            Guard();
            for(var e=walker.GetFirstChild(list[i]);e!=null;e=walker.GetNextSibling(e)){
                if(list.Count%16==0)Guard();
                if(list.Count>=2048){info["truncated"]=true;return list;}
                if(e.Current.IsPassword){info["protected"]=true;continue;}
                if(e.Current.ProcessId==app.Id)list.Add(e);else info["foreign"]=true;
            }
        }
        return list;
    }
    static void Scan(){
        var routes=new Dictionary<string,int>();
        var counts=new Dictionary<string,int>();
        var nodes=Walk();
        foreach(var e in nodes){
            if(!e.Current.IsEnabled || e.Current.IsOffscreen)continue;
            var method=Strategy(e);
            if(method!=null)routes[method]=routes.ContainsKey(method)?routes[method]+1:1;
            foreach(var p in e.GetSupportedPatterns()){
                string name=p.ProgrammaticName.Split('.')[0].Replace("PatternIdentifiers","");
                counts[name]=counts.ContainsKey(name)?counts[name]+1:1;
            }
        }
        if(info.ContainsKey("foreign"))info["scope"]="own_process_only";
        if(title!=null && !info.ContainsKey("truncated") && (policy.live || !info.ContainsKey("foreign")) &&
           !info.ContainsKey("protected")){
            var ids=new Dictionary<string,int>();
            foreach(var e in nodes){
                string id=e.Current.AutomationId;
                if(String.IsNullOrEmpty(id))continue;
                ids[id]=ids.ContainsKey(id)?ids[id]+1:1;
            }
            var suggestions=new List<object>();
            foreach(var e in nodes){
                if(e.Current.IsOffscreen || !e.Current.IsEnabled)continue;
                string id=e.Current.AutomationId;
                if(String.IsNullOrEmpty(id) || ids[id]!=1 || Sensitive.IsMatch(id) ||
                   !System.Text.RegularExpressions.Regex.IsMatch(id,@"^[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,63}$"))continue;
                string route=Strategy(e);
                var role=e.Current.ControlType;
                if(route==null && role==ControlType.Text)route="text";
                if(route==null && !info.ContainsKey("foreign") && (role==ControlType.Pane || role==ControlType.Custom) &&
                   e.Current.NativeWindowHandle!=0 && GetAncestor(new IntPtr(e.Current.NativeWindowHandle),1)==h)
                    route="visual_candidate_requires_reference";
                if(route!=null)suggestions.Add(new{id,route});
            }
            info[policy.live?"controls":"test_controls"]=suggestions;
        }
        info["methods"]=routes;
        info["elements"]=nodes.Count;info["patterns"]=counts;
    }
    [DllImport("user32")] static extern IntPtr GetAncestor(IntPtr h,int flag);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,System.Text.StringBuilder name,int size);
    [DllImport("user32",EntryPoint="PostMessageW")] static extern bool PostMessage(IntPtr h,uint msg,IntPtr wp,IntPtr lp);
    static void Change(E box,TogglePattern toggle){
        var button=new IntPtr(box.Current.NativeWindowHandle);
        var cls=new System.Text.StringBuilder(256);
        if(button!=IntPtr.Zero)GetClassName(button,cls,256);
        if(cls.ToString().StartsWith("WindowsForms10.BUTTON.",StringComparison.OrdinalIgnoreCase)){
            int pid;
            Check(GetWindowThreadProcessId(button,out pid)!=0 && pid==app.Id &&
                  GetAncestor(button,2)==h && IsWindowEnabled(button) && IsWindowVisible(button),"wrong_button");
            info["action_route"]="winforms_button";
            Guard();Check(PostMessage(button,0xf5,IntPtr.Zero,IntPtr.Zero),"rejected");
        }else{
            info["action_route"]="uia_toggle";
            Guard();toggle.Toggle();
        }
        Thread.Sleep(350);Guard();
    }
    static void Test(string id,bool pixels){
        var nodes=Complete();
        var matches=nodes.FindAll(e=>e.Current.AutomationId==id);
        Check(matches.Count==1,"ambiguous_or_missing");
        var box=matches[0];
        Check(box.Current.ControlType==ControlType.CheckBox && box.Current.IsEnabled && !box.Current.IsOffscreen,"not_checkbox");
        var toggle=(TogglePattern)box.GetCurrentPattern(TogglePattern.Pattern);
        Check(toggle.Current.ToggleState==ToggleState.Off,"expected_off");
        if(pixels)Capture("before.png");
        Guard();
        Check(toggle.Current.ToggleState==ToggleState.Off,"state_changed");
        File.WriteAllText("attempt","no retry");
        Guard();Change(box,toggle);
        Check(toggle.Current.ToggleState==ToggleState.On,"on_unverified");
        info["on"]=true;
        if(pixels)Capture("on.png");
        Guard();
        Check(toggle.Current.ToggleState==ToggleState.On,"state_changed");
        Change(box,toggle);
        Check(toggle.Current.ToggleState==ToggleState.Off,"restore_unverified");
        info["restored"]=true;
        if(pixels)Capture("restored.png");
    }
    [MTAThread] static int Main(string[] args){
        SetProcessDPIAware();
        try{
            h=new IntPtr(long.Parse(args[0]));
            app=Process.GetProcessById(int.Parse(args[1]));
            stop=EventWaitHandle.OpenExisting(@"Local\DesktopControl.Skill.Cancel.v1");
            Check(app.StartTime.ToFileTimeUtc()==long.Parse(args[2]) &&
                String.Equals(app.MainModule.FileName,args[3],StringComparison.OrdinalIgnoreCase),"wrong_process");
            Guard();
            policy=new JavaScriptSerializer().Deserialize<Policy>(File.ReadAllText("policy.json"));
            if(File.Exists("expected.txt"))title=File.ReadAllText("expected.txt");
            discard=args[7]=="discard";
            savingPixels=args[6]=="yes";
            switch(args[4]){
                case "inspect":
                    try{Scan();}
                    catch(ElementNotAvailableException){
                        // Rebuild a transient tree once. No retry around any action.
                        Guard();Thread.Sleep(150);Guard();
                        info.Clear();info["reinspected"]=true;Scan();
                    }
                    break;
                case "capture":Capture("window.png");break;
                case "act":Execute(args[6]=="yes");break;
                case "toggle":Test(args[5],args[6]=="yes");break;
                default:Check(false,"unsupported");break;
            }
            Guard();ReadRequested();Guard();info["ok"]=true;
        }catch(Exception e){
            if(!info.ContainsKey("error"))info["error"]=e.GetType().Name;
            info["ok"]=false;
        }
        File.WriteAllText("result.json",new JavaScriptSerializer().Serialize(info));
        return (bool)info["ok"]?0:2;
    }
}
