using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
namespace ImeManager {
// msime.h uses byte-packed IMEWRD even on x64. Keep the native vtable order.
[StructLayout(LayoutKind.Sequential,Pack=1)]
internal struct Entry {public IntPtr y,v;public uint pos,a,b;public int cb,uct;public IntPtr comment;}
[ComImport,Guid("019F7153-E6DB-11d0-83C3-00C04FDDB82E"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IFeDict {
 [PreserveSig]int Open(IntPtr path,IntPtr header);
 [PreserveSig]int Close();
 void Header();void Property();void PosTable();
 [PreserveSig]int GetWords(IntPtr first,IntPtr last,IntPtr display,uint pos,uint fields,uint src,IntPtr buf,int size,out int count);
 [PreserveSig]int NextWords(IntPtr buf,int size,out int count);
 void Create();void SetHeader();void Exists();void Depends();
 [PreserveSig]int RegisterWord(int operation,ref Entry word);
}

public sealed class Word {
 public string Reading, Text, Comment;
 public uint Pos;
 public int Kind;
}
public static class DictionaryApi {
 const int More=0x47200, Empty=0x47201, None=unchecked((int)0x80047304);
 static void Check(int hr,string action) {
  // S_FALSE and WORD_EXISTS are not confirmations.
  if(hr!=0) throw new InvalidOperationException(action+" HRESULT "+hr.ToString("X8"));
 }
 static string Use(string path,Action<IFeDict> body) {
  var d=(IFeDict)Activator.CreateInstance(Type.GetTypeFromProgID("MSIME.Japan.FEDict",true));
  IntPtr p=Marshal.AllocHGlobal(1024);
  try {
   Marshal.Copy(new byte[1024],0,p,1024);
   if(path!=null) {
    if(!System.IO.File.Exists(path)||path.Length>=260)throw new ArgumentException("Bad path");
    IntPtr raw=Marshal.StringToCoTaskMemAnsi(path);
    try {
     if(Marshal.PtrToStringAnsi(raw)!=path)throw new ArgumentException("ANSI path mismatch");
     int n=0;
     while(Marshal.ReadByte(raw,n)!=0) {
      if(n>=259)throw new ArgumentException("Long ANSI path");
      Marshal.WriteByte(p,n,Marshal.ReadByte(raw,n)); n++;
     }
    }finally{Marshal.FreeCoTaskMem(raw);}
   }
   int hr=d.Open(p,IntPtr.Zero);
   if(hr!=Empty)Check(hr,"Open");
   try {
    string actual=Marshal.PtrToStringAnsi(p);
    if(String.IsNullOrEmpty(actual)||!System.IO.Path.IsPathFullyQualified(actual)||
       (path!=null&&!String.Equals(actual,path,StringComparison.OrdinalIgnoreCase)))throw new Exception("Dictionary path mismatch");
    body(d);
    return actual;
   }finally{Check(d.Close(),"Close");}
  }finally{Marshal.FreeHGlobal(p);Marshal.FinalReleaseComObject(d);}
 }
 public static string Current(){return Use(null,d=>{});}
 public static Dictionary<string,object> Index(string path) {
  var index=new Dictionary<string,object>(StringComparer.Ordinal);
  foreach(var e in Read(path)){
   index.Add(e.Reading+"\0"+e.Text+"\0"+e.Pos,e);
  }
  return index;
 }
 public static Word[] Read(string path,int size=65536) {
  if(size<4096||size>16777216)throw new ArgumentOutOfRangeException();
  var list=new List<Word>();
  Use(path,d=>{
   IntPtr buf=Marshal.AllocHGlobal(size);
   try {
    int hr=d.GetWords(IntPtr.Zero,IntPtr.Zero,IntPtr.Zero,0x1ffff,15,1,buf,size,out int count);
    if(hr==None||hr==Empty)return;
    while(true){
     if(hr!=More)Check(hr,"GetWords");
     if(count<0||count>size/Marshal.SizeOf<Entry>()||(count==0&&hr==More))throw new Exception("Invalid page");
     for(int i=0;i<count;i++){
      var e=Marshal.PtrToStructure<Entry>(buf+i*Marshal.SizeOf<Entry>());
      if(e.cb<0||e.cb>size||e.y==IntPtr.Zero||e.v==IntPtr.Zero)throw new Exception("Invalid word");
      byte[] bytes=new byte[e.cb];
      if(e.cb>0)Marshal.Copy(e.comment,bytes,0,e.cb);
      list.Add(new Word{Reading=Marshal.PtrToStringUni(e.y),Text=Marshal.PtrToStringUni(e.v),
       Pos=e.pos,Kind=e.uct,Comment=Convert.ToBase64String(bytes)});
     }
     if(hr==0)break;
     hr=d.NextWords(buf,size,out count);
    }
   }finally{Marshal.FreeHGlobal(buf);}
  });
  return list.ToArray();
 }
 public static void Change(string path,bool add,string reading,string text,uint pos,int kind,string comment){
  if(String.IsNullOrWhiteSpace(path))throw new ArgumentException();
  byte[] bytes=Convert.FromBase64String(comment);
  Use(path,d=>{
   Entry e=new Entry{pos=pos,uct=kind,cb=bytes.Length};
   try {
    e.y=Marshal.StringToCoTaskMemUni(reading);
    e.v=Marshal.StringToCoTaskMemUni(text);
    if(bytes.Length>0){
     e.comment=Marshal.AllocCoTaskMem(bytes.Length+2);
     Marshal.Copy(bytes,0,e.comment,bytes.Length);
     Marshal.WriteInt16(e.comment,bytes.Length,0);
    }
    Check(d.RegisterWord(add?1:2,ref e),add?"Add":"Delete");
   }finally{Marshal.FreeCoTaskMem(e.y);Marshal.FreeCoTaskMem(e.v);Marshal.FreeCoTaskMem(e.comment);}
  });
 }
}
}
