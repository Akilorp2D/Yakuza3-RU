using System;using System.IO;using System.Linq;using System.Reflection;using System.Security.Cryptography;using System.Collections.Generic;using System.Web.Script.Serialization;
public static class CompactTest {
 static int n;
 static void Assert(bool b,string text){if(!b)throw new Exception(text);Console.WriteLine("PASS: "+text);n++;}
 static string P(string g,string x){return Path.Combine(g,x.Replace('/',Path.DirectorySeparatorChar));}
 static string H(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static object Call(Type t,string n,params object[] a){try{return t.GetMethod(n,BindingFlags.Static|BindingFlags.Public).Invoke(null,a);}catch(TargetInvocationException e){throw e.InnerException;}}
 static string Inspect(Type t,string g,out string b){object[] a={g,null};string s=(string)Call(t,"Inspect",a);b=(string)a[1];return s;}
 static Dictionary<string,object>[] Targets(string p){return ((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(p))["targets"]).Cast<Dictionary<string,object>>().ToArray();}
 static bool Match(string g,Dictionary<string,object>[] ts,string field){return ts.All(x=>String.Equals(H(P(g,(string)x["path"])),(string)x[field],StringComparison.OrdinalIgnoreCase));}
 static void Copy(string a,string b){Directory.CreateDirectory(Path.GetDirectoryName(b));File.Copy(a,b);}
 static void Main(string[] a){
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location)+" manifest_sha256="+H(a[2])+" run="+Guid.NewGuid().ToString("N"));
  var g=Path.GetFullPath(a[1]);if(Path.GetFileName(g)!="Fixture"||Directory.Exists(g))throw new Exception("new isolated fixture required");
  var t=Assembly.LoadFrom(a[0]).GetType("Setup");var ts=Targets(a[2]);var stock=a[3];var exeFile=a[4];
  Directory.CreateDirectory(g);Copy(exeFile,P(g,"Yakuza3.exe"));File.WriteAllText(P(g,"unrelated-test.txt"),"untouched");
  foreach(var x in ts.Where(x=>x["stock"]!=null))Copy(P(stock,(string)x["path"]),P(g,(string)x["path"]));
  var exe=H(P(g,"Yakuza3.exe"));string b;
  Assert(Match(g,ts,"stock")&&Inspect(t,g,out b)=="CLEAN","exact clean fixture");
  string bad=(string)ts.First(x=>x["stock"]!=null)["path"];var badPath=P(g,bad);
  using(var f=new FileStream(badPath,FileMode.Open,FileAccess.ReadWrite)){int x=f.ReadByte();f.Position=0;f.WriteByte((byte)(x^1));}
  string changed=H(badPath);bool blocked=false;try{Call(t,"Check",g);}catch(InvalidOperationException){blocked=true;}
  Assert(blocked&&H(badPath)==changed,"wrong original rejected without changes");
  File.Copy(P(stock,bad),badPath,true);Assert(Match(g,ts,"stock"),"clean fixture repaired from original");
  Call(t,"Install",g,false);
  Assert(Inspect(t,g,out b)=="INSTALLED"&&Match(g,ts,"translated"),"clean compact installer: exact 21 resources");
  string backup=b;
  Assert(ts.Where(x=>x["stock"]!=null).All(x=>H(P(b,"original/"+(string)x["path"]))==(string)x["stock"]),"19 originals backed up exactly");
  Assert(File.Exists(P(g,"Uninstall-Russian.exe"))&&H(P(g,"Uninstall-Russian.exe"))==H(P(b,"Yakuza3_RU_Uninstall.exe")),"uninstaller links valid");
  // Foreign DLL supplied by another mod must survive both maintenance paths.
  var dll=P(g,"dinput8.dll");var ownBytes=File.ReadAllBytes(dll);
  File.WriteAllText(dll,"foreign mod test fixture");var foreign=H(dll);
  foreach(bool remove in new[]{false,true}){
    var before=ts.ToDictionary(x=>(string)x["path"],x=>H(P(g,(string)x["path"])));
    int transactions=Directory.GetDirectories(backup,"maintenance-*").Length;
    bool conflict=false;try{Call(t,"Maintain",g,backup,remove,false);}catch(InvalidOperationException e){conflict=e.Message.Contains("неизвестная dinput8.dll");}
    Assert(conflict&&H(dll)==foreign&&before.All(x=>H(P(g,x.Key))==x.Value)&&Directory.GetDirectories(backup,"maintenance-*").Length==transactions,"foreign DLL blocks "+(remove?"removal":"repair")+" before any write");
  }
  File.WriteAllBytes(dll,ownBytes);
  File.WriteAllText(badPath,"damaged fixture");var missing=(string)ts.Last()["path"];File.Delete(P(g,missing));
  Assert(Inspect(t,g,out b)=="DAMAGED"&&b==backup,"damage and missing resource detected");
  Call(t,"Maintain",g,b,false,false);
  Assert(Inspect(t,g,out b)=="INSTALLED"&&b==backup&&Match(g,ts,"translated"),"compact repair: exact 21 resources from backup");
  Assert(ts.Where(x=>x["stock"]!=null).All(x=>H(P(b,"original/"+(string)x["path"]))==(string)x["stock"]),"original backups unchanged after repair");
  var ini=P(g,"Yakuza3RU.ini");File.WriteAllText(ini,"; user settings\n[Features]\nHUD=0\nName=1\nButtons=0\n");
  var custom=H(ini);
  Call(t,"Maintain",g,b,false,false);
  Assert(H(ini)==custom&&Inspect(t,g,out b)=="INSTALLED"&&ts.Where(x=>(string)x["path"]!="Yakuza3RU.ini").All(x=>H(P(g,(string)x["path"]))==(string)x["translated"]),"repair preserves customized settings");
  for(int round=0;round<2;round++){
    var prior=Directory.GetDirectories(backup,"maintenance-*");
    Call(t,"Maintain",g,b,false,false);
    var tx=Directory.GetDirectories(backup,"maintenance-*").Except(prior).Single();
    Assert(!Directory.Exists(P(tx,"before"))||Directory.GetFiles(P(tx,"before"),"*",SearchOption.AllDirectories).Length==0,"no-op repair "+(round+1)+" creates no duplicate file snapshots");
    Assert(!Directory.Exists(P(tx,"stage"))||Directory.GetFiles(P(tx,"stage"),"*",SearchOption.AllDirectories).Length==0,"no-op repair "+(round+1)+" leaves no stage files");
  }
  Call(t,"Maintain",g,b,true,false);
  Assert(Inspect(t,g,out b)=="CLEAN"&&Match(g,ts,"stock"),"removal restores all 19 originals and removes 2 additions");
  Assert(!File.Exists(P(g,"Uninstall-Russian.exe")),"root uninstaller removed");
  Assert(Directory.GetFiles(backup,"Yakuza3RU.ini",SearchOption.AllDirectories).Any(x=>H(x)==custom),"custom settings preserved in backup on removal");
  Assert(exe==H(P(g,"Yakuza3.exe"))&&File.ReadAllText(P(g,"unrelated-test.txt"))=="untouched","game executable and unrelated file preserved");
  Console.WriteLine("PASS TOTAL: "+n);
 }
}
