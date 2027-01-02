using System;using System.Linq;using System.IO;using System.Reflection;using System.Collections.Generic;using System.Diagnostics;using System.Security.Cryptography;using System.Web.Script.Serialization;
class DualRevisionMigrationTest{
 static int n;
 static void A(bool v,string label){if(!v)throw new Exception(label);Console.WriteLine("PASS: "+label);n++;}
 static object C(Type t,string method,params object[] a){try{return t.GetMethod(method,BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,a);}catch(TargetInvocationException ex){throw ex.InnerException;}}
 static string H(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static string P(string a,string b){return Path.Combine(a,b.Replace('/',Path.DirectorySeparatorChar));}
 static Dictionary<string,object>[] Targets(string path){return ((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(path))["targets"]).Cast<Dictionary<string,object>>().ToArray();}
 static bool State(string g,Dictionary<string,object>[] m,bool stock=false){return m.All(t=>H(P(g,(string)t["path"]))==(string)t[stock?"stock":"translated"]);}
 static void CopyFixture(string stock,string g,Dictionary<string,object>[] m){
  if(Directory.Exists(g))throw new Exception("Test directory already exists");
  Directory.CreateDirectory(g);File.Copy(P(stock,"Yakuza3.exe"),P(g,"Yakuza3.exe"));File.WriteAllText(P(g,"unrelated.txt"),"untouched");
  foreach(var t in m.Where(t=>t["stock"]!=null)){string path=(string)t["path"],f=P(g,path);Directory.CreateDirectory(Path.GetDirectoryName(f));File.Copy(P(stock,path),f);}
 }
 static string Backup(Type t,string g){var res=new object[]{g,null};string state=(string)C(t,"Inspect",res);A(state!="CLEAN"&&res[1]!=null,"historical backup recognized ("+state+")");return (string)res[1];}
 static bool Block(Action a){try{a();return false;}catch(InvalidOperationException){return true;}}
 static string Q(string s){return "\""+s+"\"";}
 static void Child(string exe,string g,bool pol,string after){
  using(var p=Process.Start(new ProcessStartInfo(Assembly.GetExecutingAssembly().Location,String.Join(" ",new[]{"--child",exe,g,pol?"polivanov":"recommended",after}.Select(Q))){UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true})){
   string output=p.StandardOutput.ReadToEnd(),err=p.StandardError.ReadToEnd();p.WaitForExit();Console.Write(output);Console.Write(err);A(p.ExitCode==77,"historical R3 process interrupted after exact changed resource");
  }
 }
 static bool Originals(string b,Dictionary<string,object>[] m){return m.Where(t=>t["stock"]!=null).All(t=>H(P(b,"original/"+(string)t["path"]))==(string)t["stock"]);}
 static void Remove(Type un,string g,string b,string stock,Dictionary<string,object>[] rec){
  var warn=(string)C(un,"RemoveAndCleanup",g,b,false);A(warn==null&&State(g,rec,true)&&!Directory.Exists(b)&&!File.Exists(P(g,"Uninstall-Russian.exe")),"restored exact stock and removed all owned historical backups");
  A(H(P(g,"Yakuza3.exe"))==H(P(stock,"Yakuza3.exe"))&&File.ReadAllText(P(g,"unrelated.txt"))=="untouched","EXE and unrelated file unchanged");
 }
 static void Main(string[] a){
  Console.OutputEncoding=System.Text.Encoding.UTF8;
  if(a[0]=="--child"){
   var t=Assembly.LoadFrom(a[1]).GetType("Setup");C(t,"SelectEdition",a[3]=="polivanov");var res=new object[]{a[2],null};C(t,"Inspect",res);string b=(string)res[1];
   t.GetField("log",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,new Action<string>(s=>{if(s=="Установлен: "+a[4]){Console.WriteLine("INJECTED: "+s);Console.Out.Flush();Environment.Exit(77);}}));C(t,"Maintain",a[2],b,false,false);throw new Exception("injection missed");
  }
  var next=Assembly.LoadFrom(a[0]).GetType("Setup");var un=Assembly.LoadFrom(a[1]).GetType("Setup");var old=Assembly.LoadFile(Path.GetFullPath(a[2])).GetType("Setup");if(old.Assembly.Location==next.Assembly.Location)throw new Exception("Historical assembly alias");
  var rec=Targets(a[3]);var pol=Targets(a[4]);var oldrec=Targets(a[5]);var oldpol=Targets(a[6]);string stock=a[7],dir=a[8];
  bool prepared=a.Length==10&&a[9]=="--prepared-polivanov";
  foreach(bool wasPol in prepared?new[]{true}:new[]{false,true}){
   string g=P(dir,prepared?"game":wasPol?"r3-polivanov":"r3-recommended");
   if(prepared)A(State(g,oldpol),"prepared exact R3 Polivanov install");
   else {CopyFixture(stock,g,oldrec);C(old,"SelectEdition",wasPol);C(old,"Install",g,false);A(State(g,wasPol?oldpol:oldrec),"exact R3 fresh install "+(wasPol?"Polivanov":"recommended"));}
   C(next,"SelectEdition",false);string b=Backup(next,g),identity=H(P(b,"manifest.json"));
   A((bool)C(next,"InstalledPolivanov",g)==wasPol,"R3 edition correctly detected");
   if(wasPol&&!prepared){
    string changed=(string)oldpol.First(t=>(string)t["translated"]!=(string)oldrec.Single(y=>(string)y["path"]==(string)t["path"])["translated"])["path"];
    Child(a[2],g,false,changed);A(!State(g,oldpol),"historical interrupted switch changed fixture");
    C(next,"SelectEdition",false);C(next,"RecoverPending",g,false);A(State(g,oldpol),"new installer recovered historical R3 journal exactly");
   }
   // A tampered backup manifest must not be trusted even when all original resources are intact.
   var f=P(b,"manifest.json");var originalBytes=File.ReadAllBytes(f);File.AppendAllText(f," ");A(Block(()=>C(next,"Maintain",g,b,false,false)),"arbitrary historical manifest modification refused");File.WriteAllBytes(f,originalBytes);
   C(next,"SelectEdition",!wasPol);C(next,"Maintain",g,b,false,false);A(State(g,wasPol?rec:pol),"historical R3 -> revised other edition exact");
   A(H(f)==identity&&Originals(b,rec),"original manifest and all stock backups retained");
   C(next,"SelectEdition",wasPol);C(next,"Maintain",g,b,false,false);A(State(g,wasPol?pol:rec),"revised editions switch exactly");
   C(un,"SelectEdition",false);Remove(un,g,b,stock,rec);
  }
  Console.WriteLine("HISTORICAL R3 MIGRATION PASS TOTAL: "+n);
 }
}
