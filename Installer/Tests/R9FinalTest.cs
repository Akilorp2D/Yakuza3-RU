using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Security.Cryptography;using System.Web.Script.Serialization;using System.Diagnostics;
class R9Test{
 static int n; static Type r8,r9; static Dictionary<string,object>[] targets;
 static string H(string p){if(!File.Exists(p))return null;using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string P(string a,string b){return Path.Combine(a,b.Replace('/',Path.DirectorySeparatorChar));}
 static object Call(Type t,string m,params object[] a){try{return t.GetMethod(m,BindingFlags.Static|BindingFlags.NonPublic|BindingFlags.Public).Invoke(null,a);}catch(TargetInvocationException ex){throw ex.InnerException;}}
 static void A(bool v,string m){if(!v)throw new Exception(m);n++;Console.WriteLine("PASS: "+m);}
 static bool Block(Action a,string path){try{a();return false;}catch(InvalidOperationException e){Console.WriteLine("REFUSED: "+e.Message);return e.Message.Contains(path);}}
 static string Fixture(string parent,string stock,string name,int len){
  string g=P(parent,name);if(len>g.Length)g+=new string('x',len-g.Length);
  if(Directory.Exists(g))throw new Exception("fixture exists");Directory.CreateDirectory(g);
  File.Copy(P(stock,"Yakuza3.exe"),P(g,"Yakuza3.exe"));
  foreach(var x in targets.Where(x=>x["stock"]!=null)){
   var path=(string)x["path"];var f=P(g,path);Directory.CreateDirectory(Path.GetDirectoryName(f));File.Copy(P(stock,path),f);if(H(f)!=(string)x["stock"])throw new Exception("stock hash mismatch: "+path);
  }
  File.WriteAllText(P(g,"unrelated.txt"),"untouched");return g;
 }
 static bool Current(string g,bool translated){return targets.All(x=>H(P(g,(string)x["path"]))==(string)x[translated?"translated":"stock"]);}
 static void AssertRemoved(string g,string b,string stock,string warning,string label){A(warning==null,label+" cleanup no warning");A(Current(g,false),label+" exact stock and two absent files");A(!Directory.Exists(b)&&!File.Exists(P(g,"Uninstall-Russian.exe")),label+" backup/uninstaller absent");A(H(P(g,"Yakuza3.exe"))==H(P(stock,"Yakuza3.exe"))&&File.ReadAllText(P(g,"unrelated.txt"))=="untouched",label+" EXE and unrelated file preserved");}
 static void Main(string[] a){
 Console.OutputEncoding=System.Text.Encoding.UTF8;
 r9=Assembly.LoadFrom(a[0]).GetType("Setup");targets=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[1]))["targets"]).Cast<Dictionary<string,object>>().ToArray();
 Console.WriteLine("EXACT R9C setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location));string parent=a[2],stock=a[3];
 var g=Directory.GetDirectories(parent,"PreflightTooLong*").Single();
 A(Current(g,false)&&!Directory.Exists(P(g,"Yakuza3-RU-Backup")),"long-path fixture clean after predecessor refusal");
 A(Block(()=>Call(r9,"Install",g,false),"Слишком длинная"),"future long path preflight refuses installation explicitly");A(Current(g,false)&&!Directory.Exists(P(g,"Yakuza3-RU-Backup")),"long path refusal creates no backup or game changes");
 g=Directory.GetDirectories(parent,"New120*").Single();A(Current(g,false),"120 path fixture clean");
 Call(r9,"Install",g,false);var b=(string)Call(r9,"FindBackup",g);A(Current(g,true),"R9C fresh 120-char path accepts preflight and installs 21 exact targets");string warning=(string)Call(r9,"RemoveAndCleanup",g,b,false);AssertRemoved(g,b,stock,warning,"R9C 120");
 Console.WriteLine("PASS TOTAL: "+n);
 }
}
