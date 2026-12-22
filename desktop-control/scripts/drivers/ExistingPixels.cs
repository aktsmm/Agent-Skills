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
}
