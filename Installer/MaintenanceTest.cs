using System;using System.IO;using System.Linq;using System.Reflection;using System.Security.Cryptography;using System.Collections.Generic;using System.Web.Script.Serialization;using System.Windows.Forms;using System.Drawing;using System.Threading;
public static class MaintenanceTest{
 static int passed=0;
 static void Assert(bool b,string msg){if(!b)throw new Exception(msg);Console.WriteLine("PASS: "+msg);passed++;}
 static string Hash(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static string P(string g,string f){return Path.Combine(g,f.Replace('/',Path.DirectorySeparatorChar));}
 static object Invoke(Type t,string n,params object[] a){try{return t.GetMethod(n,BindingFlags.Static|BindingFlags.Public).Invoke(null,a);}catch(TargetInvocationException e){throw e.InnerException;}}
 static string Inspect(Type t,string g,out string backup){object[] a={g,null};var s=(string)Invoke(t,"Inspect",a);backup=(string)a[1];return s;}
 static void Copy(string a,string b){Directory.CreateDirectory(Path.GetDirectoryName(b));File.Copy(a,b);}
 static void Shot(Form f,string p){Application.DoEvents();using(var bmp=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(bmp,new Rectangle(Point.Empty,f.Size));bmp.Save(p);}}
 [STAThread] public static void Main(string[] a){
  var asm=Assembly.LoadFrom(a[0]);var t=asm.GetType("Setup");var m=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[1]));
  var targets=((System.Collections.ArrayList)m["targets"]).Cast<Dictionary<string,object>>().ToArray();
  string actual=a[2],g=a[3],outdir=a[4],backup;
  if(String.Equals(Path.GetFullPath(g).TrimEnd(Path.DirectorySeparatorChar),Path.GetFullPath(actual).TrimEnd(Path.DirectorySeparatorChar),StringComparison.OrdinalIgnoreCase)||!String.Equals(Path.GetFileName(g),"Fixture",StringComparison.Ordinal))throw new Exception("Use a separate test Fixture directory");bool resume=Directory.Exists(g);if(resume&&(!File.Exists(P(g,"unrelated-test.txt"))||File.ReadAllText(P(g,"unrelated-test.txt"))!="untouched"))throw new Exception("This is not a QA fixture");
  Assert(Inspect(t,actual,out backup)=="INSTALLED","Read-only inspection of actual installed release");
  Directory.CreateDirectory(g);Directory.CreateDirectory(outdir);
  if(!resume)Copy(P(actual,"Yakuza3.exe"),P(g,"Yakuza3.exe"));string exeHash=Hash(P(g,"Yakuza3.exe"));
  if(!resume)foreach(var x in targets)if(x["stock"]!=null)Copy(P(backup,"original/"+(string)x["path"]),P(g,(string)x["path"]));
  File.WriteAllText(P(g,"unrelated-test.txt"),"untouched");
  string b;if(!resume){Assert(Inspect(t,g,out b)=="CLEAN"&&b==null,"Clean fixture detected");
  Invoke(t,"Install",g,false);}
  Assert(Inspect(t,g,out b)=="INSTALLED"&&b!=null,"Fresh installation detected");
  Assert(File.Exists(P(g,"Uninstall-Russian.exe"))&&Hash(P(g,"Uninstall-Russian.exe"))==Hash(P(b,"Yakuza3_Yui_Uninstall.exe")),"Two matching uninstaller entry points");
  Assert(targets.All(x=>Hash(P(g,(string)x["path"]))==(string)x["translated"]),"21 translated hashes after install");
  var originalHashes=targets.Where(x=>x["stock"]!=null).ToDictionary(x=>(string)x["path"],x=>Hash(P(b,"original/"+(string)x["path"])));
  Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  var type=t.GetNestedType("InstallerForm",BindingFlags.NonPublic);var constructor=type.GetConstructor(new[]{typeof(bool),typeof(string),typeof(string)});var page=type.GetField("page",BindingFlags.Instance|BindingFlags.NonPublic);var busy=type.GetField("busy",BindingFlags.Instance|BindingFlags.NonPublic);
  using(var f=(Form)constructor.Invoke(new object[]{false,g,null})){
     f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-16000,-16000);f.ShowInTaskbar=false;f.Show();Application.DoEvents();
     var next=(Button)type.GetField("next",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(f);
     next.PerformClick();Application.DoEvents();Assert((int)page.GetValue(f)==2,"Welcome to folder");
     var go=type.GetMethod("GoNext",BindingFlags.Instance|BindingFlags.NonPublic);
     var show=type.GetMethod("ShowPage",BindingFlags.Instance|BindingFlags.NonPublic);
     string checkedBackup;var inspected=Inspect(t,g,out checkedBackup);
     type.GetField("maintenanceStatus",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(f,inspected);
     type.GetField("maintenance",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(f,true);
     type.GetField("backupPath",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(f,checkedBackup);
     show.Invoke(f,new object[]{1});Application.DoEvents();Assert((int)page.GetValue(f)==1&&inspected=="INSTALLED","Verified installed state rendered in maintenance menu");
     Shot(f,Path.Combine(outdir,"maintenance-choice.png"));
     var remove=(RadioButton)type.GetField("removeChoice",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(f);remove.Checked=true;((System.Threading.Tasks.Task)go.Invoke(f,null)).GetAwaiter().GetResult();Application.DoEvents();Assert((int)page.GetValue(f)==3&&(bool)type.GetField("uninstall",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(f),"Remove choice opens confirmation");
     Shot(f,Path.Combine(outdir,"remove-confirm.png"));
     var back=(Button)type.GetField("back",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(f);back.PerformClick();Application.DoEvents();Assert((int)page.GetValue(f)==1,"Back returns to maintenance choice");
     ((System.Threading.Tasks.Task)go.Invoke(f,null)).GetAwaiter().GetResult();Application.DoEvents();Assert((int)page.GetValue(f)==3&&(bool)type.GetField("repair",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(f),"Repair choice opens confirmation");
     Shot(f,Path.Combine(outdir,"repair-confirm.png"));f.Close();
  }
  string corrupt=(string)targets.First(x=>x["stock"]!=null)["path"];File.WriteAllText(P(g,corrupt),"broken");string broken=Hash(P(g,corrupt));var missing=(string)targets.Last()["path"];File.Delete(P(g,missing));
  string b2;Assert(Inspect(t,g,out b2)=="DAMAGED"&&b2==b,"Corrupt and missing translation detected");
  Invoke(t,"Maintain",g,b,false,false);
  Assert(Inspect(t,g,out b2)=="INSTALLED"&&b2==b,"Repair retains original backup");
  Assert(targets.All(x=>Hash(P(g,(string)x["path"]))==(string)x["translated"]),"21 translated hashes after repair");
  Assert(Directory.GetDirectories(b,"maintenance-*").Any(d=>Hash(P(d,"before/"+corrupt))==broken),"Corrupt prior file preserved");
  Assert(originalHashes.All(x=>Hash(P(b,"original/"+x.Key))==x.Value),"Original backup hashes unchanged after repair");
  File.WriteAllText(P(g,corrupt),"broken again");string broken2=Hash(P(g,corrupt));
  Invoke(t,"Maintain",g,b,true,false);
  Assert(Inspect(t,g,out b2)=="CLEAN"&&b2==null,"Removal returns to clean state");
  Assert(targets.All(x=>Hash(P(g,(string)x["path"]))==(string)x["stock"]),"All original hashes restored; two additions removed");
  Assert(!File.Exists(P(g,"Uninstall-Russian.exe")),"Root uninstaller removed");
  Assert(Directory.GetDirectories(b,"maintenance-*").Any(d=>Hash(P(d,"before/"+corrupt))==broken2),"Pre-removal damaged file preserved");
  Assert(Hash(P(g,"Yakuza3.exe"))==exeHash&&File.ReadAllText(P(g,"unrelated-test.txt"))=="untouched","EXE and unrelated file unchanged");
  Assert(Inspect(t,actual,out b2)=="INSTALLED"&&b2==backup,"Actual game remains installed and untouched");
  File.WriteAllText(Path.Combine(outdir,"PASS.txt"),"PASS: "+passed+" assertions");Console.WriteLine("PASS TOTAL: "+passed);
 }
}