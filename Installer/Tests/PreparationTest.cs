using System;using System.IO;using System.Linq;using System.Reflection;using System.Security.Cryptography;using System.Collections.Generic;using System.Web.Script.Serialization;
public static class PreparationTest{
 static int n;
 static void Assert(bool b,string text){if(!b)throw new Exception(text);Console.WriteLine("PASS: "+text);n++;}
 static string P(string g,string x){return Path.Combine(g,x.Replace('/',Path.DirectorySeparatorChar));}
 static string H(string p){if(!File.Exists(p))return null;using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static object Call(Type t,string n,params object[] a){try{return t.GetMethod(n,BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,a);}catch(TargetInvocationException ex){throw ex.InnerException;}}
 static void Copy(string a,string b){Directory.CreateDirectory(Path.GetDirectoryName(b));File.Copy(a,b);}
 static void Main(string[] a){
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location)+" manifest_sha256="+H(a[2])+" run="+Guid.NewGuid().ToString("N"));
  var g=Path.GetFullPath(a[1]);if(Path.GetFileName(g)!="Fixture"||Directory.Exists(g))throw new Exception("new isolated fixture required");
  var t=Assembly.LoadFrom(a[0]).GetType("Setup");var ts=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[2]))["targets"]).Cast<Dictionary<string,object>>().ToArray();
  Directory.CreateDirectory(g);Copy(P(a[3],"Yakuza3.exe"),P(g,"Yakuza3.exe"));
  foreach(var x in ts.Where(x=>x["stock"]!=null))Copy(P(a[3],(string)x["path"]),P(g,(string)x["path"]));
  var gameHash=H(P(g,"Yakuza3.exe"));bool hit=false,blocked=false;
  var log=t.GetField("log",BindingFlags.Static|BindingFlags.NonPublic);
  log.SetValue(null,(Action<string>)delegate(string s){if(!hit&&s.StartsWith("Резервная копия:")){hit=true;throw new IOException("injected preparation failure");}});
  try{Call(t,"Install",g,false);}catch(InvalidOperationException){blocked=true;}finally{log.SetValue(null,(Action<string>)delegate{});}
  Assert(hit&&blocked,"failure during preparation reproduced");
  Assert(ts.All(x=>H(P(g,(string)x["path"]))==(string)x["stock"])&&gameHash==H(P(g,"Yakuza3.exe"))&&!File.Exists(P(g,"Uninstall-Russian.exe")),"preparation failure leaves game unchanged");
  var b=Directory.GetDirectories(P(g,"Yakuza3-RU-Backup")).Single();
  var tx=Directory.GetDirectories(b,"maintenance-*").Single();
  Assert(File.ReadAllText(P(tx,"state.txt")).Trim()=="PREPARATION_ABORTED"&&File.ReadAllText(P(b,"state.txt")).Trim()=="ABORTED","preparation failure recorded, no pending writes");
  Assert(ts.Where(x=>x["stock"]!=null).All(x=>H(P(b,"original/"+(string)x["path"]))==(string)x["stock"]),"all original backups preserved");
  object[] inspect={g,null};
  Assert((string)Call(t,"Inspect",inspect)=="CLEAN","next operation sees clean game, not false recovery");
  Console.WriteLine("PASS TOTAL: "+n);
 }
}