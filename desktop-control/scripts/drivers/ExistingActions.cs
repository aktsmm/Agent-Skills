// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Threading;
using System.Windows.Automation;
using E=System.Windows.Automation.AutomationElement;

partial class Existing {
    public class Step {
        public string op,id,value,check,expect,expected;
    }
    public class Policy {
        public Step[] steps;
        public bool live;
        public string[] readIds;
        public string visualDigest;
        public int[] crop;
        public int[][] masks;
        public string[] hide;
    }
    static Policy policy;
    static List<E> Complete(){
        var nodes=Walk();
        Check(!info.ContainsKey("protected") && !info.ContainsKey("truncated") &&
              (!info.ContainsKey("foreign") || (policy.live && policy.visualDigest==null &&
               !savingPixels)),"unsafe_tree");
        return nodes;
    }
    static E Unique(List<E> nodes,string id,ControlType role=null){
        bool label=id.StartsWith("@",StringComparison.Ordinal);
        var found=nodes.FindAll(n=>(role==null || n.Current.ControlType==role) &&
            (label?n.Current.Name==id.Substring(1):n.Current.AutomationId==id));
        Check(found.Count==1,"ambiguous_or_missing");
        var e=found[0];
        Check(e.Current.ProcessId==app.Id,"provider_mismatch");
        Check(!e.Current.IsOffscreen && e.Current.IsEnabled && !e.Current.IsPassword,"unavailable");
        return e;
    }
    static string ReadStatus(string id){
        E e=Unique(Complete(),id,ControlType.Text);
        return e.Current.Name;
    }
    static void ReadRequested(){
        if(policy.readIds==null || policy.readIds.Length==0)return;
        var values=new Dictionary<string,string>();
        var nodes=Complete();
        foreach(var id in policy.readIds){
            var text=Unique(nodes,id,ControlType.Text).Current.Name;
            Check(!Sensitive.IsMatch(id) && text!=null && text.Length<=256 && !Sensitive.IsMatch(text),"sensitive_or_long");
            values[id]=text;
        }
        Guard();info["readback"]=values;
    }
    static string Strategy(E e){
        object pattern;
        var role=e.Current.ControlType;
        if(role==ControlType.Button){
            var parent=TreeWalker.ControlViewWalker.GetParent(e);
            if(parent==null || parent.Current.ControlType==ControlType.TitleBar ||
               parent.Current.ControlType==ControlType.MenuBar)return null;
        }
        if(role==ControlType.Button){
            var hwnd=new IntPtr(e.Current.NativeWindowHandle);
            var name=new StringBuilder(256);
            if(hwnd!=IntPtr.Zero)GetClassName(hwnd,name,256);
            if(name.ToString().StartsWith("WindowsForms10.BUTTON.",StringComparison.OrdinalIgnoreCase))
                return "winforms_button";
            if(e.TryGetCurrentPattern(InvokePattern.Pattern,out pattern))return "uia_invoke";
        }
        if(role==ControlType.Edit && e.TryGetCurrentPattern(ValuePattern.Pattern,out pattern) &&
           !((ValuePattern)pattern).Current.IsReadOnly)return "uia_value";
        if(role==ControlType.TabItem && e.TryGetCurrentPattern(SelectionItemPattern.Pattern,out pattern))
            return "uia_select";
        return null;
    }
    static void Execute(bool pixels){
        var results=new List<object>();
        info["steps"]=results;
        if(pixels)Capture("before.png");
        foreach(var step in policy.steps){
            Guard();
            var role=step.op=="input"?ControlType.Edit:step.op=="tab"?ControlType.TabItem:ControlType.Button;
            bool visual=step.op=="button" && policy.visualDigest!=null;
            E target=Unique(Complete(),step.id,visual?null:role);
            if(visual){
                role=target.Current.ControlType;
                Check(role==ControlType.Button || role==ControlType.Pane || role==ControlType.Custom,"wrong_visual_role");
            }
            string route=Strategy(target);
            if(visual && route==null){
                Check(role!=ControlType.Button && !step.id.StartsWith("@"),"unsupported_button");
                object invoke;
                Check(!target.TryGetCurrentPattern(InvokePattern.Pattern,out invoke),"invoke_available");
                route="visual_child";
                info["fallback"]="no_button_pattern";
            }
            Check(route!=null,"unsupported_pattern");
            string stateBefore=null;
            Action send;
            Func<bool> verified;
            if(step.op=="input"){
                var value=(ValuePattern)target.GetCurrentPattern(ValuePattern.Pattern);
                // Native rich edit providers can include a final paragraph mark.
                string initial=value.Current.Value;
                if(step.expected!=null){
                    Check(policy.live && initial==step.expected,"expected_value_mismatch");
                    Check(initial!=step.value,"already_satisfied");
                }else Check((initial=="" || initial=="\r") && step.value.Length>0,"unexpected_initial_value");
                stateBefore=initial;
                send=()=>value.SetValue(step.value);
                verified=delegate{
                    var current=((ValuePattern)Unique(Complete(),step.id,role).GetCurrentPattern(ValuePattern.Pattern)).Current.Value;
                    return current==step.value || (initial=="\r" && current==step.value+"\r");
                };
            }else if(step.op=="tab"){
                var tab=(SelectionItemPattern)target.GetCurrentPattern(SelectionItemPattern.Pattern);
                Check(!tab.Current.IsSelected,"already_selected");
                send=()=>tab.Select();
                verified=()=>((SelectionItemPattern)Unique(Complete(),step.id,role).GetCurrentPattern(SelectionItemPattern.Pattern)).Current.IsSelected;
            }else{
                stateBefore=ReadStatus(step.check);
                Check(stateBefore!=step.expect,"already_satisfied");
                if(route=="visual_child"){
                    var initialStatus=ReadStatus(step.check);
                    Check(initialStatus!=step.expect,"already_satisfied");
                    var child=new IntPtr(target.Current.NativeWindowHandle);
                    var pt=VisualPoint(target,child);
                    send=delegate{
                        Check(ReadStatus(step.check)==initialStatus,"status_changed");
                        Check(pt==VisualPoint(target,child),"visual_changed");
                        Check(PostMessage(child,0x201,new IntPtr(1),pt) &&
                              PostMessage(child,0x202,IntPtr.Zero,pt),"dispatch_uncertain");
                    };
                }else if(route=="winforms_button"){
                    var button=new IntPtr(target.Current.NativeWindowHandle);
                    send=delegate{
                        int pid;
                        Check(GetWindowThreadProcessId(button,out pid)!=0 && pid==app.Id &&
                              GetAncestor(button,2)==h && IsWindowEnabled(button) && IsWindowVisible(button),
                              "wrong_button");
                        Guard();
                        Check(PostMessage(button,0xf5,IntPtr.Zero,IntPtr.Zero),"rejected");
                    };
                }else{
                    var invoke=(InvokePattern)target.GetCurrentPattern(InvokePattern.Pattern);
                    send=()=>invoke.Invoke();
                }
                verified=()=>ReadStatus(step.check)==step.expect;
            }
            Guard();
            Check(Automation.Compare(target,Unique(Complete(),step.id,role)),"element_changed");
            if(step.op=="input")
                Check(((ValuePattern)target.GetCurrentPattern(ValuePattern.Pattern)).Current.Value==stateBefore,"input_changed");
            if(route=="visual_child")Check(Automation.Compare(target,Unique(Complete(),step.id)),"changed_visual");
            info["pending"]=route;
            File.WriteAllText("attempt","no retry");
            if(step.op=="button")Check(ReadStatus(step.check)==stateBefore,"status_changed");
            Guard();send();
            bool ok=false;
            for(int i=0;i<20;i++){
                Thread.Sleep(100);Guard();
                if(verified()){ok=true;break;}
            }
            Check(ok,"postcondition_failed");
            Guard();
            results.Add(new{op=step.op,route=route,verified=true});
            info.Remove("pending");
        }
        if(pixels){Thread.Sleep(300);Capture("after.png");}
    }
}
