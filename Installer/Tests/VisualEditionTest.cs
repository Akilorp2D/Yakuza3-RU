using System;using System.Linq;using System.Reflection;using System.Drawing;using System.Windows.Forms;using System.Threading.Tasks;using System.IO;
class VisualEditionTest{
 [STAThread] static void Main(string[] a){
  Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  var t=Assembly.LoadFrom(a[0]).GetType("Setup").GetNestedType("InstallerForm",BindingFlags.NonPublic);
  using(var f=(Form)Activator.CreateInstance(t,new object[]{false,"",null})){
   f.ShowInTaskbar=false;f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-16000,-16000);
   t.GetMethod("ShowPage",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(f,new object[]{6});f.Show();Application.DoEvents();f.PerformLayout();
   var body=(Panel)t.GetField("body",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(f);
   body.PerformLayout();Application.DoEvents();
   foreach(Control c in body.Controls){Console.WriteLine(c.GetType().Name+" "+c.Text+" "+c.Bounds);}
   using(var bmp=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(bmp,new Rectangle(Point.Empty,f.Size));bmp.Save(a[1]);}
   ((RadioButton)t.GetField("polivanovChoice",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(f)).Checked=true;
   Application.DoEvents();using(var bmp=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(bmp,new Rectangle(Point.Empty,f.Size));bmp.Save(a[2]);}
   f.Close();
  }
 }
}
