using System;using System.IO;using System.Reflection;using System.Security.Cryptography;using System.Web.Script.Serialization;
public static class RegistryShapeTest{
 static int n;
 static void Assert(bool b,string text){if(!b)throw new Exception(text);Console.WriteLine("PASS: "+text);n++;}
 static string H(string p){using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static object State(Type t,bool exists,string values){return new JavaScriptSerializer().Deserialize("{\"exists\":"+exists.ToString().ToLowerInvariant()+",\"values\":["+values+"]}",t);}
 static string Val(string name,string data){return "{\"name\":\""+name+"\",\"kind\":\"String\",\"data\":[\""+data+"\"]}";}
 static bool Match(MethodInfo m,object cur,object before,object after){return (bool)m.Invoke(null,new object[]{cur,before,after});}
 static void Main(string[] a){
  Console.WriteLine("EVIDENCE setup_sha256="+H(a[0])+" test_sha256="+H(Assembly.GetExecutingAssembly().Location)+" manifest_sha256="+H(a[1])+" run="+Guid.NewGuid().ToString("N"));
  var asm=Assembly.LoadFrom(a[0]);var t=asm.GetType("RegState");var m=asm.GetType("Setup").GetMethod("RegCompatible",BindingFlags.Static|BindingFlags.NonPublic);
  var before=State(t,true,Val("shared","old")+","+Val("legacy","preserve"));
  var after=State(t,true,Val("shared","new")+","+Val("legacy","preserve")+","+Val("added","new"));
  Assert(!Match(m,State(t,true,Val("legacy","preserve")),before,after),"missing required shared value rejected");
  Assert(!Match(m,State(t,false,""),before,after),"absent key rejected when both states require it");
  Assert(!Match(m,State(t,true,Val("shared","foreign")+","+Val("legacy","preserve")),before,after),"external registry value rejected");
  Assert(Match(m,State(t,true,Val("shared","new")+","+Val("legacy","preserve")),before,after),"explainable partial registry update accepted");
  Assert(Match(m,State(t,true,Val("shared","old")),before,State(t,false,"")),"explainable partial recreation after removal accepted");
  Console.WriteLine("PASS TOTAL: "+n);
 }
}