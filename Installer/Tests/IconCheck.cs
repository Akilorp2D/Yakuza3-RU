using System;using System.Drawing;using System.IO;using System.Reflection;using System.Runtime.InteropServices;using System.Windows.Forms;
class IconCheck {
 [DllImport("shell32.dll")] static extern int GetCurrentProcessExplicitAppUserModelID(out IntPtr id);
 [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h,uint msg,IntPtr wp,IntPtr lp);
 [DllImport("shell32.dll",CharSet=CharSet.Unicode)] static extern uint ExtractIconEx(string file,int index,IntPtr[] large,IntPtr[] small,uint n);
 [DllImport("user32.dll")]static extern bool DestroyIcon(IntPtr h);
 static void Save(Icon icon,string p){using(var b=icon.ToBitmap())b.Save(p);Console.WriteLine(Path.GetFileName(p)+" "+icon.Width+"x"+icon.Height);}
 [STAThread] public static void Main(string[] a){
  var asm=Assembly.LoadFrom(a[0]);var setup=asm.GetType("Setup");if(!(bool)setup.GetMethod("ConfigureTaskbarIdentity",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{false}))throw new Exception("AppID set failed");IntPtr id;if(GetCurrentProcessExplicitAppUserModelID(out id)!=0)throw new Exception("AppID unavailable");try{var value=Marshal.PtrToStringUni(id);Console.WriteLine("APPID "+value);if(value!="Yakuza3.RU.Installer")throw new Exception("wrong appid");}finally{Marshal.FreeCoTaskMem(id);}var t=setup.GetNestedType("InstallerForm",BindingFlags.NonPublic);
  Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  var large=new IntPtr[1];var small=new IntPtr[1];Console.WriteLine("ExtractIconEx "+ExtractIconEx(a[0],0,large,small,1));
  foreach(var pair in new[]{Tuple.Create(large[0],"shell-large"),Tuple.Create(small[0],"shell-small")})if(pair.Item1!=IntPtr.Zero){using(var icon=Icon.FromHandle(pair.Item1))Save(icon,Path.Combine(a[1],pair.Item2+".png"));DestroyIcon(pair.Item1);}
  using(var f=(Form)Activator.CreateInstance(t,new object[]{false,"",null})){
   f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-16000,-16000);f.ShowInTaskbar=false;f.Show();Application.DoEvents();
   Save(f.Icon,Path.Combine(a[1],"form-icon.png"));
   for(int i=0;i<3;i++){var h=SendMessage(f.Handle,0x7f,(IntPtr)i,IntPtr.Zero);Console.WriteLine("WM_GETICON "+i+" "+h);if(h!=IntPtr.Zero)using(var icon=Icon.FromHandle(h))Save(icon,Path.Combine(a[1],"window-"+i+".png"));}
   f.Close();
  }
 }
}
