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
  r8=Assembly.LoadFrom(a[0]).GetType("Setup");r9=Assembly.LoadFrom(a[1]).GetType("Setup");targets=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[2]))["targets"]).Cast<Dictionary<string,object>>().ToArray();
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[1])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location));string parent=a[3],stock=a[4];
  var old=Fixture(parent,stock,"Legacy97",97);Call(r8,"Install",old,false);var oldb=(string)Call(r8,"FindBackup",old);A(Current(old,true),"exact 1.1 fixture installed at path length "+old.Length);
  var historic=Fixture(parent,stock,"Historical",0);Call(r8,"Install",historic,false);var hb=(string)Call(r8,"FindBackup",historic);var hm=P(historic,"data/scenario_en/mail.bin");File.WriteAllText(hm,"third party original text");string foreignHash=H(hm);Call(r8,"Maintain",historic,hb,false,false);A(Current(historic,true),"R8 repair reproduced historic foreign snapshot");
  var warning=(string)Call(r9,"RemoveAndCleanup",old,oldb,false);AssertRemoved(old,oldb,stock,warning,"R8 97 -> R9");
  warning=(string)Call(r9,"RemoveAndCleanup",historic,hb,false);A(warning!=null&&warning.Contains("mail.bin"),"historic unknown snapshot prevents destructive cleanup");A(Current(historic,false),"historic fixture originals restored");A(Directory.GetFiles(hb,"*",SearchOption.AllDirectories).Any(x=>H(x)==foreignHash),"historical foreign bytes survive");
  foreach(int len in new[]{96,97,120}){
   var g=Fixture(parent,stock,"New"+len,len);Call(r9,"Install",g,false);var b=(string)Call(r9,"FindBackup",g);A(Current(g,true),"R9 install path "+g.Length+" exact payload");
   if(len==97){
    var mail=P(g,"data/scenario_en/mail.bin");var original=File.ReadAllBytes(mail);File.WriteAllText(mail,"different mod");string h=H(mail);int count=Directory.GetDirectories(b).Length;
    A(Block(()=>Call(r9,"Maintain",g,b,false,false),"mail.bin"),"foreign changed mail blocks repair");A(Block(()=>Call(r9,"RemoveAndCleanup",g,b,false),"mail.bin"),"foreign changed mail blocks uninstall");
    A(H(mail)==h&&Directory.GetDirectories(b).Length==count&&File.Exists(P(g,"Uninstall-Russian.exe")),"refusal leaves file and backup/operation count unchanged");
    File.WriteAllBytes(mail,original);Call(r9,"Maintain",g,b,false,false);A(Current(g,true),"repair after manual restoration succeeds");
   }
   warning=(string)Call(r9,"RemoveAndCleanup",g,b,false);AssertRemoved(g,b,stock,warning,"R9 "+len);
  }
  var ver=FileVersionInfo.GetVersionInfo(a[1]); A(ver.FileVersion=="1.2.0.0"&&ver.ProductVersion=="1.2.0.0","installer metadata 1.2.0.0");
  Console.WriteLine("PASS TOTAL: "+n);
 }
}
