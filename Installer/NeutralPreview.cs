using System;using System.Drawing;using System.Reflection;using System.Windows.Forms;using System.IO;
public static class NeutralPreview{
 static object Field(Type t,Form f,string n){return t.GetField(n,BindingFlags.Instance|BindingFlags.NonPublic).GetValue(f);}
 static void Shot(Form f,string p){Application.DoEvents();using(var b=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(b,new Rectangle(Point.Empty,f.Size));b.Save(p);}}
 [STAThread] public static void Main(string[] a){
 Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);var asm=Assembly.LoadFrom(a[0]);var t=asm.GetType("Setup").GetNestedType("InstallerForm",BindingFlags.NonPublic);var constructor=t.GetConstructor(new[]{typeof(bool),typeof(string),typeof(string)});var show=t.GetMethod("ShowPage",BindingFlags.Instance|BindingFlags.NonPublic);Directory.CreateDirectory(a[1]);
 foreach(bool u in new[]{false,true})using(var f=(Form)constructor.Invoke(new object[]{u,"",null})){
 f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-16000,-16000);f.ShowInTaskbar=false;f.Show();Application.DoEvents();
 foreach(int n in new[]{0,1,2,3,4,5}){
 if(n==1){t.GetField("maintenance",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(f,true);t.GetField("maintenanceStatus",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(f,"INSTALLED");}
 if(n==5)t.GetField("succeeded",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(f,true);
 show.Invoke(f,new object[]{n});Application.DoEvents();
 if(n==4){var progress=Field(t,f,"progress");progress.GetType().GetProperty("Value").SetValue(progress,28,null);((Label)Field(t,f,"progressText")).Text=u?"Восстановление оригиналов…":"Установка русификатора…";}
 Shot(f,Path.Combine(a[1],(u?"uninstall":"install")+"-"+n+".png"));}
 f.Close();}
 Console.WriteLine("PASS: 12 pages rendered with simulated progress.");
 }
}