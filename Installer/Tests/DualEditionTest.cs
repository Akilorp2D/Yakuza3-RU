using System;using System.Linq;using System.IO;using System.Reflection;using System.Windows.Forms;using System.Drawing;using System.Threading.Tasks;using System.Collections.Generic;using System.Diagnostics;using System.Security.Cryptography;using System.Web.Script.Serialization;
class DualEditionTest {
 static int n;
 static void A(bool v,string label){if(!v)throw new Exception(label);Console.WriteLine("PASS: "+label);n++;}
 static object C(Type t,string method,params object[] a){try{return t.GetMethod(method,BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,a);}catch(TargetInvocationException ex){throw ex.InnerException;}}
 static FieldInfo F(Type t,string n){return t.GetField(n,BindingFlags.Instance|BindingFlags.NonPublic);}
 static string H(string p){if(!File.Exists(p))return null;using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static string P(string a,string b){return Path.Combine(a,b.Replace('/',Path.DirectorySeparatorChar));}
 static Dictionary<string,object>[] ParseTargets(string json){return ((System.Collections.ArrayList)new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(json)["targets"]).Cast<Dictionary<string,object>>().ToArray();}
 static Dictionary<string,object>[] Targets(string path){return ParseTargets(File.ReadAllText(path));}
 static Dictionary<string,object>[] EmbeddedTargets(Type t,string name){using(var st=t.Assembly.GetManifestResourceStream(name))using(var sr=new StreamReader(st))return ParseTargets(sr.ReadToEnd());}
 static bool State(string g,Dictionary<string,object>[] m,bool stock=false){return m.All(t=>H(P(g,(string)t["path"]))==(string)t[stock?"stock":"translated"]);}
 static void CopyFixture(string stock,string g,Dictionary<string,object>[] m){
  if(Directory.Exists(g))throw new Exception("Test directory already exists");
  Directory.CreateDirectory(g);File.Copy(P(stock,"Yakuza3.exe"),P(g,"Yakuza3.exe"));File.WriteAllText(P(g,"unrelated.txt"),"untouched");
  foreach(var t in m.Where(t=>t["stock"]!=null)){string path=(string)t["path"],f=P(g,path);Directory.CreateDirectory(Path.GetDirectoryName(f));File.Copy(P(stock,path),f);}
 }
 static bool Block(Action a,string expected){try{a();return false;}catch(Exception e){Console.WriteLine("EXPECTED REFUSAL: "+e.Message);return e.Message.Contains(expected);}}
 static string Backup(Type t,string g){var res=new object[]{g,null};string state=(string)C(t,"Inspect",res);A(state!="CLEAN"&&res[1]!=null,"installed backup detected ("+state+")");return (string)res[1];}
 static void Ui(Type t,string dir){
  Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  var type=t.GetNestedType("InstallerForm",BindingFlags.NonPublic);
  using(var f=(Form)Activator.CreateInstance(type,new object[]{false,"",null})){
   type.GetMethod("ShowPage",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(f,new object[]{6});f.PerformLayout();
   var body=(Panel)F(type,"body").GetValue(f);body.PerformLayout();
   var radios=body.Controls.OfType<RadioButton>().ToArray();var pol=(RadioButton)F(type,"polivanovChoice").GetValue(f);
   A(radios.Length==2&&radios.Single(r=>r.Checked)!=pol,"two editions, recommended default");
   A(body.Controls.OfType<Label>().Any(l=>l.Text.Contains("Камурочо, Маджима, Тоджо"))&&body.Controls.OfType<Label>().Any(l=>l.Text.Contains("Камуротё, Мадзима, Тодзё")),"both exact spelling examples");
   A(body.Controls.Cast<Control>().All(c=>body.ClientRectangle.Contains(c.Bounds)),"edition controls inside panel");
   using(var bmp=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(bmp,new Rectangle(Point.Empty,f.Size));bmp.Save(P(dir,"edition-default.png"));}
   pol.Checked=true;((Task)type.GetMethod("GoNext",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(f,null)).GetAwaiter().GetResult();
   A((int)F(type,"page").GetValue(f)==3&&((Label)F(type,"subhead").GetValue(f)).Text=="Система Поливанова","alternate choice retained in confirmation");
   type.GetMethod("ShowPage",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(f,new object[]{6});
   A(((RadioButton)F(type,"polivanovChoice").GetValue(f)).Checked,"return to selection preserves choice");
   C(t,"SelectEdition",false);
  }
 }
 [STAThread] static void Main(string[] a){
  Console.OutputEncoding=System.Text.Encoding.UTF8;
  var t=Assembly.LoadFrom(a[0]).GetType("Setup");var un=Assembly.LoadFrom(a[1]).GetType("Setup");var old=Assembly.LoadFrom(a[2]).GetType("Setup");var rec=Targets(a[3]);var poly=Targets(a[4]);var oldManifest=EmbeddedTargets(old,"manifest.json");var stock=a[5];var dir=a[6];
  C(t,"VerifyManifest");Ui(t,dir);
  string g=P(dir,"game");
  if(a.Length==8&&a[7]=="--prepared"){A(State(g,oldManifest),"prepared 1.2 matches exact legacy resources");}
  else {CopyFixture(stock,g,oldManifest);A(State(g,oldManifest,true),"exact fixture stock");C(old,"Install",g,false);A(State(g,oldManifest),"1.2 install exact legacy resources");}string b=Backup(t,g);string originalManifest=H(P(b,"manifest.json"));
  C(t,"SelectEdition",true);C(t,"Maintain",g,b,false,false);A(State(g,poly),"1.2 -> Polivanov upgrade 22 exact");A(H(P(b,"manifest.json"))==originalManifest,"original backup manifest retained");A(rec.Where(x=>x["stock"]!=null).All(x=>H(P(b,"original/"+(string)x["path"]))==(string)x["stock"]),"all original backups intact");
  C(t,"SelectEdition",false);C(t,"Maintain",g,b,false,false);A(State(g,rec),"Polivanov -> recommended switch exact");
  C(t,"SelectEdition",true);C(t,"Maintain",g,b,false,false);A(State(g,poly),"recommended -> Polivanov switch exact");
  var test=poly.First(x=>x["translated"] as string!=rec.Single(y=>(string)y["path"]==(string)x["path"])["translated"] as string);string target=(string)test["path"];var f=P(g,target);byte[] saved=File.ReadAllBytes(f);File.AppendAllText(f,"unknown modification");
  string foreign=H(f);A(Block(()=>C(t,"Maintain",g,b,false,false),target)&&H(f)==foreign,"unknown resource blocks repair without writes");A(Block(()=>C(un,"RemoveAndCleanup",g,b,false),target)&&H(f)==foreign,"unknown resource blocks removal");File.WriteAllBytes(f,saved);
  var warning=(string)C(un,"RemoveAndCleanup",g,b,false);
  A(warning==null,"shared uninstaller cleans all historical journals");A(State(g,rec,true),"all 22 restored/absent");A(!Directory.Exists(b)&&!File.Exists(P(g,"Uninstall-Russian.exe")),"backup and uninstaller removed");A(H(P(g,"Yakuza3.exe"))==H(P(stock,"Yakuza3.exe"))&&File.ReadAllText(P(g,"unrelated.txt"))=="untouched","game executable and unrelated file preserved");
  Console.WriteLine("DUAL EDITION PASS TOTAL: "+n);
 }
}
