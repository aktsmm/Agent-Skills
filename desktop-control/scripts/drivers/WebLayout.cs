// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.IO;
using System.Drawing;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

class WebLayout {
    public class Job { public string title; public int width,height; }
    public class Result { public bool ok; public string error; public object nodes; }
    static JavaScriptSerializer json=new JavaScriptSerializer();
    static string Read(string name){return File.ReadAllText(name,Encoding.UTF8);}
    [STAThread] static void Main(){
        Application.EnableVisualStyles();
        var job=json.Deserialize<Job>(Read("job.json"));
        var form=new Form{Text=job.title,StartPosition=FormStartPosition.Manual,
            Location=Point.Empty,FormBorderStyle=FormBorderStyle.None,
            ClientSize=new Size(job.width,job.height)};
        var view=new WebView2{Dock=DockStyle.Fill};
        form.Controls.Add(view);
        form.Shown+=async (sender,args)=>{
            try{
                while(!File.Exists("start"))await Task.Delay(40);
                var options=new CoreWebView2EnvironmentOptions("--disable-gpu --disable-background-networking");
                var env=await CoreWebView2Environment.CreateAsync(null,Path.GetFullPath("profile"),options);
                await view.EnsureCoreWebView2Async(env);
                var core=view.CoreWebView2;
                core.Settings.AreDevToolsEnabled=false;
                core.Settings.AreDefaultScriptDialogsEnabled=false;
                core.Settings.IsWebMessageEnabled=false;
                core.Settings.AreHostObjectsAllowed=false;
                core.Settings.AreDefaultContextMenusEnabled=false;
                core.NewWindowRequested+=(s,e)=>e.Handled=true;
                core.PermissionRequested+=(s,e)=>e.State=CoreWebView2PermissionState.Deny;
                core.AddWebResourceRequestedFilter("*",CoreWebView2WebResourceContext.All);
                core.WebResourceRequested+=(s,e)=>{
                    if(!e.Request.Uri.StartsWith("data:") && e.Request.Uri!="about:blank")
                        e.Response=env.CreateWebResourceResponse(null,403,"Blocked","");
                };
                bool started=false;
                core.NavigationStarting+=(s,e)=>{if(started)e.Cancel=true;started=true;};
                var loaded=new TaskCompletionSource<bool>();
                core.NavigationCompleted+=(s,e)=>loaded.TrySetResult(e.IsSuccess);
                core.NavigateToString(Read("ui.html"));
                if(!await loaded.Task)throw new Exception("navigation_failed");
                await Task.Delay(180);
                string raw=await core.ExecuteScriptAsync(Read("inspect.js"));
                var result=json.Deserialize<Result>(raw);
                if(!result.ok)throw new Exception(result.error);
                await Task.Delay(220);
                using(var stream=File.Create("image.png"))
                    await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);
                using(var image=new Bitmap("image.png")){
                    var colors=new System.Collections.Generic.HashSet<int>();
                    for(int y=0;y<image.Height && colors.Count<5;y++)
                        for(int x=0;x<image.Width && colors.Count<5;x++)
                            colors.Add(image.GetPixel(x,y).ToArgb());
                    if(colors.Count<5)throw new Exception("blank_or_low_detail");
                }
                var final=json.Deserialize<Result>(await core.ExecuteScriptAsync(Read("verify.js")));
                if(!final.ok || json.Serialize(result.nodes)!=json.Serialize(final.nodes))
                    throw new Exception("unstable");
                File.WriteAllText("version",env.BrowserVersionString);
                File.WriteAllText("result.json",raw);
                File.WriteAllText("done","");
            }catch(Exception ex){File.WriteAllText("failed",ex.GetType().Name+" "+ex.Message);}
        };
        Application.Run(form);
    }
}
