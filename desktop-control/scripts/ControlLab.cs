// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
using System;
using System.Windows.Interop;
using System.Runtime.InteropServices;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Automation;
using System.Windows.Threading;

class ControlLab : Window {
    readonly StackPanel body=new StackPanel {Margin=new Thickness(26,20,26,20)};
    static T Id<T>(T e,string id) where T:FrameworkElement {
        AutomationProperties.SetAutomationId(e,id);return e;
    }
    TextBlock Label(string label,int size) {
        var b=new TextBlock{Text=label,FontSize=size,Margin=new Thickness(0,6,0,6)};
        body.Children.Add(b);return b;
    }
    [DllImport("user32.dll")]static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
    [StructLayout(LayoutKind.Sequential)]struct Packet{public IntPtr kind;public int size;public IntPtr data;}
    // Local fixture only. Dispatch control actions, never return expected results.
    IntPtr Receive(IntPtr h,int msg,IntPtr sender,IntPtr data,ref bool handled){
        if(msg!=0x4a)return IntPtr.Zero;
        handled=true;
        try{
            var p=(Packet)Marshal.PtrToStructure(data,typeof(Packet));
            if(p.kind.ToInt64()!=3025 || p.size<2 || p.size>512 || p.size%2!=0 || IsActive)return IntPtr.Zero;
            var args=Marshal.PtrToStringUni(p.data,p.size/2).Split(new[]{(char)31},3);
            if(args.Length!=3)return IntPtr.Zero;
            var e=FindName(args[1]) as Control;
            if(e==null || !e.IsEnabled || !e.IsVisible)return IntPtr.Zero;
            string v=args[2];
            if(args[0]=="input" && e is TextBox && ((TextBox)e).Text=="" && v.Length<=64)
                ((TextBox)e).Text=v;
            else if(args[0]=="toggle" && e is CheckBox && (v=="On"||v=="Off"))
                ((CheckBox)e).IsChecked=v=="On";
            else if(args[0]=="select" && e is ComboBox){
                var b=(ComboBox)e;
                b.SelectedItem=b.Items.Cast<ComboBoxItem>().Single(x=>x.Content.ToString()==v);
            }else if(args[0]=="click" && e is Button)
                e.RaiseEvent(new RoutedEventArgs(Button.ClickEvent,e));
            else return IntPtr.Zero;
            return new IntPtr(1);
        }catch{return IntPtr.Zero;}
    }
    ControlLab(){
        NameScope.SetNameScope(this,new NameScope());
        SourceInitialized+=delegate{
            var handle=new WindowInteropHelper(this).Handle;
            HwndSource.FromHwnd(handle).AddHook(Receive);
            SetWindowPos(handle,new IntPtr(1),0,0,0,0,0x13);
        };
        Loaded+=delegate{SetWindowPos(new WindowInteropHelper(this).Handle,new IntPtr(1),0,0,0,0,0x13);};
        Title="Desktop Control · 操作テスト";
        ShowActivated=false;Width=420;SizeToContent=SizeToContent.Height;
        FontFamily=new FontFamily("Yu Gothic UI");FontSize=15;
        Background=Brushes.White;Foreground=Brushes.MidnightBlue;
        Content=body;
        Label("DESKTOP CONTROL    /    03",12).Foreground=Brushes.Teal;
        Label("登録フォームの検証",24).FontWeight=FontWeights.Bold;
        Label("データはこの画面内だけで使用します。",13);
        Label("名前",14);
        var name=Id(new TextBox{Padding=new Thickness(6),MaxLength=64},"Name");
        AutomationProperties.SetName(name,"名前");
        body.Children.Add(name);
        Label("テスト環境",14);
        var combo=Id(new ComboBox{Padding=new Thickness(6)},"Environment");
        AutomationProperties.SetName(combo,"テスト環境");
        foreach(string t in new[]{"開発","検証","本番相当"})combo.Items.Add(new ComboBoxItem{Content=t});
        combo.SelectedIndex=0;body.Children.Add(combo);
        var agree=Id(new CheckBox{Content="確認済み",Margin=new Thickness(0,15,0,15)},"Confirmed");
        body.Children.Add(agree);
        var submit=Id(new Button{Content="登録",Background=Brushes.Teal,Foreground=Brushes.White,
            BorderThickness=new Thickness(0),Padding=new Thickness(8)},"Submit");
        body.Children.Add(submit);
        var status=Id(Label("未登録",18),"Status");
        var count=Id(Label("登録件数 0",14),"Count");
        var summary=Id(Label("データなし",14),"Summary");
        int records=0;
        var timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(450)};
        timer.Tick+=delegate{
            timer.Stop();records++;count.Text="登録件数 "+records;
            summary.Text=((ComboBoxItem)combo.SelectedItem).Content+" / "+name.Text.Length+"文字";
            status.Text="登録完了";submit.IsEnabled=true;name.IsEnabled=combo.IsEnabled=agree.IsEnabled=true;
        };
        submit.Click+=delegate{
            if(String.IsNullOrWhiteSpace(name.Text)||agree.IsChecked!=true){
                status.Text="入力不足";return;
            }
            status.Text="処理中";submit.IsEnabled=false;name.IsEnabled=combo.IsEnabled=agree.IsEnabled=false;timer.Start();
        };
        var line=new StackPanel{Orientation=Orientation.Horizontal};
        body.Children.Add(line);
        foreach(string id in new[]{"Left","Right","Disabled"}){
            var b=Id(new Button{Content=id=="Disabled"?"無効":"詳細",Width=84,Margin=new Thickness(0,6,8,0),
                IsEnabled=id!="Disabled"},id);
            b.Click+=delegate{status.Text=id;};
            line.Children.Add(b);
        }
        foreach(var e in body.Children.OfType<Control>().Concat(line.Children.OfType<Control>()))
            RegisterName(AutomationProperties.GetAutomationId(e),e);
    }
    [STAThread] static void Main(){new Application().Run(new ControlLab());}
}
