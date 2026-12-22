// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using E=System.Windows.Automation.AutomationElement;

partial class Inspect {
    [StructLayout(LayoutKind.Sequential)] struct Box { public int x,y,right,bottom; }
    [DllImport("user32")] static extern bool GetClientRect(IntPtr h,out Box b);
    [DllImport("user32")] static extern bool GetWindowRect(IntPtr h,out Box b);
    [DllImport("user32")] static extern bool ClientToScreen(IntPtr h,ref Point origin);
    [DllImport("user32")] static extern bool SetWindowPos(IntPtr h,IntPtr z,int x,int y,int w,int height,uint flags);
    [DllImport("user32")] static extern bool PrintWindow(IntPtr h,IntPtr dc,uint flags);
    [DllImport("user32")] static extern int GetSystemMetrics(int index);
    [DllImport("user32")] static extern bool IsIconic(IntPtr h);
    static object Capture(string dest){
        Need(r.steps.Length==1 && r.steps[0].op=="observe" && r.steps[0].window=="main"
             && r.desktop.StartsWith("DesktopControl_") && Window("main")==main && !IsIconic(main),"invalid_capture");
        Box b,outer;
        Need(GetClientRect(main,out b),"no_client");
        Need(GetWindowRect(main,out outer),"no_window");
        int width=b.right,height=b.bottom;
        if(r.size!=null){
            var parts=r.size.Split('x');
            width=int.Parse(parts[0]);height=int.Parse(parts[1]);
            Need(width>=100 && height>=100 && width<=4096 && height<=4096,"bad_size");
            Need(SetWindowPos(main,IntPtr.Zero,0,0,outer.right-outer.x+width-b.right,
                              outer.bottom-outer.y+height-b.bottom,0x14),"resize_failed");
            Thread.Sleep(450);
        }
        Point origin=new Point();
        Need(GetClientRect(main,out b) && b.right==width && b.bottom==height &&
             ClientToScreen(main,ref origin),"unexpected_size");
        Need(width>0 && height>0 && width<=4096 && height<=4096 && origin.X>=0 && origin.Y>=0 &&
             origin.X+width<=GetSystemMetrics(0) && origin.Y+height<=GetSystemMetrics(1),"client_offscreen");
        var nodes=new List<object>();
        var ids=new HashSet<string>();
        var elements=Elements(main).ToList();
        var duplicates=new HashSet<string>(elements.GroupBy(e=>e.Current.AutomationId).Where(g=>g.Count()>1).Select(g=>g.Key));
        foreach(E e in elements){
            var info=e.Current;
            string id=info.AutomationId,role=Role(e);
            if(string.IsNullOrEmpty(id) || !new[]{"Button","CheckBox","RadioButton","Edit","List",
                "Text","ComboBox","TabItem","Tree","Hyperlink"}.Contains(role))continue;
            if(r.inventory && duplicates.Contains(id))continue;
            Need(ids.Add(id),"ambiguous_id");
            var rect=info.BoundingRectangle;
            bool present=!rect.IsEmpty && rect.Width>0 && rect.Height>0;
            int x=present?(int)Math.Round(rect.X)-origin.X:0,y=present?(int)Math.Round(rect.Y)-origin.Y:0;
            int w=present?(int)Math.Round(rect.Width):0,h=present?(int)Math.Round(rect.Height):0;
            nodes.Add(new{id=id,role=role,name=role=="Edit"?"":info.Name,visible=present && !info.IsOffscreen,
                          xy=new[]{x,y},size=new[]{w,h},requested=new[]{1,1},parent=".",actions=new[]{"inspect"}});
        }
        Need(nodes.Count>0 && Window("main")==main,"no_controls_or_dialog");
        byte[] bytes;
        using(var bitmap=new Bitmap(width,height,PixelFormat.Format24bppRgb)){
            if(r.wpf){
                string request=Path.Combine(Path.GetDirectoryName(dest),"render.request");
                string response=request+".png";
                File.WriteAllText(request,"");
                for(int i=0;i<100 && !File.Exists(response);i++){Guard();Thread.Sleep(40);}
                Need(File.Exists(response),"render_timeout");
                using(var image=Image.FromFile(response))
                using(var graphics=Graphics.FromImage(bitmap)){
                    Need(image.Width==width && image.Height==height,"render_size");
                    graphics.DrawImageUnscaled(image,0,0);
                }
                File.Delete(response);
            }else using(var graphics=Graphics.FromImage(bitmap)){
                IntPtr dc=graphics.GetHdc();
                try{Need(PrintWindow(main,dc,3),"print_failed");}
                finally{graphics.ReleaseHdc(dc);}
            }
            var colors=new HashSet<int>();
            for(int y=0;y<height && colors.Count<5;y++)
                for(int x=0;x<width && colors.Count<5;x++)colors.Add(bitmap.GetPixel(x,y).ToArgb());
            Need(colors.Count>=5,"blank_or_low_detail");
            using(var stream=new MemoryStream()){
                bitmap.Save(stream,ImageFormat.Png);
                bytes=stream.ToArray();
            }
        }
        Point end=new Point();
        Need(Window("main")==main && GetClientRect(main,out b) && b.right==width && b.bottom==height &&
             ClientToScreen(main,ref end) && end==origin,"window_changed");
        string hash;
        using(var sha=SHA256.Create())hash=BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
        File.WriteAllBytes(Path.ChangeExtension(dest,".png"),bytes);
        return new{size=new[]{width,height},sha256=hash,nodes=nodes};
    }
}
