using System;using System.IO;using System.Reflection;using System.Security.Cryptography;using System.Linq;
public static class FinalPayloadTest{
 static string H(string p){using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static void Main(string[] a){
  var asm=Assembly.LoadFrom(a[0]);var t=asm.GetType("Setup");var m=t.GetField("M",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);var targets=(Array)m.GetType().GetProperty("targets").GetValue(m,null);
  if(Directory.Exists(a[1]))throw new Exception("new stage directory required");Directory.CreateDirectory(a[1]);
  try{t.GetMethod("StagePayload",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{a[1],a[2]});}catch(TargetInvocationException ex){throw ex.InnerException;}
  foreach(var x in targets){string path=(string)x.GetType().GetProperty("path").GetValue(x,null);string wanted=(string)x.GetType().GetProperty("translated").GetValue(x,null);string actual=H(Path.Combine(a[1],"stage",path));if(actual!=wanted)throw new Exception(path);Console.WriteLine("PASS "+path);}
  Console.WriteLine("PASS FINAL PAYLOAD: "+targets.Length);
 }
}
