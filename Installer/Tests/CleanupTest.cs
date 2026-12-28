using System;using System.IO;using System.Linq;using System.Reflection;using System.Security.Cryptography;using System.Collections.Generic;using System.Web.Script.Serialization;
class CleanupTest{
 static int n;
 static Type t;
 static Dictionary<string,object>[] targets;
 static string H(string p){if(!File.Exists(p))return null;using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string P(string a,string b){return Path.Combine(a,b.Replace('/',Path.DirectorySeparatorChar));}
 static object Call(string m,params object[] a){try{return t.GetMethod(m,BindingFlags.Static|BindingFlags.NonPublic|BindingFlags.Public).Invoke(null,a);}catch(TargetInvocationException ex){throw ex.InnerException;}}
 static void A(bool v,string m){if(!v)throw new Exception(m);n++;Console.WriteLine("PASS: "+m);}
 static bool Block(Action a){try{a();return false;}catch(InvalidOperationException){return true;}}
 static string Fixture(string parent,string stock,string name){
  var g=P(parent,name+"/Fixture");if(Directory.Exists(g))throw new Exception("fixture exists");Directory.CreateDirectory(g);
  File.Copy(P(stock,"Yakuza3.exe"),P(g,"Yakuza3.exe"));
  foreach(var x in targets.Where(x=>x["stock"]!=null)){
   var path=(string)x["path"];var f=P(g,path);Directory.CreateDirectory(Path.GetDirectoryName(f));File.Copy(P(stock,path),f);if(H(f)!=(string)x["stock"])throw new Exception("stock hash mismatch: "+path);
  }
  File.WriteAllText(P(g,"unrelated.txt"),"untouched");return g;
 }
 static bool Current(string g,bool translated){return targets.All(x=>H(P(g,(string)x["path"]))==(string)x[translated?"translated":"stock"]);}
 static void Main(string[] a){
  t=Assembly.LoadFrom(a[0]).GetType("Setup");targets=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[1]))["targets"]).Cast<Dictionary<string,object>>().ToArray();
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location));
  string parent=a[2],stock=a[3];
  A(Block(()=>Call("Game",P(parent,"does-not-exist"))),"nonexistent game path rejected");
  A(Block(()=>Call("Game",parent)),"existing directory without game rejected");
  string g=Fixture(parent,stock,"Normal"),exe=H(P(g,"Yakuza3.exe"));
  Call("Install",g,false);string b=(string)Call("FindBackup",g);
  A(Current(g,true),"install exact 21 resources");A(Directory.Exists(b),"backup created");
  Call("Maintain",g,b,false,false);A(Current(g,true),"repair preserves 21 resources");
  // If restoration cannot be authenticated, no cleanup may happen.
  string original=P(b,"original/data/2d/cse_en.par"),oh=H(original);
  using(var f=new FileStream(original,FileMode.Open,FileAccess.ReadWrite)){int x=f.ReadByte();f.Position=0;f.WriteByte((byte)(x^1));}
  A(Block(()=>Call("RemoveAndCleanup",g,b,false)),"corrupt original blocks uninstall and cleanup");
  A(Directory.Exists(b)&&Current(g,true),"failed uninstall preserves backup and localized game");
  using(var f=new FileStream(original,FileMode.Open,FileAccess.ReadWrite)){int x=f.ReadByte();f.Position=0;f.WriteByte((byte)(x^1));}
  A(H(original)==oh,"test corruption restored");
  var warning=(string)Call("RemoveAndCleanup",g,b,false);
  A(warning==null,"post-commit cleanup returned success");
  A(!Directory.Exists(b)&&!Directory.Exists(P(g,"Yakuza3-RU-Backup")),"backup and empty parent removed");
  A(Current(g,false),"all 19 originals and absent added files confirmed");
  A(!File.Exists(P(g,"Uninstall-Russian.exe"))&&H(P(g,"Yakuza3.exe"))==exe&&File.ReadAllText(P(g,"unrelated.txt"))=="untouched","root uninstaller removed, EXE and unrelated file preserved");
  g=Fixture(parent,stock,"Foreign");Call("Install",g,false);b=(string)Call("FindBackup",g);
  string foreign=P(b,"personal.txt");File.WriteAllText(foreign,"must keep");
  warning=(string)Call("RemoveAndCleanup",g,b,false);
  A(warning!=null&&warning.Contains("personal.txt"),"unknown file blocks cleanup with warning");
  A(File.ReadAllText(foreign)=="must keep"&&Directory.Exists(P(b,"original")),"unknown file and all original copies preserved");
  A(Current(g,false),"restoration itself still succeeds");
  g=Fixture(parent,stock,"Standalone");Call("Install",g,false);b=(string)Call("FindBackup",g);
  Console.WriteLine("STANDALONE_FIXTURE="+g);Console.WriteLine("STANDALONE_BACKUP="+b);Console.WriteLine("PASS TOTAL: "+n);
 }
}