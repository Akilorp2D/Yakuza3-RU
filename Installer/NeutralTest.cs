using System;using System.IO;using System.Linq;using System.Reflection;using System.Security.Cryptography;using System.Collections.Generic;using System.Web.Script.Serialization;using System.IO.Compression;
public static class NeutralTest{
 static int n;
 static void Assert(bool b,string msg){if(!b)throw new Exception(msg);Console.WriteLine("PASS: "+msg);n++;}
 static string Hash(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static string P(string root,string relative){return Path.Combine(root,relative.Replace('/',Path.DirectorySeparatorChar));}
 static object Invoke(Type t,string n,params object[] a){try{return t.GetMethod(n,BindingFlags.Static|BindingFlags.Public).Invoke(null,a);}catch(TargetInvocationException e){throw e.InnerException;}}
 static string Inspect(Type t,string g,out string backup){object[] a={g,null};var s=(string)Invoke(t,"Inspect",a);backup=(string)a[1];return s;}
 static Dictionary<string,object>[] Targets(string p){var m=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(p));return ((System.Collections.ArrayList)m["targets"]).Cast<Dictionary<string,object>>().ToArray();}
 static bool Match(string g,Dictionary<string,object>[] ts,string field){return ts.All(x=>String.Equals(Hash(P(g,(string)x["path"])),(string)x[field],StringComparison.OrdinalIgnoreCase));}
 public static void Main(string[] a){
 var asm=Assembly.LoadFrom(a[0]);var t=asm.GetType("Setup");string g=Path.GetFullPath(a[1]);string output=a[2];
 if(Path.GetFileName(g)!="Fixture"||!File.Exists(P(g,"unrelated-test.txt"))||File.ReadAllText(P(g,"unrelated-test.txt"))!="untouched")throw new Exception("Test fixture required");
 var targets=Targets(a[3]);var old=Targets(a[4]);string b;
 Assert(targets.Length==21&&old.Length==21,"21 release targets");
 Assert(targets.Where(x=>(string)x["path"]!="dinput8.dll"&&(string)x["path"]!="Yakuza3RU.ini").All(x=>old.Any(y=>Equals(x["path"],y["path"])&&Equals(x["translated"],y["translated"])&&Equals(x["stock"],y["stock"]))),"19 game resources unchanged");
 Assert(Inspect(t,g,out b)=="CLEAN","Clean fixture");
 var legacy=Directory.GetDirectories(P(g,"Yui-Russian-Backup")).Single(x=>Directory.GetDirectories(x,"maintenance-*").Any(d=>Directory.Exists(P(d,"stage"))));
 var tx=Directory.GetDirectories(legacy,"maintenance-*").Single(d=>Directory.Exists(P(d,"stage")));
 foreach(var x in old){string p=(string)x["path"];var dst=P(g,p);Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(P(tx,"stage/"+p),dst,true);}
 File.WriteAllText(P(legacy,"state.txt"),"INSTALLED");File.WriteAllText(P(g,"YuiRuntime.log"),"previous diagnostic log");
 var priorIni=Hash(P(g,"YuiRuntime.ini"));var priorLog=Hash(P(g,"YuiRuntime.log"));var original=Hash(P(legacy,"original/"+(string)old[0]["path"]));string exeHash=Hash(P(g,"Yakuza3.exe"));
 Assert(Inspect(t,g,out b)=="LEGACY"&&b==legacy,"Prior release recognized");
 Invoke(t,"Maintain",g,b,false,false);
 Assert(Inspect(t,g,out b)=="INSTALLED"&&b==legacy,"Old release upgraded and verified");
 Assert(Match(g,targets,"translated"),"All new resource hashes correct");
 Assert(!File.Exists(P(g,"YuiRuntime.ini"))&&!File.Exists(P(g,"YuiRuntime.log"))&&File.Exists(P(g,"Yakuza3RU.ini")),"No old runtime names in game root");
 Assert(Directory.GetDirectories(legacy,"maintenance-*").Any(d=>Hash(P(d,"before/previous-settings.ini"))==priorIni&&Hash(P(d,"before/previous-runtime.log"))==priorLog),"Legacy config and diagnostic log preserved");
 Assert(Hash(P(legacy,"original/"+(string)old[0]["path"]))==original,"Pristine original unchanged");
 Assert(File.Exists(P(g,"Uninstall-Russian.exe"))&&File.Exists(P(legacy,"Yakuza3_RU_Uninstall.exe")),"Neutral uninstall executable created");
 File.WriteAllText(P(g,"Yakuza3RU.log"),"new diagnostic log");
 Invoke(t,"Maintain",g,b,true,false);
 Assert(Inspect(t,g,out b)=="CLEAN"&&Match(g,targets,"stock"),"Removal restores all original resources");
 Assert(!File.Exists(P(g,"Yakuza3RU.log"))&&!File.Exists(P(g,"Uninstall-Russian.exe")),"New runtime log and root uninstaller removed");
 Assert(Hash(P(g,"Yakuza3.exe"))==exeHash&&File.ReadAllText(P(g,"unrelated-test.txt"))=="untouched","EXE and unrelated fixture unchanged");
 Invoke(t,"Install",g,false);
 Assert(Inspect(t,g,out b)=="INSTALLED"&&Directory.GetParent(b).Name=="Yakuza3-RU-Backup","Fresh install uses neutral backup folder");
 Assert(Match(g,targets,"translated")&&File.Exists(P(g,"Yakuza3RU.ini"))&&File.Exists(P(b,"Yakuza3_RU_Uninstall.exe")),"Fresh release exact hashes and names");
 Invoke(t,"Maintain",g,b,true,false);
 Assert(Inspect(t,g,out b)=="CLEAN"&&Match(g,targets,"stock"),"Fresh release uninstalls cleanly");
 File.WriteAllText(P(output,"QA-PASS.txt"),"PASS: "+n+" checks");Console.WriteLine("PASS TOTAL: "+n);
 }
}