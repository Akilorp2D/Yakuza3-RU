using System;using System.Linq;using System.IO;using System.Reflection;using System.Collections.Generic;using System.Security.Cryptography;using System.Web.Script.Serialization;
class PrepareLegacyFixture{
 static string H(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static string P(string a,string b){return Path.Combine(a,b.Replace('/',Path.DirectorySeparatorChar));}
 static void Main(string[] a){
  Console.OutputEncoding=System.Text.Encoding.UTF8;
  var t=Assembly.LoadFrom(a[0]).GetType("Setup");var m=((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(a[1]))["targets"]).Cast<Dictionary<string,object>>().ToArray();
  string stock=a[2],g=a[3];if(Directory.Exists(g))throw new Exception("Test directory already exists");
  Directory.CreateDirectory(g);File.Copy(P(stock,"Yakuza3.exe"),P(g,"Yakuza3.exe"));File.WriteAllText(P(g,"unrelated.txt"),"untouched");
  foreach(var x in m.Where(x=>x["stock"]!=null)){string path=(string)x["path"],f=P(g,path);Directory.CreateDirectory(Path.GetDirectoryName(f));File.Copy(P(stock,path),f);if(H(f)!=(string)x["stock"])throw new Exception("Original mismatch "+path);}
  try{if(a.Length==5){if(a[4]!="recommended"&&a[4]!="polivanov")throw new Exception("Invalid edition");t.GetMethod("SelectEdition",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{a[4]=="polivanov"});}t.GetMethod("Install",BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,new object[]{g,false});}catch(TargetInvocationException ex){throw ex.InnerException;}
  if(!m.All(x=>H(P(g,(string)x["path"]))==(string)x["translated"]))throw new Exception("Old install mismatch");
  Console.WriteLine("EXACT HISTORICAL FIXTURE READY: 22/22 resources, "+g);
 }
}
