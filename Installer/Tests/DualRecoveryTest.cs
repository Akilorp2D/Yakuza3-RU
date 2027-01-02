using System;using System.Linq;using System.IO;using System.Reflection;using System.Collections.Generic;using System.Diagnostics;using System.Security.Cryptography;using System.Web.Script.Serialization;
class DualRecoveryTest{
 static int n;
 static void A(bool v,string label){if(!v)throw new Exception(label);Console.WriteLine("PASS: "+label);n++;}
 static object C(Type t,string method,params object[] a){try{return t.GetMethod(method,BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,a);}catch(TargetInvocationException ex){throw ex.InnerException;}}
 static string H(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static string P(string a,string b){return Path.Combine(a,b.Replace('/',Path.DirectorySeparatorChar));}
 static Dictionary<string,object>[] Targets(string path){return ((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(path))["targets"]).Cast<Dictionary<string,object>>().ToArray();}
 static bool State(string g,Dictionary<string,object>[] m,bool stock=false){return m.All(t=>H(P(g,(string)t["path"]))==(string)t[stock?"stock":"translated"]);}
 static void CopyFixture(string stock,string g,Dictionary<string,object>[] m){
  if(Directory.Exists(g))throw new Exception("Test directory already exists");
  Directory.CreateDirectory(g);File.Copy(P(stock,"Yakuza3.exe"),P(g,"Yakuza3.exe"));
  foreach(var t in m.Where(t=>t["stock"]!=null)){string path=(string)t["path"],f=P(g,path);Directory.CreateDirectory(Path.GetDirectoryName(f));File.Copy(P(stock,path),f);}
 }
 static string Backup(Type t,string g){var res=new object[]{g,null};C(t,"Inspect",res);return (string)res[1];}
 static string Q(string s){return "\""+s+"\"";}
 static void Child(string exe,string g,bool pol,string after){
  using(var p=Process.Start(new ProcessStartInfo(Assembly.GetExecutingAssembly().Location,String.Join(" ",new[]{"--child",exe,g,pol?"polivanov":"recommended",after}.Select(Q))){UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true})){
   string output=p.StandardOutput.ReadToEnd(),err=p.StandardError.ReadToEnd();p.WaitForExit();Console.Write(output);Console.Write(err);A(p.ExitCode==77,"process interrupted after exact changed resource");
  }
 }
 static void Main(string[] a){
  Console.OutputEncoding=System.Text.Encoding.UTF8;
  if(a[0]=="--child"){
   var t=Assembly.LoadFrom(a[1]).GetType("Setup");C(t,"SelectEdition",a[3]=="polivanov");string b=Backup(t,a[2]);
   t.GetField("log",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,new Action<string>(s=>{if(s=="Установлен: "+a[4]){Console.WriteLine("INJECTED: "+s);Console.Out.Flush();Environment.Exit(77);}}));C(t,"Maintain",a[2],b,false,false);throw new Exception("injection missed");
  }
  var setup=a[0];var t1=Assembly.LoadFrom(setup).GetType("Setup");var un=Assembly.LoadFrom(a[1]).GetType("Setup");var rec=Targets(a[2]);var pol=Targets(a[3]);var g=a[5];CopyFixture(a[4],g,rec);
  var first=pol.First(x=>(string)x["translated"]!=(string)rec.Single(y=>(string)y["path"]==(string)x["path"])["translated"]);
  string changed=(string)first["path"];
  C(t1,"SelectEdition",true);C(t1,"Install",g,false);A(State(g,pol),"fresh Polivanov install all targets");var b1=Backup(t1,g);var identity=H(P(b1,"manifest.json"));
  Child(setup,g,false,changed);A(!State(g,pol)&&!State(g,rec),"partial reverse edition switch detected");
  C(t1,"SelectEdition",true);C(t1,"RecoverPending",g,false);A(State(g,pol),"recover recommended transaction while Polivanov selected");A(H(P(b1,"manifest.json"))==identity,"original manifest unchanged by recovery");
  C(t1,"SelectEdition",false);C(t1,"Maintain",g,b1,false,false);A(State(g,rec),"complete switch to recommended");
  Child(setup,g,true,changed);A(!State(g,pol)&&!State(g,rec),"partial alternate edition switch detected");
  C(t1,"SelectEdition",false);C(t1,"RecoverPending",g,false);A(State(g,rec),"recover Polivanov transaction while recommended selected");
  C(t1,"SelectEdition",true);C(t1,"Maintain",g,b1,false,false);A(State(g,pol),"complete alternate switch after recovery");
  string warn=(string)C(un,"RemoveAndCleanup",g,b1,false);A(warn==null&&State(g,rec,true)&&!Directory.Exists(b1),"uninstall after both interrupted transitions");
  Console.WriteLine("DUAL RECOVERY PASS TOTAL: "+n);
 }
}
