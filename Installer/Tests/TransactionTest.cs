using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using System.Diagnostics;
using Microsoft.Win32;

public static class TransactionTest {
 static int n;
 static void Assert(bool b,string text){if(!b)throw new Exception(text);Console.WriteLine("PASS: "+text);n++;}
 static string P(string g,string x){return Path.Combine(g,x.Replace('/',Path.DirectorySeparatorChar));}
 static string H(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static object Call(Type t,string n,params object[] a){try{return t.GetMethod(n,BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,a);}catch(TargetInvocationException e){throw e.InnerException;}}
 static string Inspect(Type t,string g,out string b){object[] a={g,null};string s=(string)Call(t,"Inspect",a);b=(string)a[1];return s;}
 static Dictionary<string,object>[] Targets(string p){return ((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(p))["targets"]).Cast<Dictionary<string,object>>().ToArray();}
 static bool Match(string g,Dictionary<string,object>[] ts,string field){return ts.All(x=>String.Equals(H(P(g,(string)x["path"])),(string)x[field],StringComparison.OrdinalIgnoreCase));}
 static void Copy(string a,string b){Directory.CreateDirectory(Path.GetDirectoryName(b));File.Copy(a,b);}
 static void SetLog(Type t,Action<string> action){t.GetField("log",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,action);}
 static Type Open(string exe,string reg) {
  if(!reg.StartsWith(@"Software\Yakuza3RU-Installer-QA\",StringComparison.Ordinal))throw new Exception("Test registry namespace required");
  var t=Assembly.LoadFrom(exe).GetType("Setup");
  t.GetField("RegistryKey",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,reg+@"\Current");
  t.GetField("LegacyRegistryKey",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,reg+@"\Legacy");
  if((string)t.GetField("RegistryKey",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null)!=reg+@"\Current")throw new Exception("Registry test redirect failed");
  return t;
 }
 static string RegFingerprint(string reg){
  var rows=new List<string>();
  foreach(var role in new[]{"Current","Legacy"}){
   using(var k=Registry.CurrentUser.OpenSubKey(reg+@"\"+role)){
    rows.Add(role+":"+(k==null?"absent":"present"));
    if(k!=null)foreach(var name in k.GetValueNames().OrderBy(x=>x,StringComparer.OrdinalIgnoreCase)){
     var value=k.GetValue(name,null,RegistryValueOptions.DoNotExpandEnvironmentNames);
     rows.Add(new JavaScriptSerializer().Serialize(new object[]{role,name,k.GetValueKind(name).ToString(),value}));
    }
   }
  }
  return new JavaScriptSerializer().Serialize(rows);
 }
 static Dictionary<string,string> Tree(string dir){return Directory.GetFiles(dir,"*",SearchOption.AllDirectories).ToDictionary(x=>x,x=>H(x));}
 static bool SameTree(string dir,Dictionary<string,string> saved){var now=Tree(dir);return now.Count==saved.Count&&saved.All(x=>now.ContainsKey(x.Key)&&now[x.Key]==x.Value);}
 static void RestoreJournal(string file,byte[] journal,string seal,byte[] digest){File.WriteAllBytes(file,journal);File.WriteAllBytes(seal,digest);}
 static bool RefusedSealed(Type t,string g,string reg,string pending,Dictionary<string,object>[] ts,string backUn){
  var files=Snapshot(g,ts);var backup=H(backUn);var registry=RegFingerprint(reg);var tree=Tree(pending);
  bool rejected=false;try{Call(t,"RecoverPending",g,true);}catch(InvalidOperationException e){rejected=e.Message.Contains("Невозможно подтвердить полный план операции");}
  return rejected&&Same(g,files)&&H(backUn)==backup&&RegFingerprint(reg)==registry&&SameTree(pending,tree);
 }
 static bool ExistsReg(string reg){using(var k=Registry.CurrentUser.OpenSubKey(reg+@"\Current"))return k!=null;}
 static string RegString(string reg,string name){using(var k=Registry.CurrentUser.OpenSubKey(reg+@"\Current"))return k==null?null:k.GetValue(name) as string;}
 static bool Fault(Type t,string name,Action operation){
  bool hit=false,blocked=false;
  SetLog(t,delegate(string s){if(!hit&&s==name){hit=true;throw new IOException("injected fixture failure");}});
  try{operation();}catch(InvalidOperationException){blocked=true;}finally{SetLog(t,delegate{});}
  return hit&&blocked;
 }
 static Dictionary<string,string> Snapshot(string g,Dictionary<string,object>[] ts){return ts.Select(x=>(string)x["path"]).Concat(new[]{"Uninstall-Russian.exe","Yakuza3.exe","unrelated-test.txt"}).ToDictionary(x=>x,x=>H(P(g,x)));}
 static bool Same(string g,Dictionary<string,string> s){return s.All(x=>H(P(g,x.Key))==x.Value);}
 static void Main(string[] a){
  if(a[0]=="crash"){
   var t=Open(a[1],a[4]);
   SetLog(t,delegate(string s){if(s=="Регистрация проверена.")Environment.Exit(73);});
   Call(t,"Maintain",a[2],a[3],true,true);Environment.Exit(74);
  }
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location)+" manifest_sha256="+H(a[2])+" run="+Guid.NewGuid().ToString("N"));
  var g=Path.GetFullPath(a[1]);if(Path.GetFileName(g)!="Fixture"||Directory.Exists(g))throw new Exception("new isolated fixture required");
  string reg=@"Software\Yakuza3RU-Installer-QA\"+Guid.NewGuid().ToString("N");var tp=Open(a[0],reg);var ts=Targets(a[2]);var stock=a[3];
  Directory.CreateDirectory(g);Copy(P(stock,"Yakuza3.exe"),P(g,"Yakuza3.exe"));File.WriteAllText(P(g,"unrelated-test.txt"),"untouched");
  foreach(var x in ts.Where(x=>x["stock"]!=null))Copy(P(stock,(string)x["path"]),P(g,(string)x["path"]));
  var clean=Snapshot(g,ts);string b=null;
  try{
   long need=(long)Call(tp,"RequiredSpace",1000L,2000L,3000L);
   Assert(need==1000L+2000L+3000L+64L*1024*1024,"peak calculation includes all snapshots, staging and temporary replacement");
   byte[] un;using(var st=tp.Assembly.GetManifestResourceStream("uninstaller.exe"))using(var ms=new MemoryStream()){st.CopyTo(ms);un=ms.ToArray();}
   var hypothetical=P(g,"Yakuza3-RU-Backup/1.0-plan-only");
   var plan=Call(tp,"Plan",g,hypothetical,true,false,false,un);
   var planNeed=(long)Call(tp,"PlanSpace",plan,(long)un.Length);
   long running=0,peak=0,stockSum=0,stageSum=0;
   foreach(var target in ts){
     var path=P(g,(string)target["path"]);long old=File.Exists(path)?new FileInfo(path).Length:0;
     long next=Convert.ToInt64(target["size"]);stockSum+=old;stageSum+=next;
     peak=Math.Max(peak,running+next);running+=next-old;
   }
   for(int i=0;i<2;i++){peak=Math.Max(peak,running+un.Length);running+=un.Length;}
   var independent=stockSum+stageSum+un.Length+peak+64L*1024*1024;
   Assert(planNeed==independent&&peak>ts.Max(x=>Convert.ToInt64(x["size"])),"real manifest accumulated growth included in preflight");
   Console.WriteLine("SPACE required="+planNeed+" peak="+peak+" originals="+stockSum+" stage="+(stageSum+un.Length));
   var beforeArr=new long[]{50,100,0};var afterArr=new long[]{100,0,200};
   Assert((long)Call(tp,"PeakTransient",beforeArr,afterArr)==150,"missing-file growth and deletions included in peak");

   bool noSpace=false;try{Call(tp,"NeedSpace",g,new DriveInfo(Path.GetPathRoot(g)).AvailableFreeSpace+1024L*1024*1024);}catch(InvalidOperationException){noSpace=true;}
   Assert(noSpace&&Same(g,clean),"insufficient space rejected without file changes");
   Assert(Fault(tp,"Регистрация проверена.",()=>Call(tp,"Install",g,true)),"failure after fresh installation registration reproduced");
   Assert(Same(g,clean)&&!ExistsReg(reg)&&Inspect(tp,g,out b)=="CLEAN","fresh install rollback restores all files and removes registration");
   Call(tp,"Install",g,true);Assert(Match(g,ts,"translated")&&Inspect(tp,g,out b)=="INSTALLED"&&ExistsReg(reg),"clean install after rollback works");
   var back=b;var rootUn=P(g,"Uninstall-Russian.exe");var backUn=P(b,"Yakuza3_RU_Uninstall.exe");
   File.Copy(a[4],rootUn,true);File.Copy(a[4],backUn,true);
   var prevUn=H(backUn);
   var ini=P(g,"Yakuza3RU.ini");File.WriteAllText(ini,"; customized\n[Features]\nHUD=0\nName=1\nButtons=0\n");var custom=H(ini);
   var small=ts.Where(x=>x["stock"]!=null).OrderBy(x=>Convert.ToInt64(x["size"])).First();
   File.WriteAllText(P(g,(string)small["path"]),"damaged fixture");
   using(var k=Registry.CurrentUser.OpenSubKey(reg+@"\Current",true)){k.SetValue("DisplayVersion","prior-version");k.SetValue("TestNumber",42,RegistryValueKind.DWord);}
   var before=Snapshot(g,ts);var beforeReg=RegFingerprint(reg);
   Assert(Fault(tp,"Регистрация проверена.",()=>Call(tp,"Maintain",g,back,false,true)),"failure after repair registration reproduced");
   using(var k=Registry.CurrentUser.OpenSubKey(reg+@"\Current"))Assert(k!=null&&k.GetValueKind("TestNumber")==RegistryValueKind.DWord&&(int)k.GetValue("TestNumber")==42&&RegString(reg,"DisplayVersion")=="prior-version","repair rollback restores exact registry values and types");
   Assert(Same(g,before)&&H(backUn)==prevUn&&Inspect(tp,g,out b)=="DAMAGED","repair rollback restores old uninstallers, damaged data and customized INI");
   // Simulate abrupt process exit after applying a removal, after registry modification but before commit.
   string exe=Assembly.GetExecutingAssembly().Location;
   var psi=new ProcessStartInfo(exe,"crash \""+a[0]+"\" \""+g+"\" \""+back+"\" \""+reg+"\""){UseShellExecute=false,CreateNoWindow=true};
   using(var child=Process.Start(psi)){child.WaitForExit();Assert(child.ExitCode==73,"abrupt exit after removal registration, before commit");}
   bool blocked=false;try{Inspect(tp,g,out b);}catch(InvalidOperationException){blocked=true;}
   Assert(blocked&&Match(g,ts,"stock")&&!ExistsReg(reg),"interrupted transaction detected: new operations blocked");
   var pending=Directory.GetDirectories(back,"maintenance-*").Single(x=>File.ReadAllText(P(x,"state.txt")).Trim()=="APPLYING");
   var journal=P(pending,"journal.json");var originalJournal=File.ReadAllBytes(journal);
   var seal=P(pending,"journal.sha256");var originalSeal=File.ReadAllBytes(seal);
   Assert(File.ReadAllText(seal)==H(journal),"persisted complete journal has independent SHA-256 seal");
   var afterCrash=Snapshot(g,ts);var afterCrashUn=H(backUn);
   var parser=new JavaScriptSerializer();
   var j=parser.Deserialize<Dictionary<string,object>>(File.ReadAllText(journal));
   var entries=(System.Collections.ArrayList)j["files"];
   var rootEntry=entries.Cast<Dictionary<string,object>>().Single(x=>(string)x["path"]=="Uninstall-Russian.exe");
   entries.Remove(rootEntry);
   File.WriteAllText(journal,parser.Serialize(j));
   Assert(RefusedSealed(tp,g,reg,pending,ts,backUn),"missing root uninstaller entry rejected before any rollback write");
   RestoreJournal(journal,originalJournal,seal,originalSeal);
   j=parser.Deserialize<Dictionary<string,object>>(File.ReadAllText(journal));
   var registryEntries=(System.Collections.ArrayList)j["registry"];
   Assert(registryEntries.Count>0,"removal plan actually contains registration");
   registryEntries.Clear();
   File.WriteAllText(journal,parser.Serialize(j));
   Assert(RefusedSealed(tp,g,reg,pending,ts,backUn),"missing registry entry rejected before any rollback write");
   RestoreJournal(journal,originalJournal,seal,originalSeal);
   File.Delete(seal);
   Assert(RefusedSealed(tp,g,reg,pending,ts,backUn),"missing seal rejected before any rollback write");
   RestoreJournal(journal,originalJournal,seal,originalSeal);
   File.WriteAllText(seal,new string('0',64));
   Assert(RefusedSealed(tp,g,reg,pending,ts,backUn),"mismatched seal rejected before any rollback write");
   RestoreJournal(journal,originalJournal,seal,originalSeal);
   // Deliberately reseal this test fixture only, to exercise existing semantic checks
   // independently of the new corruption check. This is not a security guarantee
   // against a local party able to rewrite both files.
   j=parser.Deserialize<Dictionary<string,object>>(File.ReadAllText(journal));
   j["backupName"]="incorrect-backup";
   File.WriteAllText(journal,parser.Serialize(j));File.WriteAllText(seal,H(journal));
   bool refused=false;try{Call(tp,"RecoverPending",g,true);}catch(InvalidOperationException e){refused=e.Message.Contains("Журнал не относится");}
   Assert(refused&&Same(g,afterCrash)&&H(backUn)==afterCrashUn&&!ExistsReg(reg),"wrong journal identity refused before any write");
   RestoreJournal(journal,originalJournal,seal,originalSeal);
   j=parser.Deserialize<Dictionary<string,object>>(File.ReadAllText(journal));
   var regEntry=(Dictionary<string,object>)((System.Collections.ArrayList)j["registry"])[0];
   var regBefore=(Dictionary<string,object>)regEntry["before"];
   var rv=(Dictionary<string,object>)((System.Collections.ArrayList)regBefore["values"])[0];
   rv["kind"]="UnknownKind";
   File.WriteAllText(journal,parser.Serialize(j));File.WriteAllText(seal,H(journal));
   refused=false;try{Call(tp,"RecoverPending",g,true);}catch(ArgumentException){refused=true;}
   Assert(refused&&Same(g,afterCrash)&&H(backUn)==afterCrashUn&&!ExistsReg(reg),"unreadable registry value refused before any write");
   RestoreJournal(journal,originalJournal,seal,originalSeal);
   var damagedSnap=P(pending,"before/game/"+(string)small["path"]);
   var snapBytes=File.ReadAllBytes(damagedSnap);File.WriteAllText(damagedSnap,"corrupt snapshot");
   refused=false;try{Call(tp,"RecoverPending",g,true);}catch(InvalidOperationException e){refused=e.Message.Contains("Повреждён снимок");}
   Assert(refused&&Same(g,afterCrash)&&H(backUn)==afterCrashUn&&!ExistsReg(reg),"corrupt snapshot refused before any write");
   File.WriteAllBytes(damagedSnap,snapBytes);
   var external=P(g,(string)small["path"]);var oldBytes=File.ReadAllBytes(external);File.WriteAllText(external,"external change");
   var externalState=Snapshot(g,ts);
   refused=false;try{Call(tp,"RecoverPending",g,true);}catch(InvalidOperationException e){refused=e.Message.Contains("Файл изменён извне");}
   Assert(refused&&Same(g,externalState)&&!ExistsReg(reg),"external file change refused before rollback");
   File.WriteAllBytes(external,oldBytes);
   Call(tp,"RecoverPending",g,true);
   Assert(Same(g,before)&&H(backUn)==prevUn&&Inspect(tp,g,out b)=="DAMAGED","restart recovery restores previous file state and uninstallers");
   Assert(RegString(reg,"DisplayVersion")=="prior-version"&&H(ini)==custom&&RegFingerprint(reg)==beforeReg,"restart recovery restores all registry values/types and user settings");
   // Legitimately absent optional objects must not cause a false refusal.
   File.Delete(rootUn);Registry.CurrentUser.DeleteSubKey(reg+@"\Current",false);
   var absentBefore=Snapshot(g,ts);var absentReg=RegFingerprint(reg);
   using(var child=Process.Start(psi)){child.WaitForExit();Assert(child.ExitCode==73,"abrupt removal with optional objects already absent");}
   pending=Directory.GetDirectories(back,"maintenance-*").Single(x=>File.ReadAllText(P(x,"state.txt")).Trim()=="APPLYING");
   j=parser.Deserialize<Dictionary<string,object>>(File.ReadAllText(P(pending,"journal.json")));
   Assert(!((System.Collections.ArrayList)j["files"]).Cast<Dictionary<string,object>>().Any(x=>(string)x["path"]=="Uninstall-Russian.exe")&&((System.Collections.ArrayList)j["registry"]).Count==0,"sealed plan correctly omits genuinely absent optional objects");
   Call(tp,"RecoverPending",g,true);
   Assert(Same(g,absentBefore)&&H(backUn)==prevUn&&RegFingerprint(reg)==absentReg,"recovery preserves genuine absence and restores all other files");
   // Prove both the exact stock files and user settings survive a final removal.
   Call(tp,"Maintain",g,back,true,true);
   Assert(Match(g,ts,"stock")&&!ExistsReg(reg)&&!File.Exists(rootUn)&&Inspect(tp,g,out b)=="CLEAN","final removal restores stock and clears own registration");
   Assert(Directory.GetFiles(back,"Yakuza3RU.ini",SearchOption.AllDirectories).Any(x=>H(x)==custom),"custom settings stored byte-for-byte in rollback snapshots");
   Assert(H(P(g,"Yakuza3.exe"))==clean["Yakuza3.exe"]&&H(P(g,"unrelated-test.txt"))==clean["unrelated-test.txt"],"game executable and unrelated file preserved");
   Console.WriteLine("PASS TOTAL: "+n);
  }finally{Registry.CurrentUser.DeleteSubKeyTree(reg,false);}
 }
}