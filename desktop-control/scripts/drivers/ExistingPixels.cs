// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Windows.Automation;
using E=System.Windows.Automation.AutomationElement;

partial class Existing {
    [DllImport("user32")] static extern bool ClientToScreen(IntPtr h,ref Point point);
    static Rectangle Area(int[] a,Rectangle client){
        Check(a.Length==4 && a[0]>=0 && a[1]>=0 && a[2]>0 && a[3]>0 &&
              a[0]<=client.Width-a[2] && a[1]<=client.Height-a[3],"outside_client");
        return new Rectangle(a[0],a[1],a[2],a[3]);
    }
    static readonly Regex Sensitive=new Regex(
        @"@|(?:\d[ ()+.\-]*){7}|password|secret|access.token|api.key|bearer\s|パスワード|住所|電話|氏名|メール",
        RegexOptions.IgnoreCase|RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(100));
    static List<Rectangle> Privacy(Rectangle client){
        var masks=new List<Rectangle>();
        if(discard)return masks;
        if(policy.crop!=null)Area(policy.crop,client);
        foreach(var a in policy.masks)masks.Add(Area(a,client));
        var nodes=Complete();
        var hide=new HashSet<E>();
        foreach(var id in policy.hide)hide.Add(Unique(nodes,id));
        Point origin=new Point();
        Check(ClientToScreen(h,ref origin),"no_origin");
        foreach(var e in nodes){
            if(e.Current.IsOffscreen && e.Current.BoundingRectangle.IsEmpty)continue;
            var role=e.Current.ControlType;
            if(!hide.Contains(e) && role!=ControlType.Edit && role!=ControlType.Document &&
                (e==nodes[0] || !Sensitive.IsMatch(e.Current.Name??"")))continue;
            var rect=e.Current.BoundingRectangle;
            Check(!rect.IsEmpty && rect.Width>0 && rect.Height>0,"missing_bounds");
            var area=Rectangle.FromLTRB((int)Math.Floor(rect.Left)-origin.X-4,
                (int)Math.Floor(rect.Top)-origin.Y-4,(int)Math.Ceiling(rect.Right)-origin.X+4,
                (int)Math.Ceiling(rect.Bottom)-origin.Y+4);
            area.Intersect(client);
            if(e.Current.IsOffscreen && !hide.Contains(e) && area.IsEmpty)continue;
            Check(area.Width>0 && area.Height>0,"unmapped_sensitive_control");
            masks.Add(area);
        }
        return masks;
    }
    static void Filter(Bitmap image,Rectangle client,List<Rectangle> before,string path){
        var after=Privacy(client);
        Check(before.Count==after.Count,"mask_changed");
        for(int i=0;i<before.Count;i++)Check(before[i]==after[i],"layout_changed");
        using(var g=Graphics.FromImage(image)){
            foreach(var r in before)g.FillRectangle(Brushes.Black,r);
        }
        var area=policy.crop==null?client:Area(policy.crop,client);
        using(var clean=image.Clone(area,PixelFormat.Format24bppRgb)){
            Guard();
            clean.Save(path,ImageFormat.Png);
            info["size"]=new int[]{clean.Width,clean.Height};
            info["mask_count"]=before.Count;
            info["cropped"]=policy.crop!=null;
        }
    }
    [DllImport("user32")] static extern IntPtr GetThreadDesktop(uint id);
    [DllImport("user32")] static extern IntPtr OpenInputDesktop(uint flags,bool inherit,uint access);
    [DllImport("user32")] static extern bool CloseDesktop(IntPtr desktop);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern bool GetUserObjectInformation(
        IntPtr handle,int index,System.Text.StringBuilder data,int bytes,out int size);
    [DllImport("user32")] static extern bool ScreenToClient(IntPtr window,ref Point point);
    [DllImport("user32")] static extern IntPtr ChildWindowFromPointEx(IntPtr window,Point pt,uint flags);
    static string DesktopName(IntPtr desktop){
        var text=new System.Text.StringBuilder(256);int size;
        Check(desktop!=IntPtr.Zero && GetUserObjectInformation(desktop,2,text,512,out size),"desktop_unknown");
        return text.ToString();
    }
    // Only a verified direct child of the bound window can receive messages.
    static IntPtr VisualPoint(E control,IntPtr child){
        Guard();
        int pid;
        var thread=GetWindowThreadProcessId(child,out pid);
        Check(child!=IntPtr.Zero && thread!=0 && pid==app.Id && GetAncestor(child,1)==h &&
              IsWindowEnabled(child) && IsWindowVisible(child) && control.Current.NativeWindowHandle==child.ToInt64(),"wrong_child");
        var desk=DesktopName(GetThreadDesktop(thread));
        var input=OpenInputDesktop(0,false,1);
        try{
            Check(policy.live || Regex.IsMatch(desk,@"^DesktopControl_[a-fA-F0-9]{32}$") &&
                  !String.Equals(desk,DesktopName(input),StringComparison.OrdinalIgnoreCase),"isolation_required");
        }finally{if(input!=IntPtr.Zero)CloseDesktop(input);}
        Rectangle r,outer;
        Check(GetClientRect(child,out r) && r.Width>=16 && r.Height>=16 &&
              r.Width<=512 && r.Height<=256,"visual_size");
        Point origin=new Point();
        Check(ClientToScreen(child,ref origin) && ScreenToClient(h,ref origin),"bad_origin");
        Point center=new Point(r.Width/2,r.Height/2);
        Check(GetClientRect(h,out outer) && outer.Contains(new Rectangle(origin,r.Size)) &&
              ChildWindowFromPointEx(h,new Point(origin.X+center.X,origin.Y+center.Y),1)==child &&
              ChildWindowFromPointEx(child,center,1)==child,"obscured");
        // Client RGB bytes in row-major order, prefixed with little-endian width and height.
        using(var b=new Bitmap(r.Width,r.Height)){
            using(var g=Graphics.FromImage(b)){
                var dc=g.GetHdc();
                try{Check(PrintWindow(child,dc,3),"visual_unavailable");}
                finally{g.ReleaseHdc(dc);}
            }
            byte[] bytes=new byte[8+r.Width*r.Height*3];
            BitConverter.GetBytes(r.Width).CopyTo(bytes,0);BitConverter.GetBytes(r.Height).CopyTo(bytes,4);
            int n=8;bool detail=false;var first=b.GetPixel(0,0);
            for(int y=0;y<r.Height;y++)for(int x=0;x<r.Width;x++){
                var c=b.GetPixel(x,y);
                if(c!=first)detail=true;
                bytes[n++]=c.R;bytes[n++]=c.G;bytes[n++]=c.B;
            }
            using(var sha=System.Security.Cryptography.SHA256.Create()){
                string actual=BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
                Check(detail && actual==policy.visualDigest,"visual_mismatch");
            }
        }
        Guard();
        return new IntPtr((center.Y<<16)|center.X);
    }
}
