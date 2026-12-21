// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
// Compile ONLY into a trusted WPF test build. Never ship with the application.
using System;
using System.IO;
using System.Text;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

internal static class DesktopQaRender {
    [DllImport("user32")] static extern IntPtr GetThreadDesktop(uint id);
    [DllImport("kernel32")] static extern uint GetCurrentThreadId();
    [DllImport("user32")] static extern IntPtr OpenInputDesktop(int flags,bool inherit,int access);
    [DllImport("user32")] static extern bool CloseDesktop(IntPtr desktop);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern bool GetUserObjectInformation(
        IntPtr handle,int index,StringBuilder text,int size,out int needed);
    static string Name(IntPtr handle){
        int n;
        var b=new StringBuilder(256);
        if(handle==IntPtr.Zero || !GetUserObjectInformation(handle,2,b,512,out n))throw new InvalidOperationException();
        return b.ToString();
    }
    static bool Sensitive(DependencyObject item){
        if(item is PasswordBox)return true;
        for(int i=0;i<VisualTreeHelper.GetChildrenCount(item);i++)
            if(Sensitive(VisualTreeHelper.GetChild(item,i)))return true;
        return false;
    }
    public static void Attach(Window window){
        var args=Environment.GetCommandLineArgs();
        if(args.Length!=3 || args[1]!="--desktop-qa")return;
        string request=Path.Combine(args[2],"render.request");
        var timer=new DispatcherTimer(DispatcherPriority.Background);
        timer.Interval=TimeSpan.FromMilliseconds(50);
        window.Closed+=(s,e)=>timer.Stop();
        timer.Tick+=(s,e)=>{
            if(!File.Exists(request))return;
            File.Delete(request);
            string desktop=Name(GetThreadDesktop(GetCurrentThreadId()));
            IntPtr active=OpenInputDesktop(0,false,1);
            try{
                if(!desktop.StartsWith("DesktopControl_") || Name(active)==desktop ||
                   !window.IsVisible || !window.IsEnabled || Application.Current.Windows.Count!=1 ||
                   Sensitive(window))return;
            }finally{if(active!=IntPtr.Zero)CloseDesktop(active);}
            window.UpdateLayout();
            var scale=PresentationSource.FromVisual(window).CompositionTarget.TransformToDevice;
            var visual=(FrameworkElement)VisualTreeHelper.GetChild(window,0);
            int width=(int)Math.Round(visual.ActualWidth*scale.M11);
            int height=(int)Math.Round(visual.ActualHeight*scale.M22);
            if(width<1 || height<1 || width>4096 || height>4096)return;
            var bitmap=new RenderTargetBitmap(width,height,96*scale.M11,96*scale.M22,PixelFormats.Pbgra32);
            bitmap.Render(visual);
            var encoder=new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(bitmap));
            using(var stream=File.Open(request+".tmp",FileMode.CreateNew))encoder.Save(stream);
            File.Move(request+".tmp",request+".png");
        };
        timer.Start();
    }
}
