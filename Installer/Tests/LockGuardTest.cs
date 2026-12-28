using System;using System.IO;using System.Reflection;using System.Diagnostics;using System.Threading;using System.Security.Cryptography;
public static class LockGuardTest{
 static int n;
 static void Assert(bool b,string text){if(!b)throw new Exception(text);Console.WriteLine("PASS: "+text);n++;}
 static object Call(Type t,string n,params object[] a){try{return t.GetMethod(n,BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,a);}catch(TargetInvocationException ex){throw ex.InnerException;}}
 static bool Busy(Type t,string method,params object[] a){try{Call(t,method,a);return false;}catch(InvalidOperationException e){return e.Message.Contains("уже выполняет операцию");}}
 static string H(string p){using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string Q(string p){return "\""+p+"\"";}
 static int Run(string exe,string args){using(var p=Process.Start(new ProcessStartInfo(exe,args){UseShellExecute=false,CreateNoWindow=true})){if(!p.WaitForExit(30000)){p.Kill();throw new Exception("timed out");}return p.ExitCode;}}
 static void Main(string[] a){
  if(a[0]=="hold"){var t=Assembly.LoadFrom(a[1]).GetType("Setup");using(var ready=EventWaitHandle.OpenExisting(a[2]))using(var release=EventWaitHandle.OpenExisting(a[3]))using((IDisposable)Call(t,"AcquireOperation")){ready.Set();if(!release.WaitOne(90000))Environment.Exit(12);}return;}
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" uninstaller_sha256="+H(a[1])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location)+" run="+Guid.NewGuid().ToString("N"));
  var tp=Assembly.LoadFrom(a[0]).GetType("Setup");string g=a[2],id=Guid.NewGuid().ToString("N");
  using(var ready=new EventWaitHandle(false,EventResetMode.ManualReset,"Local\\Y3RU-QA-ready-"+id))
  using(var release=new EventWaitHandle(false,EventResetMode.ManualReset,"Local\\Y3RU-QA-release-"+id))
  using(var child=Process.Start(new ProcessStartInfo(Assembly.GetExecutingAssembly().Location,"hold "+Q(a[0])+" "+Q("Local\\Y3RU-QA-ready-"+id)+" "+Q("Local\\Y3RU-QA-release-"+id)){UseShellExecute=false,CreateNoWindow=true})){
    try{
      Assert(ready.WaitOne(15000),"first process acquires mutex");
      Assert(Busy(tp,"Install",g,false),"second installer blocked");
      Assert(Busy(tp,"Maintain",g,Path.Combine(g,"test-backup"),false,false),"second repair blocked");
      Assert(Busy(tp,"Maintain",g,Path.Combine(g,"test-backup"),true,false),"second removal blocked");
      Assert(Busy(tp,"RecoverPending",g,false),"second recovery blocked");
      Assert(Busy(tp,"PendingForUi",g),"GUI cannot offer recovery during active operation");
      Assert(Busy(tp,"Inspect",g,null),"inspection blocked during active operation");
      Assert(Run(a[0],"--check "+Q(g))==2,"actual setup CLI exits while busy");
      Assert(Run(a[1],"--restore "+Q(g)+" "+Q(Path.Combine(g,"test-backup")))==2,"actual uninstaller CLI exits while busy");
    }finally{release.Set();if(!child.WaitForExit(15000))child.Kill();}
    Assert(child.ExitCode==0,"lock owner released normally");
  }
  using((IDisposable)Call(tp,"AcquireOperation"))Assert(true,"next operation acquires released mutex");
  Console.WriteLine("PASS TOTAL: "+n);
 }
}