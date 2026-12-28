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
 static string Quote(string s){return "\""+s+"\"";}
 static void Child(string exe,string g,string action,string trigger,int expected){
  var args=String.Join(" ",new[]{"--child",exe,g,action,trigger}.Select(Quote));
  using(var p=Process.Start(new ProcessStartInfo(Assembly.GetExecutingAssembly().Location,args){UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true})){
   string output=p.StandardOutput.ReadToEnd(),error=p.StandardError.ReadToEnd();p.WaitForExit();
   Console.WriteLine("CHILD "+action+" exit="+p.ExitCode);if(output.Length>0)Console.WriteLine(output.Trim());if(error.Length>0)Console.WriteLine(error.Trim());
   A(p.ExitCode==expected,"child "+action+" exited "+expected);
  }
 }
 static void ChildMain(string[] a){
  var t=Assembly.LoadFrom(a[1]).GetType("Setup");string g=a[2],action=a[3],trigger=a[4];
  if(trigger!="none")t.GetField("log",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,new Action<string>(s=>{
   if((s.StartsWith("Установлен: ")||s.StartsWith("Восстановлен: "))&&s.EndsWith(trigger,StringComparison.Ordinal)){
    Console.WriteLine("INTERRUPTED AFTER "+s);Console.Out.Flush();Environment.Exit(77);
   }
  }));
  if(action=="install")Call(t,"Install",g,false);
  else {var b=(string)Call(t,"FindBackup",g);Call(t,"Maintain",g,b,action=="remove",false);}
 }
 static string Pending(string g){
  return Directory.GetFiles(P(g,"Yakuza3-RU-Backup"),"state.txt",SearchOption.AllDirectories).Where(x=>File.ReadAllText(x).Trim()=="APPLYING").Select(Path.GetDirectoryName).Single();
 }
 static Dictionary<string,object> J(string tx){return new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(P(tx,"journal.json")));}
 static Dictionary<string,object>[] Files(Dictionary<string,object> j){return ((System.Collections.ArrayList)j["files"]).Cast<Dictionary<string,object>>().ToArray();}
 static void ReSeal(string tx,Dictionary<string,object> j){var bytes=new System.Text.UTF8Encoding(false).GetBytes(new JavaScriptSerializer().Serialize(j));File.WriteAllBytes(P(tx,"journal.json"),bytes);File.WriteAllText(P(tx,"journal.sha256"),H(P(tx,"journal.json")),new System.Text.UTF8Encoding(false));}
 static bool FailAny(Action a){try{a();return false;}catch(Exception e){Console.WriteLine("EXPECTED REFUSAL: "+e.Message);return true;}}
 static void Recover(string g){Call(r9,"RecoverPending",g,false);}
 static void Tamper(string g,string tx){
  var state=State(g);var jf=P(tx,"journal.json");var sf=P(tx,"journal.sha256");var saved=File.ReadAllBytes(jf);var seal=File.ReadAllBytes(sf);
  var j=J(tx);var f=Files(j);j["files"]=f.Where(x=>(string)x["path"]!="Uninstall-Russian.exe").ToArray();
  File.WriteAllText(jf,new JavaScriptSerializer().Serialize(j),new System.Text.UTF8Encoding(false));
  A(FailAny(()=>Recover(g))&&Same(g,state)&&File.ReadAllText(P(tx,"state.txt")).Trim()=="APPLYING","omitted optional uninstaller with unchanged seal rejected before writes");
  File.WriteAllBytes(jf,saved);j=J(tx);f=Files(j);j["files"]=f.Skip(1).ToArray();ReSeal(tx,j);
  A(FailAny(()=>Recover(g))&&Same(g,state),"structurally incomplete re-sealed target set rejected before writes");
  File.WriteAllBytes(jf,saved);j=J(tx);f=Files(j);f.First(x=>(string)x["path"]=="data/db.ogre3/en/msg.bin")["after"]=new string('0',64);j["files"]=f;ReSeal(tx,j);
  A(FailAny(()=>Recover(g))&&Same(g,state),"invalid re-sealed target result rejected before writes");
  File.WriteAllBytes(jf,saved);File.WriteAllBytes(sf,seal);
  A(H(jf)==File.ReadAllText(sf),"genuine journal and seal restored after deliberate corruption");
 }
 static void Main(string[] a){
 Console.OutputEncoding=System.Text.Encoding.UTF8;
 if(a.Length>0&&a[0]=="--child"){try{ChildMain(a);return;}catch(Exception e){Console.Error.WriteLine(e);Environment.Exit(2);return;}}
 string old=a[0],final=a[1],parent=a[3],stock=a[4];r9=Assembly.LoadFrom(final).GetType("Setup");targets=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[2]))["targets"]).Cast<Dictionary<string,object>>().ToArray();
 Console.WriteLine("EXACT R10 setup_sha256="+H(final)+" test_sha256="+H(Assembly.GetExecutingAssembly().Location));
 var known=Directory.GetFiles(P(P(parent,"LegacyShort"),"Yakuza3-RU-Backup"),"YuiRuntime.ini",SearchOption.AllDirectories).Single();
 A(H(known)=="c04ae58cdbbe55e368d0684d85b0f967245f62fb2ab00d63cc05272d3a1231ff","exact historical unknown legacy INI snapshot bytes retained");
 var supp=Fixture(parent,stock,"Supplemental120",120);
 var supplemental=new[]{"YuiRuntime.ini","YuiRuntime.log","Yakuza3RU.log"}.ToDictionary(x=>x,x=>{File.WriteAllText(P(supp,x),"foreign "+x);return H(P(supp,x));});
 Call(r9,"Install",supp,false);var sb=(string)Call(r9,"FindBackup",supp);A(Current(supp,true)&&supplemental.All(x=>H(P(supp,x.Key))==x.Value),"R10 fresh 120-char installation exact 22 preserves all three pre-existing supplemental files");
 Call(r9,"Maintain",supp,sb,false,false);A(Current(supp,true)&&supplemental.All(x=>H(P(supp,x.Key))==x.Value),"R10 120-char repair exact 22 preserves all three supplemental files");
 var sw=(string)Call(r9,"RemoveAndCleanup",supp,sb,false);
 A(Current(supp,false)&&supplemental.All(x=>H(P(supp,x.Key))==x.Value)&&sw!=null&&sw.Contains("Дополнительные файлы оставлены")&&!Directory.Exists(sb)&&!File.Exists(P(supp,"Uninstall-Russian.exe")),"R10 120-char removal restores stock, preserves supplemental files, cleans owned reserve and warns");
 A(H(P(supp,"Yakuza3.exe"))==H(P(stock,"Yakuza3.exe"))&&File.ReadAllText(P(supp,"unrelated.txt"))=="untouched","120-char EXE and unrelated file preserved");
 var g=Fixture(parent,stock,"NormalMigration97",97);Child(old,g,"install","none",0);var b=(string)Call(r9,"FindBackup",g);
 var extra=P(g,"data/minigame/karaoke_en_o.par");File.WriteAllText(extra,"foreign archive after 1.1");var state=State(g);int count=Directory.GetDirectories(b).Length;
 A(Block(()=>Call(r9,"Maintain",g,b,false,false),"karaoke_en_o.par")&&Same(g,state)&&Directory.GetDirectories(b).Length==count,"R10 new path collision blocked before mutation");
 File.Move(extra,P(parent,"R10-foreign-sentinel.txt"));var mail=P(g,"data/scenario_en/mail.bin");var bytes=File.ReadAllBytes(mail);File.WriteAllText(mail,"foreign changed resource");state=State(g);
 A(Block(()=>Call(r9,"Maintain",g,b,false,false),"mail.bin")&&Block(()=>Call(r9,"RemoveAndCleanup",g,b,false),"mail.bin")&&Same(g,state)&&Directory.GetDirectories(b).Length==count,"R10 rejects exact recorded unknown resource on repair/removal without mutation");
 File.WriteAllBytes(mail,bytes);Call(r9,"Maintain",g,b,false,false);A(Current(g,true),"normal 1.1 -> 1.2 migration 97 exact 22");
 var warning=(string)Call(r9,"RemoveAndCleanup",g,b,false);AssertRemoved(g,b,stock,warning,"R10 normal migration");
 Console.WriteLine("PASS TOTAL: "+n);
 }
}
