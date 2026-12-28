using System;using System.IO;using System.Reflection;using System.Security.Cryptography;
public static class LinkGuardTest{
 static string H(string p){using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static void Main(string[] a){
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location)+" manifest_sha256="+H(a[3])+" run="+Guid.NewGuid().ToString("N"));
  var g=Path.GetFullPath(a[1]);var f=Path.Combine(a[2],"2d","cse_en.par");var hash=H(f);
  var t=Assembly.LoadFrom(a[0]).GetType("Setup");bool blocked=false;
  try{t.GetMethod("Check").Invoke(null,new object[]{g});}
  catch(TargetInvocationException ex){blocked=ex.InnerException is InvalidOperationException&&ex.InnerException.Message.Contains("точка подключения");Console.WriteLine(ex.InnerException.Message);}
  if(!blocked||hash!=H(f)||Directory.Exists(Path.Combine(g,"Yakuza3-RU-Backup")))throw new Exception("Junction check failed");
  Console.WriteLine("PASS: junction rejected before any transaction; external target unchanged.");
 }
}