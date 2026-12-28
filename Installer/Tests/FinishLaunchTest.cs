using System;using System.Linq;using System.Reflection;using System.Windows.Forms;using System.Drawing;using System.Threading.Tasks;using System.IO;using System.Security.Cryptography;
public static class FinishLaunchTest {
 static int n,calls;
 static string H(string p){using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static void Assert(bool b,string text){if(!b)throw new Exception(text);Console.WriteLine("PASS: "+text);n++;}
 static FieldInfo F(Type t,string n){return t.GetField(n,BindingFlags.NonPublic|BindingFlags.Instance);}
 static Form Create(Type t,bool success,bool uninstall,bool repair){
  var f=(Form)Activator.CreateInstance(t,new object[]{false,"",null});
  F(t,"succeeded").SetValue(f,success); F(t,"uninstall").SetValue(f,uninstall);F(t,"repair").SetValue(f,repair);
  F(t,"launchGame").SetValue(f,(Action)delegate{System.Threading.Interlocked.Increment(ref calls);});
  t.GetMethod("ShowPage",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(f,new object[]{5});f.PerformLayout();
  return f;
 }
 static void Finish(Type t,Form f){((Task)t.GetMethod("GoNext",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(f,null)).GetAwaiter().GetResult();}
 [STAThread] public static void Main(string[] a){
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location)+" run="+Guid.NewGuid().ToString("N"));
  Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  var t=Assembly.LoadFrom(a[0]).GetType("Setup").GetNestedType("InstallerForm",BindingFlags.NonPublic);
  using(var f=Create(t,true,false,false)){
    var c=(CheckBox)F(t,"launchAfter").GetValue(f);var body=(Panel)F(t,"body").GetValue(f);var btn=(Button)F(t,"next").GetValue(f);
    Assert(c!=null&&!c.Checked&&c.Text=="Запустить игру","checkbox on success; off by default");
    Assert(btn.Text=="Завершить","finish label");
    body.PerformLayout();Assert(body.ClientRectangle.Contains(c.Bounds)&&c.Height>=40,"checkbox fully inside panel");
    Assert(body.Controls.OfType<Label>().All(l=>!l.Text.Contains(@"\r")&&!l.Text.Contains(@"\n")),"actual line breaks in UI");
    using(var bmp=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(bmp,new Rectangle(Point.Empty,f.Size));bmp.Save(a[1]);}
    Finish(t,f);Assert(calls==0,"unchecked finish does not launch");
  }
  using(var f=Create(t,true,false,false)){((CheckBox)F(t,"launchAfter").GetValue(f)).Checked=true;Finish(t,f);Assert(System.Threading.SpinWait.SpinUntil(()=>System.Threading.Volatile.Read(ref calls)==1,5000),"checked finish delegates launch once");}
  using(var f=Create(t,true,false,true)){((CheckBox)F(t,"launchAfter").GetValue(f)).Checked=true;Finish(t,f);Assert(System.Threading.SpinWait.SpinUntil(()=>System.Threading.Volatile.Read(ref calls)==2,5000),"successful repair can launch");}
  using(var f=Create(t,true,true,false)){Assert(F(t,"launchAfter").GetValue(f)==null,"no checkbox after uninstall");Finish(t,f);Assert(calls==2,"uninstall never launches");}
  using(var f=Create(t,false,false,false)){Assert(F(t,"launchAfter").GetValue(f)==null,"no checkbox on failure");Finish(t,f);Assert(calls==2,"failed install never launches");}
  Console.WriteLine("PASS TOTAL: "+n+" (mock Steam launch only)");
 }
}
