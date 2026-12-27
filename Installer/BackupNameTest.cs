using System;using System.IO;using System.Linq;using System.Reflection;using System.Windows.Forms;using System.Drawing;using System.Collections.Generic;using System.Web.Script.Serialization;
public static class BackupNameTest{
 static int n;
 static void Assert(bool b,string msg){if(!b)throw new Exception(msg);Console.WriteLine("PASS: "+msg);n++;}
 static object Field(Type t,Form f,string name){return t.GetField(name,BindingFlags.Instance|BindingFlags.NonPublic).GetValue(f);}
 static void Shot(Form f,string p){Application.DoEvents();using(var bmp=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(bmp,new Rectangle(Point.Empty,f.Size));bmp.Save(p);}}
 static Form FormFor(Type t,string g){var ctor=t.GetConstructor(new[]{typeof(bool),typeof(string),typeof(string)});var f=(Form)ctor.Invoke(new object[]{false,g,null});f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-16000,-16000);f.ShowInTaskbar=false;f.Show();Application.DoEvents();return f;}
 static string P(string root,string relative){return Path.Combine(root,relative.Replace('/',Path.DirectorySeparatorChar));}
 [STAThread] public static void Main(string[] a){
  var asm=Assembly.LoadFrom(a[0]);var t=asm.GetType("Setup").GetNestedType("InstallerForm",BindingFlags.NonPublic);string g=Path.GetFullPath(a[1]);string output=a[2];
  if(Path.GetFileName(g)!="Fixture"||!File.Exists(P(g,"unrelated-test.txt"))||File.ReadAllText(P(g,"unrelated-test.txt"))!="untouched")throw new Exception("Test fixture required");
  Directory.CreateDirectory(output);Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  using(var f=FormFor(t,g)){Assert((int)Field(t,f,"page")==0,"Clean fixture starts at welcome");Shot(f,P(output,"clean-start.png"));f.Close();}
  var b=Directory.GetDirectories(P(g,"Yui-Russian-Backup")).Single(x=>Directory.GetDirectories(x,"maintenance-*").Any(d=>Directory.Exists(P(d,"stage"))));
  var tx=Directory.GetDirectories(b,"maintenance-*").Single(d=>Directory.Exists(P(d,"stage")));var m=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(P(b,"manifest.json")));
  var targets=((System.Collections.ArrayList)m["targets"]).Cast<Dictionary<string,object>>().ToArray();
  foreach(var x in targets){string p=(string)x["path"];var dst=P(g,p);Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(P(tx,"stage/"+p),dst,true);}
  File.WriteAllText(P(b,"state.txt"),"INSTALLED");
  using(var f=FormFor(t,g)){
   Assert((int)Field(t,f,"page")==1,"Installed fixture starts directly at maintenance choice");
   Assert((string)Field(t,f,"maintenanceStatus")=="INSTALLED","Installed hashes verified on startup");
   Assert(!((Button)Field(t,f,"back")).Visible,"No back button on first maintenance page");Shot(f,P(output,"installed-start.png"));
   ((RadioButton)Field(t,f,"removeChoice")).Checked=true;var go=t.GetMethod("GoNext",BindingFlags.Instance|BindingFlags.NonPublic);((System.Threading.Tasks.Task)go.Invoke(f,null)).GetAwaiter().GetResult();
   Assert((int)Field(t,f,"page")==3&&(bool)Field(t,f,"uninstall"),"Remove choice confirmation");Shot(f,P(output,"remove-confirm.png"));f.Close();
  }
  var setup=asm.GetType("Setup");var root=(string)setup.GetMethod("BackupBase",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{g});Assert(root==P(g,"Yakuza3-RU-Backup"),"New installations use new backup name");var previous=b;var moved=P(root,Path.GetFileName(b));if(!Path.GetFullPath(moved).StartsWith(g+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)||!Path.GetFullPath(previous).StartsWith(g+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)||Directory.Exists(moved))throw new Exception("Invalid fixture move");Directory.CreateDirectory(root);Directory.Move(previous,moved);b=moved;using(var f=FormFor(t,g)){Assert((int)Field(t,f,"page")==1&&(string)Field(t,f,"maintenanceStatus")=="INSTALLED","New backup recognized at startup");f.Close();}var last=(string)targets.Last()["path"];File.Delete(P(g,last));
  using(var f=FormFor(t,g)){Assert((int)Field(t,f,"page")==1&&(string)Field(t,f,"maintenanceStatus")=="DAMAGED","Missing file detected directly at startup");Shot(f,P(output,"damaged-start.png"));f.Close();}
  // Restore fixture to clean state without changing the actual installed game.
  foreach(var x in targets){string p=(string)x["path"];var dst=P(g,p);if(x["stock"]==null){if(File.Exists(dst))File.Delete(dst);}else File.Copy(P(b,"original/"+p),dst,true);}
  File.WriteAllText(P(b,"state.txt"),"RESTORED");Directory.Move(b,previous);
  using(var f=FormFor(t,g)){Assert((int)Field(t,f,"page")==0,"Restored fixture starts at welcome");f.Close();}
  File.WriteAllText(P(output,"PASS.txt"),"PASS: "+n+" checks");Console.WriteLine("PASS TOTAL: "+n);
 }
}