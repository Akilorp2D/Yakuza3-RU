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
 static void AssertRemoved(string g,string b,string stock,string warning,string label){A(warning==null,label+" cleanup no warning");A(Current(g,false),label+" exact stock and three absent files");A(!Directory.Exists(b)&&!File.Exists(P(g,"Uninstall-Russian.exe")),label+" backup/uninstaller absent");A(H(P(g,"Yakuza3.exe"))==H(P(stock,"Yakuza3.exe"))&&File.ReadAllText(P(g,"unrelated.txt"))=="untouched",label+" EXE and unrelated file preserved");}
 static Dictionary<string,string> State(string g){return targets.ToDictionary(x=>(string)x["path"],x=>H(P(g,(string)x["path"])));}
 static bool Same(string g,Dictionary<string,string> state){return state.All(x=>H(P(g,x.Key))==x.Value);}
 static void Main(string[] a){
 Console.OutputEncoding=System.Text.Encoding.UTF8;
 r8=Assembly.LoadFrom(a[0]).GetType("Setup");r9=Assembly.LoadFrom(a[1]).GetType("Setup");targets=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[2]))["targets"]).Cast<Dictionary<string,object>>().ToArray();
 Console.WriteLine("EXACT 1.2 setup_sha256="+H(a[1])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location));string parent=a[3],stock=a[4];
 A(targets.Length==22&&targets.Count(t=>t["stock"]!=null)==19,"manifest 22 targets, 19 replaced, 3 added");
 var g=Fixture(parent,stock,"Migration97",97);Call(r8,"Install",g,false);var b=(string)Call(r8,"FindBackup",g);
 var oldManifest=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(P(b,"manifest.json")))["targets"]).Cast<Dictionary<string,object>>().ToArray();
 A(oldManifest.Length==21&&oldManifest.All(x=>H(P(g,(string)x["path"]))==(string)x["translated"]),"exact published 1.1 fixture installed at "+g.Length+" chars");
 string extra=P(g,"data/minigame/karaoke_en_o.par");File.WriteAllText(extra,"foreign game archive");string foreignHash=H(extra);var state=State(g);int count=Directory.GetDirectories(b).Length;
 A(Block(()=>Call(r9,"Maintain",g,b,false,false),"karaoke_en_o.par"),"new target name collision blocks update");
 A(Same(g,state)&&Directory.GetDirectories(b).Length==count&&H(extra)==foreignHash,"all target bytes and transaction count unchanged during collision refusal");
 File.Move(extra,P(parent,"migration-foreign-sentinel.txt"));
 Call(r9,"Maintain",g,b,false,false); A(Current(g,true),"1.1 -> 1.2 repair installs all 22 exact target hashes");A(H(P(parent,"migration-foreign-sentinel.txt"))==foreignHash,"foreign file saved separately remains intact");
 var mail=P(g,"data/scenario_en/mail.bin");var correct=File.ReadAllBytes(mail);File.WriteAllText(mail,"third party edit");state=State(g);count=Directory.GetDirectories(b).Length;
 A(Block(()=>Call(r9,"Maintain",g,b,false,false),"mail.bin"),"unknown mail resource blocks repair");A(Block(()=>Call(r9,"RemoveAndCleanup",g,b,false),"mail.bin"),"unknown mail resource blocks uninstall");
 A(Same(g,state)&&Directory.GetDirectories(b).Length==count&&File.Exists(P(g,"Uninstall-Russian.exe")),"repair and uninstall refusal leave all target bytes, backup count and uninstaller unchanged");
 File.WriteAllBytes(mail,correct);
 var regState=r9.Assembly.GetType("RegState");var before=Activator.CreateInstance(regState);regState.GetProperty("exists").SetValue(before,false,null);regState.GetProperty("values").SetValue(before,Array.CreateInstance(r9.Assembly.GetType("RegValue"),0),null);
 var registration=Call(r9,"ExpectedRegistration",g,b,before,null);var values=(Array)regState.GetProperty("values").GetValue(registration,null);
 var v=values.Cast<object>().Single(x=>(string)x.GetType().GetProperty("name").GetValue(x,null)=="DisplayVersion");
 A(((string[])v.GetType().GetProperty("data").GetValue(v,null)).Single()=="1.2","new registration display version 1.2 model (no registry mutations)");
 var warning=(string)Call(r9,"RemoveAndCleanup",g,b,false);AssertRemoved(g,b,stock,warning,"1.1 -> 1.2 -> remove");
 g=Fixture(parent,stock,"Fresh120",120);Call(r9,"Install",g,false);b=(string)Call(r9,"FindBackup",g);A(Current(g,true),"1.2 fresh 120-char path accepts preflight and installs 22 targets");
 Call(r9,"Maintain",g,b,false,false);A(Current(g,true),"1.2 fresh repair keeps all 22 hashes");warning=(string)Call(r9,"RemoveAndCleanup",g,b,false);AssertRemoved(g,b,stock,warning,"1.2 120");
 var ver=FileVersionInfo.GetVersionInfo(a[1]); A(ver.FileVersion=="1.2.0.0"&&ver.ProductVersion=="1.2.0.0","installer metadata 1.2.0.0");
 Console.WriteLine("PASS TOTAL: "+n);
 }
}
