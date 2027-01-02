using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

#if UNINSTALLER
[assembly: AssemblyTitle("Удаление русификатора Yakuza 3 Remastered")]
#else
[assembly: AssemblyTitle("Установка русификатора Yakuza 3 Remastered")]
#endif
[assembly: AssemblyProduct("Yakuza 3 Remastered — русский перевод")]
[assembly: AssemblyDescription("Русификатор для Steam-версии Yakuza 3 Remastered")]
[assembly: AssemblyVersion("1.3.0.0")]
[assembly: AssemblyFileVersion("1.3.0.0")]


// Release installer. Only the exact translation targets in manifest.json are changed.
public sealed class Target { public string path {get;set;} public string stock {get;set;} public string translated {get;set;} public long size {get;set;} }
public sealed class Manifest { public string version {get;set;} public string gameExeSha {get;set;} public Target[] targets {get;set;} }
public static partial class Setup {
    [DllImport("shell32.dll",CharSet=CharSet.Unicode)]
    static extern int SetCurrentProcessExplicitAppUserModelID(string appId);
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr hwnd,uint msg,IntPtr wp,IntPtr lp);
    static string AppId(bool uninstall){
        return uninstall?"Yakuza3.RU.Uninstaller":"Yakuza3.RU.Installer";
    }
    static bool ConfigureTaskbarIdentity(bool uninstall){return SetCurrentProcessExplicitAppUserModelID(AppId(uninstall))==0;}
    static System.Drawing.Icon ReadGameIcon(System.Drawing.Size size){
        using(var stream=new MemoryStream(Resource("GameRU.ico")))
        using(var icon=new System.Drawing.Icon(stream,size))return (System.Drawing.Icon)icon.Clone();
    }

    static readonly string Exe=Assembly.GetExecutingAssembly().Location;
    static readonly string RegistryKey=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\Yakuza3-RU";
    static readonly string LegacyRegistryKey=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\Yakuza3-Yui-RU";
    static readonly byte[] RecommendedManifestBytes=Resource("manifest.json");
    static readonly byte[] PolivanovManifestBytes=Resource("manifest-polivanov.json");
    static readonly byte[] Manifest12NoLogBytes=Resource("manifest-1.2-nolog.json");
    static readonly byte[] Manifest13R3RecBytes=Resource("manifest-1.3-r3-recommended.json");
    static readonly byte[] Manifest13R3PolBytes=Resource("manifest-1.3-r3-polivanov.json");
    const string Manifest13R3RecHash="0a8013064ee77d3827062c25bd8b54507b8061602af136b36c3b03f0d8e60764";
    const string Manifest13R3PolHash="db08803e432d7f520796cc3a4327e96925b6cc39d3b581dae70a44723666b9e1";
    static Manifest Manifest13R3Recommended(){Require(Eq(Digest(Manifest13R3RecBytes),Manifest13R3RecHash),"Повреждён манифест предыдущей редакции 1.3.");return ParseManifest(Manifest13R3RecBytes);}
    static Manifest Manifest13R3Polivanov(){Require(Eq(Digest(Manifest13R3PolBytes),Manifest13R3PolHash),"Повреждён манифест предыдущей редакции 1.3.");return ParseManifest(Manifest13R3PolBytes);}
    static readonly byte[] Manifest13R22RecBytes=Resource("manifest-1.3-r22-recommended.json");
    static readonly byte[] Manifest13R22PolBytes=Resource("manifest-1.3-r22-polivanov.json");
    const string Manifest13R22RecHash="fa2ded6156fea1dfb9f7efbc634c9831f2305c222ee4a98358c47cd868aaba03";
    const string Manifest13R22PolHash="b8bc5c4100a8facd8011e622dcb9efe082db967231ac86bd2814034d13afc54b";
    static Manifest Manifest13R22Recommended(){Require(Eq(Digest(Manifest13R22RecBytes),Manifest13R22RecHash),"Invalid R22 manifest");return ParseManifest(Manifest13R22RecBytes);}
    static Manifest Manifest13R22Polivanov(){Require(Eq(Digest(Manifest13R22PolBytes),Manifest13R22PolHash),"Invalid R22 manifest");return ParseManifest(Manifest13R22PolBytes);}
    static readonly byte[] Manifest13R21RecBytes=Resource("manifest-1.3-r21-recommended.json");
    static readonly byte[] Manifest13R21PolBytes=Resource("manifest-1.3-r21-polivanov.json");
    const string Manifest13R21RecHash="9373e9a00c4ff1df30ec9c5820792d6260027d4ac1babe6305b8090263a52f3c";
    const string Manifest13R21PolHash="74a53b402561c3f29a8b3f6d46392bb163126ad1d282a4e1d10d47d6d692eeef";
    static Manifest Manifest13R21Recommended(){Require(Eq(Digest(Manifest13R21RecBytes),Manifest13R21RecHash),"Invalid R21 manifest");return ParseManifest(Manifest13R21RecBytes);}
    static Manifest Manifest13R21Polivanov(){Require(Eq(Digest(Manifest13R21PolBytes),Manifest13R21PolHash),"Invalid R21 manifest");return ParseManifest(Manifest13R21PolBytes);}
    static readonly byte[] Manifest13R4RecBytes=Resource("manifest-1.3-r4-recommended.json");
    static readonly byte[] Manifest13R4PolBytes=Resource("manifest-1.3-r4-polivanov.json");
    const string Manifest13R4RecHash="5866b3b0fb484adac866b5b2b8c1f73e636497833fda2083fe25e21d0a2ff304";
    const string Manifest13R4PolHash="9514d148a7f7963b5f3d33f90a7cca13c170ccbd380442817b887eeebf1d2134";
    static Manifest Manifest13R4Recommended(){Require(Eq(Digest(Manifest13R4RecBytes),Manifest13R4RecHash),"Invalid R4 manifest");return ParseManifest(Manifest13R4RecBytes);}
    static Manifest Manifest13R4Polivanov(){Require(Eq(Digest(Manifest13R4PolBytes),Manifest13R4PolHash),"Invalid R4 manifest");return ParseManifest(Manifest13R4PolBytes);}
    static Manifest ParseManifest(byte[] bytes){return new JavaScriptSerializer().Deserialize<Manifest>(new UTF8Encoding(false,true).GetString(bytes));}
    static readonly Manifest RecommendedManifest=ParseManifest(RecommendedManifestBytes);
    static readonly Manifest PolivanovManifest=ParseManifest(PolivanovManifestBytes);
    const string Manifest12NoLogHash="5a97dd0e7215cd0ffcedd592d848029fc37014081d24b7ec231423d455afd21b";
    static Manifest Manifest12NoLog(){Require(Eq(Digest(Manifest12NoLogBytes),Manifest12NoLogHash),"Повреждён манифест версии 1.2.");return ParseManifest(Manifest12NoLogBytes);}
    static byte[] ManifestBytes=RecommendedManifestBytes;
    static Manifest M=RecommendedManifest;
    static bool UsesPolivanov {get{return Object.ReferenceEquals(M,PolivanovManifest);}}
    static void SelectEdition(bool polivanov){ManifestBytes=polivanov?PolivanovManifestBytes:RecommendedManifestBytes;M=polivanov?PolivanovManifest:RecommendedManifest;}
    static string EditionTitle(bool polivanov){return polivanov?"Система Поливанова":"Без системы Поливанова (рекомендовано автором)";}
    static bool EditionTargetChanged(Target target){var other=RecommendedManifest.targets.Single(t=>Eq(t.path,target.path));return !Eq(other.translated,target.translated)||other.size!=target.size;}
    static int ChangedEditionTargets(){return PolivanovManifest.targets.Count(EditionTargetChanged);}
    static bool InstalledMatches(Manifest m,string[] actual){return m.targets.Select((t,i)=>Eq(actual[i],t.translated)||(Eq(t.path,"Yakuza3RU.ini")&&actual[i]!=null)).All(v=>v);}
    static bool InstalledPolivanov(string g){var actual=PolivanovManifest.targets.Select(t=>Actual(In(g,t.path))).ToArray();return InstalledMatches(PolivanovManifest,actual)||InstalledMatches(Manifest13R3Polivanov(),actual)||InstalledMatches(Manifest13R4Polivanov(),actual)||InstalledMatches(Manifest13R21Polivanov(),actual)||InstalledMatches(Manifest13R22Polivanov(),actual);}
    static void VerifyEditionManifests(){
        Require(RecommendedManifest.version=="1.3"&&PolivanovManifest.version=="1.3"&&Eq(RecommendedManifest.gameExeSha,PolivanovManifest.gameExeSha)&&ValidDigest(RecommendedManifest.gameExeSha),"Invalid edition manifest");
        foreach(var m in new[]{RecommendedManifest,PolivanovManifest}){
            Require(m.targets!=null&&m.targets.Length==22&&m.targets.Select(t=>t.path).Distinct(StringComparer.OrdinalIgnoreCase).Count()==m.targets.Length,"Invalid edition manifest count");
            foreach(var t in m.targets)Require(t!=null&&!String.IsNullOrEmpty(t.path)&&t.path!="Yakuza3.exe"&&!t.path.Contains("..")&&!Path.IsPathRooted(t.path)&&t.path.IndexOf(':')<0&&t.size>0&&t.translated!=null&&ValidDigest(t.translated)&&ValidDigest(t.stock),"Invalid edition manifest target");
        }
        Require(RecommendedManifest.targets.Zip(PolivanovManifest.targets,(a,b)=>a.path==b.path&&Eq(a.stock,b.stock)).All(v=>v)&&ChangedEditionTargets()>0,"Edition target sets differ or alternate edition is empty");
        foreach(var old in new[]{Manifest12NoLog(),Manifest13R3Recommended(),Manifest13R3Polivanov(),Manifest13R4Recommended(),Manifest13R4Polivanov(),Manifest13R21Recommended(),Manifest13R21Polivanov(),Manifest13R22Recommended(),Manifest13R22Polivanov()})
            Require(Eq(old.gameExeSha,RecommendedManifest.gameExeSha)&&old.targets.Length==RecommendedManifest.targets.Length&&old.targets.Zip(RecommendedManifest.targets,(a,b)=>a.path==b.path&&Eq(a.stock,b.stock)).All(v=>v),"Edition targets differ from the verified original stock set");
    }
    static Action<string> log=delegate{};
    static Setup(){
        // Enable the supported .NET Framework 4.6.2+ long-path behavior without changing machine settings.
        var appContext=Type.GetType("System.AppContext");
        var set=appContext==null?null:appContext.GetMethod("SetSwitch",new[]{typeof(string),typeof(bool)});
        if(set!=null){set.Invoke(null,new object[]{"Switch.System.IO.UseLegacyPathHandling",false});set.Invoke(null,new object[]{"Switch.System.IO.BlockLongPaths",false});}
    }
    static string VisibleText(string s){return (s??"").Replace("YuiRuntime.ini","прежний файл настроек").Replace("YuiRuntime.log","прежний журнал").Replace("Yui-Russian-Backup","резервный каталог прежней версии").Replace("Yakuza3_Yui_Uninstall.exe","прежний деинсталлятор");} static void Say(string s){log(VisibleText(s));}
    static byte[] Resource(string n){using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream(n)){if(s==null)throw new IOException("Resource missing: "+n);using(var b=new MemoryStream()){s.CopyTo(b);return b.ToArray();}}}
    static string Hash(string p){using(var s=File.OpenRead(p))using(var h=SHA256.Create()){return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}}
    static bool Eq(string a,string b){return String.Equals(a,b,StringComparison.OrdinalIgnoreCase);}
    static void Require(bool good,string msg){if(!good)throw new InvalidOperationException(msg);}
    static void Closed(){Require(Process.GetProcessesByName("Yakuza3").Length==0,"Закройте Yakuza 3 перед установкой или удалением.");}
    static string Root(string p){Require(!String.IsNullOrWhiteSpace(p),"Выберите папку игры.");return Path.GetFullPath(p.Trim()).TrimEnd(Path.DirectorySeparatorChar);}
    static void NoLinks(string p){for(string x=Path.GetFullPath(p);!String.IsNullOrEmpty(x);x=Path.GetDirectoryName(x)){try{Require((File.GetAttributes(x)&FileAttributes.ReparsePoint)==0,"Символическая ссылка или точка подключения: "+x);}catch(FileNotFoundException){}catch(DirectoryNotFoundException){}}}
    static string In(string root,string relative){Require(!Path.IsPathRooted(relative)&&relative.IndexOf(':')<0,"Недопустимый путь.");var x=Path.GetFullPath(Path.Combine(root,relative.Replace('/',Path.DirectorySeparatorChar)));Require(x.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Путь вне папки.");NoLinks(x);return x;}
    static string Game(string p){var g=Root(p);NoLinks(g);Require(Directory.Exists(g),"Папка игры не найдена.");var exe=In(g,"Yakuza3.exe");Require(File.Exists(exe),"В выбранной папке не найдена Yakuza 3 Remastered (Yakuza3.exe).");Require(Eq(Hash(exe),M.gameExeSha),"Версия Yakuza 3 Remastered не совпадает с поддерживаемой сборкой Steam.");return g;}
    static string Actual(string p){return File.Exists(p)?Hash(p):null;}
    static bool Compatible(Target t,string actual){return Eq(actual,t.stock)||(t.stock==null&&Eq(actual,t.translated));}
    static void VerifyManifest(){VerifyEditionManifests();}
    public static void Check(string p){using(AcquireOperation())CheckLocked(p);}
    static void CheckLocked(string p){VerifyManifest();var g=Game(p);var bad=new List<string>();foreach(var t in M.targets){var f=In(g,t.path);if(!Compatible(t,Actual(f)))bad.Add(t.path);else Say("Совместим: "+t.path);}Require(bad.Count==0,"Нужна чистая английская версия игры. Изменённые или отсутствующие файлы:\r\n"+String.Join("\r\n",bad));Say("Проверка совместимости пройдена. Ничего не изменено.");}
    static void Copy(string from,string to){Directory.CreateDirectory(Path.GetDirectoryName(to));File.Copy(from,to,false);}
    static void ReplaceVerified(string from,string to,string expected){Require(Eq(Hash(from),expected),"Повреждён исходный файл: "+from);Directory.CreateDirectory(Path.GetDirectoryName(to));var tmp=Path.Combine(Path.GetDirectoryName(to),".ru-"+Guid.NewGuid().ToString("N")+".tmp");try{Copy(from,tmp);Require(Eq(Hash(tmp),expected),"Ошибка копирования: "+to);Closed();if(File.Exists(to))File.Replace(tmp,to,null);else File.Move(tmp,to);Require(Eq(Hash(to),expected),"Ошибка проверки после записи: "+to);}finally{if(File.Exists(tmp))File.Delete(tmp);}}
    static ZipArchive OpenPayload(){return OpenZipResource("payload.zip");}
    static ZipArchive OpenZipResource(string name){
        var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
        Require(stream!=null,"Архив перевода отсутствует в установщике.");
        try{return new ZipArchive(stream,ZipArchiveMode.Read,false);}catch{stream.Dispose();throw;}
    }
    static void Marker(string b,string state){AtomicText(In(b,"state.txt"),state);}
    static string BackupBase(string g){return In(g,"Yakuza3-RU-Backup");}
    static string[] BackupRoots(string g){return new[]{BackupBase(g),In(g,"Yui-Russian-Backup")};}
    static bool IsBackupForGame(string g,string b){var parent=Directory.GetParent(Root(b));return parent!=null&&BackupRoots(g).Any(x=>Eq(x,parent.FullName));}
    static bool OwnRegistration(RegistryKey k,string b){if(k==null)return false;var s=k.GetValue("UninstallString") as string;return Eq(s,"\""+BackupUninstaller(b)+"\"")||Eq(s,"\""+In(b,"Yakuza3_Yui_Uninstall.exe")+"\"");}
    const string RootUninstallerName="Uninstall-Russian.exe";
    static string BackupUninstaller(string b){return In(b,"Yakuza3_RU_Uninstall.exe");}
    static string ExistingBackupUninstaller(string b){var p=BackupUninstaller(b);return File.Exists(p)?p:In(b,"Yakuza3_Yui_Uninstall.exe");}
    static bool MatchesBackupManifest(string p){return File.Exists(p)&&(File.ReadAllBytes(p).SequenceEqual(RecommendedManifestBytes)||File.ReadAllBytes(p).SequenceEqual(PolivanovManifestBytes)||Eq(Hash(p),Manifest12NoLogHash)||Eq(Hash(p),Manifest13R3RecHash)||Eq(Hash(p),Manifest13R3PolHash)||Eq(Hash(p),Manifest13R4RecHash)||Eq(Hash(p),Manifest13R4PolHash)||Eq(Hash(p),Manifest13R21RecHash)||Eq(Hash(p),Manifest13R21PolHash)||Eq(Hash(p),Manifest13R22RecHash)||Eq(Hash(p),Manifest13R22PolHash)||Eq(Hash(p),Manifest12OriginalHash)||Eq(Hash(p),"5e7e2fac9e436eaa47bf7bd85352dacc9f199f5cce4922cd61b46b00d9c49bb8")||Eq(Hash(p),"e9ab5162b0556bcfcd9edee9e20aace7a94576e87274922d9deaf4d1f6732cb4")||Eq(Hash(p),"c655888a1d9b7b191ba9955d257be8be7024e8eebc1533a0e1dcf9122b2b5861")||Eq(Hash(p),"30af34869135c060446024c96fef4d1dc772e57cc11257ef89870c818482e817")||Eq(Hash(p),"3e561c806ecf7d8467ee853ebc8a28f2e962a35b3f6185fcf5cfd92c436dbcf7")||Eq(Hash(p),"433e5ad096e927aad0a4d9d4bd3bf490fe749e2bdb0fe6bd75f3e9a207cda30d"));}
    static void ValidateBackup(string g,string b){
        b=Root(b);NoLinks(b);
        Require(IsBackupForGame(g,b),"Резервная папка не относится к игре.");
        Require(MatchesBackupManifest(In(b,"manifest.json")),"Версия резерва не совпадает.");
        var state=File.ReadAllText(In(b,"state.txt")).Trim();
        Require(state=="READY"||state=="INSTALLED","Резервная копия не активна.");
        foreach(var t in M.targets.Where(x=>x.stock!=null))Require(Eq(Actual(In(b,"original/"+t.path)),t.stock),"Повреждён оригинал в резерве: "+t.path);
    }
    static string ActiveBackup(string g){
        RequireNoPending(g);

        var candidates=new List<string>();
        foreach(var root in BackupRoots(g).Where(Directory.Exists))foreach(var b in Directory.GetDirectories(root)){
            NoLinks(b);var state=In(b,"state.txt");var m=In(b,"manifest.json");
            if(!File.Exists(state)||!File.Exists(m))continue;
            var status=File.ReadAllText(state).Trim();
            if(status!="READY"&&status!="INSTALLED")continue;
            Require(MatchesBackupManifest(m),"Обнаружена активная резервная копия другой версии русификатора. Воспользуйтесь её деинсталлятором.");
            candidates.Add(b);
        }
        Require(candidates.Count<=1,"Найдено несколько активных резервных копий. Ничего не изменено.");
        if(candidates.Count==0)return null;
        ValidateBackup(g,candidates[0]);return candidates[0];
    }
    public static string Inspect(string p,out string backup){using(AcquireOperation())return InspectLocked(p,out backup);}
    static string InspectLocked(string p,out string backup){
        VerifyManifest();var g=Game(p);backup=ActiveBackup(g);
        var actual=M.targets.Select(t=>Actual(In(g,t.path))).ToArray();
        if(backup!=null)return InstalledMatches(RecommendedManifest,actual)||InstalledMatches(PolivanovManifest,actual)?"INSTALLED":!File.ReadAllBytes(In(backup,"manifest.json")).SequenceEqual(ManifestBytes)?"LEGACY":"DAMAGED";
        Require(M.targets.Select((t,i)=>Eq(actual[i],t.stock)).All(x=>x),"Обнаружены изменённые или отсутствующие игровые файлы, но действующей резервной копии нет. Используйте деинсталлятор прежней версии или проверьте файлы игры в Steam. Ничего не изменено.");
        return "CLEAN";
    }
    static void CheckRootUninstaller(string g,string b){
        var dst=In(g,RootUninstallerName);if(!File.Exists(dst))return;
        Require(b!=null&&File.Exists(ExistingBackupUninstaller(b))&&Eq(Hash(dst),Hash(ExistingBackupUninstaller(b))),"В папке игры уже есть неизвестный "+RootUninstallerName+". Он не будет заменён.");
    }
    static void TransferExact(Stream input,Stream output,long n,byte[] buffer){
        while(n>0){int k=input.Read(buffer,0,(int)Math.Min(n,buffer.Length));Require(k>0,"Неполный файл патча.");output.Write(buffer,0,k);n-=k;}
    }
    static void ApplyDelta(Stream delta,string stock,string stage,Target target){
        Require(Eq(Hash(stock),target.stock),"Исходный файл патча не совпадает: "+target.path);
        using(var r=new BinaryReader(delta,Encoding.UTF8,true))
        using(var source=File.OpenRead(stock))
        using(var f=new FileStream(stage,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            Require(r.ReadBytes(4).SequenceEqual(Encoding.ASCII.GetBytes("Y3D1")),"Неизвестный формат патча.");
            Require(r.ReadUInt64()==(ulong)target.size,"Неверный размер патча.");
            byte[] buf=new byte[1024*1024];long written=0;
            while(true){byte op=r.ReadByte();if(op==0)break;
                if(op==1){ulong pos=r.ReadUInt64();uint count=r.ReadUInt32();
                    Require(count>0&&pos<=(ulong)source.Length&&count<=(ulong)source.Length-pos&&count<=target.size-written,"Неверная ссылка патча.");
                    source.Position=(long)pos;TransferExact(source,f,count,buf);written+=count;
                }else if(op==2){uint count=r.ReadUInt32();Require(count>0&&count<=target.size-written,"Неверный блок патча.");
                    TransferExact(delta,f,count,buf);written+=count;
                }else throw new InvalidDataException("Неизвестная команда патча.");
            }
            Require(written==target.size&&delta.ReadByte()==-1,"Неполный или лишний блок патча.");
        }
    }
    static void StagePayload(string dir,string backup){StageSelectedPayload(dir,backup,null);}
    static void StageSelectedPayload(string dir,string backup,HashSet<string> changes){
        using(var z=OpenPayload())using(var alternate=UsesPolivanov?OpenZipResource("polivanov-overlay.zip"):null){
            if(alternate!=null)Require(alternate.Entries.Count==ChangedEditionTargets(),"Invalid alternate payload entry count");
            Require(z.Entries.Count==M.targets.Length,"Некорректный архив патча.");
            foreach(var t in M.targets){
                if(changes!=null&&!changes.Contains(t.path))continue;
                string entry=t.stock==null?t.path:t.path+".delta";
                var selected=alternate!=null&&EditionTargetChanged(t)?alternate:z;
                var es=selected.Entries.Where(x=>x.FullName==entry).ToArray();
                Require(es.Length==1,"Не найден файл патча: "+t.path);
                var stage=StagePath(dir,t.path);Directory.CreateDirectory(Path.GetDirectoryName(stage));
                using(var from=es[0].Open()){
                    if(t.stock!=null)ApplyDelta(from,In(backup,"original/"+t.path),stage,t);
                    else {Require(es[0].Length==t.size,"Неверный размер файла: "+t.path);using(var to=new FileStream(stage,FileMode.CreateNew,FileAccess.Write,FileShare.None))from.CopyTo(to);}
                }
                Require(Eq(Hash(stage),t.translated),"Ошибка SHA-256: "+t.path);Say("Подготовлен: "+t.path);
            }
        }
    }
    // Prioritize the location registered by our installer; no registry changes.
    static string StartupGame(){
        try{foreach(var name in new[]{RegistryKey,LegacyRegistryKey})using(var key=Registry.CurrentUser.OpenSubKey(name)){
            var p=key==null?null:key.GetValue("InstallLocation") as string;
            if(!String.IsNullOrWhiteSpace(p)&&File.Exists(Path.Combine(p,"Yakuza3.exe")))return p;
        }}catch{}
        return DefaultGame();
    }
    static bool MayHaveInstalled(string p){
        if(String.IsNullOrWhiteSpace(p)||!Directory.Exists(p))return false;
        var g=Root(p);
        foreach(var root in BackupRoots(g).Where(Directory.Exists))foreach(var b in Directory.GetDirectories(root)){
            var state=In(b,"state.txt");if(!File.Exists(state))continue;
            var x=File.ReadAllText(state).Trim();if(x=="READY"||x=="INSTALLED")return true;
        }
        return false;
    }
    // Use Steam's own executable and the fixed AppID, not a blocking URL shell handoff.
    // The existing protocol handler remains a compatibility fallback when Steam is not registered.
    static string FindSteamClient(){
        foreach(var view in new[]{RegistryView.Registry32,RegistryView.Registry64}){
            try{
                using(var root=Microsoft.Win32.RegistryKey.OpenBaseKey(RegistryHive.LocalMachine,view))
                using(var key=root.OpenSubKey(@"SOFTWARE\Valve\Steam")){
                    var dir=key==null?null:key.GetValue("InstallPath") as string;
                    if(!String.IsNullOrWhiteSpace(dir)&&Path.IsPathRooted(dir)){
                        var exe=Path.Combine(dir,"steam.exe");
                        if(File.Exists(exe))return Path.GetFullPath(exe);
                    }
                }
            }catch(System.Security.SecurityException){}catch(UnauthorizedAccessException){}catch(IOException){}catch(ArgumentException){}
        }
        return null;
    }
    static ProcessStartInfo SteamLaunchInfo(string client){
        return client==null
            ? new ProcessStartInfo("steam://run/1088710"){UseShellExecute=true}
            : new ProcessStartInfo(client,"-applaunch 1088710"){UseShellExecute=false,WorkingDirectory=Path.GetDirectoryName(client)};
    }
    static void StartSteamGame(){
        using(var process=Process.Start(SteamLaunchInfo(FindSteamClient()))){}
    }

    // Keep the process alive until Steam accepts the launch, but do not block
    // the installer window. The STA also supports the URL compatibility path.
    static void StartLaunchWorker(Action launch){
        var worker=new System.Threading.Thread(delegate(){
            try{launch();}
            catch(Exception){MessageBox.Show("Не удалось запустить игру через Steam. Вы можете запустить её вручную.","Запуск игры",MessageBoxButtons.OK,MessageBoxIcon.Warning);}
        });
        worker.SetApartmentState(System.Threading.ApartmentState.STA);
        worker.IsBackground=false;
        worker.Start();
    }

    static string DefaultGame(){foreach(var drive in DriveInfo.GetDrives().Where(x=>x.DriveType==DriveType.Fixed)){foreach(var rel in new[]{@"SteamLibrary\steamapps\common\Yakuza 3",@"Program Files (x86)\Steam\steamapps\common\Yakuza 3",@"Steam\steamapps\common\Yakuza 3"}){var p=Path.Combine(drive.RootDirectory.FullName,rel);if(File.Exists(Path.Combine(p,"Yakuza3.exe")))return p;}}return "";}
    static string FindBackup(string p){var b=ActiveBackup(Game(p));Require(b!=null,"Нет активной резервной копии русификатора.");return b;}
    static string OwnBackup(){return Path.GetDirectoryName(Exe);}
    static bool IsOwnBackup(){var b=OwnBackup();var parent=Directory.GetParent(b);return parent!=null&&(Eq(parent.Name,"Yakuza3-RU-Backup")||Eq(parent.Name,"Yui-Russian-Backup"))&&MatchesBackupManifest(In(b,"manifest.json"));}
    static string OwnGame(){return Directory.GetParent(Directory.GetParent(OwnBackup()).FullName).FullName;}
#if UNINSTALLER
    // Run from a verified per-version temp copy: the in-game uninstaller
    // and its backup directory must not remain mapped and locked.
    static string QuotePath(string p){Require(p.IndexOf('"')<0,"Недопустимый путь.");return "\""+p+"\"";}
    static string TempUninstaller(string digest){
        var dir=Root(Path.GetTempPath());NoLinks(dir);
        return In(dir,"Yakuza3RU-Uninstall-"+digest+".exe");
    }
    static void StartDetachedUninstall(string game,string backup){
        using(AcquireOperation()){
            var g=Game(game);var b=ActiveBackup(g);Require(b!=null&&(backup==null||Eq(Root(backup),b)),"Русификатор не установлен.");
            var from=ExistingBackupUninstaller(b);var digest=Hash(Exe);
            Require(File.Exists(from)&&Eq(Hash(from),digest),"Копии деинсталлятора не совпадают.");
            var temp=TempUninstaller(digest);
            if(!File.Exists(temp))File.Copy(Exe,temp,false);
            Require(Eq(Hash(temp),digest),"Временная копия деинсталлятора не совпадает.");
            using(var self=Process.GetCurrentProcess()){
                var args="--uninstall-detached "+QuotePath(g)+" "+QuotePath(b)+" "+self.Id+" "+self.StartTime.ToUniversalTime().Ticks;
                using(var child=Process.Start(new ProcessStartInfo(temp,args){UseShellExecute=false,WorkingDirectory=Path.GetDirectoryName(temp)})){}
            }
        }
    }
    static int RunDetachedUninstall(string[] a){
        Require(a.Length==5&&Eq(Exe,TempUninstaller(Hash(Exe))),"Недопустимый запрос деинсталляции.");
        int pid=0;long ticks=0;
        Require(Int32.TryParse(a[3],out pid)&&Int64.TryParse(a[4],out ticks),"Некорректный процесс-источник.");
        try{using(var parent=Process.GetProcessById(pid)){
            if(parent.StartTime.ToUniversalTime().Ticks==ticks)Require(parent.WaitForExit(30000),"Исходный деинсталлятор ещё запущен.");
        }}catch(ArgumentException){}
        string g,b;
        using(AcquireOperation()){
            g=Game(a[1]);b=Root(a[2]);Require(Eq(ActiveBackup(g),b)&&Eq(Hash(ExistingBackupUninstaller(b)),Hash(Exe)),"Резервная копия или деинсталлятор изменились.");
        }
        Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new InstallerForm(true,g,b));return 0;
    }
#endif

    [STAThread] public static int Main(string[] a){try{
        VerifyManifest();
        if(a.Length>0&&a[0]=="--edition"){Require(a.Length>=3&&(a[1]=="recommended"||a[1]=="polivanov"),"--edition recommended|polivanov COMMAND");SelectEdition(a[1]=="polivanov");a=a.Skip(2).ToArray();}
#if UNINSTALLER
        ConfigureTaskbarIdentity(true);
        if(a.Length>0&&a[0]=="--uninstall-detached"){try{return RunDetachedUninstall(a);}catch(Exception e){MessageBox.Show(VisibleText(e.Message),"Ошибка удаления",MessageBoxButtons.OK,MessageBoxIcon.Error);return 2;}}
#else
        ConfigureTaskbarIdentity(false);
#endif
        if(a.Length>0){log=Console.WriteLine;switch(a[0]){case "--inspect":Require(a.Length==2,"--inspect GAME");string active;Say(Inspect(a[1],out active));Say(active??"");return 0;case "--repair":Require(a.Length==2,"--repair GAME");string repairBackup;Require(Inspect(a[1],out repairBackup)!="CLEAN","Перевод не установлен.");Maintain(a[1],repairBackup,false,true);return 0;case "--check":Require(a.Length==2,"--check GAME");Check(a[1]);return 0;case "--install":Require(a.Length==2,"--install GAME");Install(a[1],true);return 0;case "--restore":Require(a.Length==3,"--restore GAME BACKUP");Maintain(a[1],a[2],true,true);return 0;case "--recover":Require(a.Length==2,"--recover GAME");RecoverPending(a[1],true);return 0;case "--verify-installed":using(AcquireOperation()){Require(a.Length==2,"--verify-installed GAME");var g=Game(a[1]);foreach(var t in M.targets)Require(Eq(Actual(In(g,t.path)),t.translated)||(Eq(t.path,"Yakuza3RU.ini")&&File.Exists(In(g,t.path))),"Не совпадает: "+t.path);Say("PASS: "+M.targets.Length+" файлов");return 0;}default:return 2;}}
        Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
#if UNINSTALLER
        if(Eq(Path.GetFileName(Exe),RootUninstallerName)&&File.Exists(Path.Combine(OwnBackup(),"Yakuza3.exe"))){StartDetachedUninstall(OwnBackup(),null);return 0;}if(IsOwnBackup()){StartDetachedUninstall(OwnGame(),OwnBackup());return 0;}throw new InvalidOperationException("Запустите Uninstall-Russian.exe из папки установленной игры.");
#else
        Application.Run(new InstallerForm(false,StartupGame(),null));
#endif
        return 0;
    }catch(Exception e){if(a.Length>0)Console.Error.WriteLine(e.Message);else MessageBox.Show(VisibleText(e.Message),"Ошибка установки",MessageBoxButtons.OK,MessageBoxIcon.Error);return 2;}}
    // Maintenance wizard; installs and repairs only the manifest targets.
    sealed class InstallerForm:Form {
        bool uninstall,repair,maintenance,initialMaintenance; readonly bool uninstallOnly; string maintenanceStatus; RadioButton removeChoice,polivanovChoice; bool selectedPolivanov; readonly string embeddedBackup; readonly System.Drawing.Image kiryu, city;
        string gamePath, backupPath; int page; bool busy, succeeded; string failure="";
        readonly Panel body; readonly Label heading, subhead, step; readonly Button back, next, cancel;
        System.Drawing.Icon smallWindowIcon,largeWindowIcon;
        protected override void OnHandleCreated(EventArgs e){
            base.OnHandleCreated(e);
            if(smallWindowIcon==null)smallWindowIcon=ReadGameIcon(SystemInformation.SmallIconSize);
            if(largeWindowIcon==null)largeWindowIcon=ReadGameIcon(SystemInformation.IconSize);
            SendMessage(Handle,0x0080,IntPtr.Zero,smallWindowIcon.Handle);
            SendMessage(Handle,0x0080,(IntPtr)1,largeWindowIcon.Handle);
        }
        protected override void Dispose(bool disposing){
            base.Dispose(disposing);
            if(disposing){if(smallWindowIcon!=null){smallWindowIcon.Dispose();smallWindowIcon=null;}if(largeWindowIcon!=null){largeWindowIcon.Dispose();largeWindowIcon=null;}}
        }
        string cleanupWarning=""; TextBox location, details; CheckBox launchAfter; Action launchGame=StartSteamGame; Label progressText; ProgressStrip progress; Button detailButton; int count;
        readonly System.Drawing.Color navy=System.Drawing.Color.FromArgb(25,21,24), accent=System.Drawing.Color.FromArgb(190,38,47), grey=System.Drawing.Color.FromArgb(218,210,207);
        public InstallerForm(bool u,string g,string b) {
            uninstall=u;uninstallOnly=u; gamePath=g??""; embeddedBackup=b; backupPath=b; kiryu=LoadArt("kiryu.jpg"); city=LoadArt("kamurocho.jpg");
            Text=u?"Удаление русификатора":"Установка русификатора";
            Icon=ReadGameIcon(SystemInformation.IconSize); MaximizeBox=false; AutoScaleMode=AutoScaleMode.Dpi; ClientSize=new System.Drawing.Size(880,550); MinimumSize=new System.Drawing.Size(840,570); StartPosition=FormStartPosition.CenterScreen;
            Font=new System.Drawing.Font("Segoe UI",11); BackColor=navy; ForeColor=System.Drawing.Color.White;
            var frame=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=1,RowCount=3,Margin=new Padding(0),Padding=new Padding(0)};
            frame.RowStyles.Add(new RowStyle(SizeType.Absolute,96)); frame.RowStyles.Add(new RowStyle(SizeType.Percent,100)); frame.RowStyles.Add(new RowStyle(SizeType.Absolute,66)); Controls.Add(frame);
            var banner=new TableLayoutPanel{Dock=DockStyle.Fill,BackColor=navy,ColumnCount=2,RowCount=2,Padding=new Padding(24,13,22,12),Margin=new Padding(0)};
            banner.Paint+=delegate(object sender,PaintEventArgs e){PaintBanner(banner,e.Graphics);}; banner.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100)); banner.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,110)); banner.RowStyles.Add(new RowStyle(SizeType.Absolute,39)); banner.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            heading=new Label{Dock=DockStyle.Fill,TextAlign=System.Drawing.ContentAlignment.MiddleLeft,Font=new System.Drawing.Font("Segoe UI Semibold",22),ForeColor=System.Drawing.Color.FromArgb(255,244,227),BackColor=System.Drawing.Color.Transparent,AutoEllipsis=true};
            subhead=new Label{Dock=DockStyle.Fill,TextAlign=System.Drawing.ContentAlignment.MiddleLeft,ForeColor=System.Drawing.Color.FromArgb(225,193,172),BackColor=System.Drawing.Color.Transparent,Font=new System.Drawing.Font("Segoe UI",10),AutoEllipsis=true};
            var brand=new Label{Text="",Dock=DockStyle.Fill,TextAlign=System.Drawing.ContentAlignment.MiddleCenter,Font=new System.Drawing.Font("Segoe UI Semibold",25),ForeColor=System.Drawing.Color.FromArgb(252,226,183),BackColor=System.Drawing.Color.Transparent};
            banner.Controls.Add(heading,0,0); banner.Controls.Add(subhead,0,1); banner.Controls.Add(brand,1,0);banner.SetRowSpan(brand,2);frame.Controls.Add(banner,0,0);
            var content=new Panel{Dock=DockStyle.Fill,BackColor=navy,Margin=new Padding(0)};var artSide=new Panel{Dock=DockStyle.Left,Width=255,BackColor=navy,Padding=new Padding(0)};artSide.Paint+=delegate(object sender,PaintEventArgs e){PaintHero(artSide,e.Graphics);};body=new Panel{Dock=DockStyle.Fill,BackColor=System.Drawing.Color.FromArgb(37,32,36),Padding=new Padding(32,26,30,20),Margin=new Padding(0)};content.Controls.Add(body);content.Controls.Add(artSide);frame.Controls.Add(content,0,1);
            var footer=new Panel{Dock=DockStyle.Fill,BackColor=System.Drawing.Color.FromArgb(25,21,24),Padding=new Padding(24,12,20,10),Margin=new Padding(0)};

            step=new Label{Dock=DockStyle.Fill,TextAlign=System.Drawing.ContentAlignment.MiddleLeft,ForeColor=grey,Font=new System.Drawing.Font("Segoe UI",9)};footer.Controls.Add(step);
            var actions=new FlowLayoutPanel{Dock=DockStyle.Right,Width=432,FlowDirection=FlowDirection.RightToLeft,WrapContents=false,Margin=new Padding(0),Padding=new Padding(0)};
            cancel=Nav("Отмена",false);next=Nav("Далее >",true);back=Nav("< Назад",false);actions.Controls.Add(cancel);actions.Controls.Add(next);actions.Controls.Add(back);footer.Controls.Add(actions);frame.Controls.Add(footer,0,2);
            back.Click+=delegate{if(!busy&&((page>0&&page<4)||page==6)){if(page==2&&location!=null)gamePath=location.Text;if(page==1){uninstall=uninstallOnly;repair=false;ShowPage(2);}else if(page==3){ShowPage(uninstall?(maintenance&&!uninstallOnly?1:uninstallOnly&&embeddedBackup!=null?0:2):6);}else if(page==6){ShowPage(maintenance&&!uninstallOnly?1:2);}else ShowPage(0);}};next.Click+=async delegate{await GoNext();};cancel.Click+=delegate{if(!busy)Close();};
            FormClosing+=delegate(object o,FormClosingEventArgs e){if(busy){e.Cancel=true;MessageBox.Show("Операция выполняется. Дождитесь завершения.",Text,MessageBoxButtons.OK,MessageBoxIcon.Information);}};
            AcceptButton=next;CancelButton=cancel;if(!uninstallOnly){try{if(MayHaveInstalled(gamePath)){maintenanceStatus=Inspect(gamePath,out backupPath);if(backupPath!=null){gamePath=Root(gamePath);maintenance=true;initialMaintenance=true;selectedPolivanov=InstalledPolivanov(gamePath);ShowPage(1);return;}}}catch{maintenance=false;initialMaintenance=false;backupPath=null;}}ShowPage(0);
        }
        Button Nav(string text,bool primary){var b=new Button{Text=text,Width=132,Height=39,Margin=new Padding(6,0,0,0),UseVisualStyleBackColor=false,FlatStyle=FlatStyle.Flat,ForeColor=System.Drawing.Color.White,BackColor=System.Drawing.Color.FromArgb(56,48,53),Font=new System.Drawing.Font("Segoe UI Semibold",10)};b.FlatAppearance.BorderColor=System.Drawing.Color.FromArgb(88,74,79);b.FlatAppearance.BorderSize=1;if(primary){b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;b.BackColor=accent;b.ForeColor=System.Drawing.Color.White;}return b;}
        Label Para(string text,int height,bool bold=false){return new Label{Text=text,Dock=DockStyle.Top,Height=height,Font=new System.Drawing.Font("Segoe UI",bold?14:11,bold?System.Drawing.FontStyle.Bold:System.Drawing.FontStyle.Regular),ForeColor=bold?System.Drawing.Color.FromArgb(255,244,232):grey,Padding=new Padding(0,0,0,6),TextAlign=System.Drawing.ContentAlignment.TopLeft};}
        static System.Drawing.Image LoadArt(string name){using(var m=new MemoryStream(Resource(name)))using(var image=System.Drawing.Image.FromStream(m)){return new System.Drawing.Bitmap(image);}}
        static void Cover(System.Drawing.Graphics g,System.Drawing.Image img,System.Drawing.Rectangle rect,float horizontal){if(rect.Width<1||rect.Height<1)return;float scale=Math.Max((float)rect.Width/img.Width,(float)rect.Height/img.Height);float sw=rect.Width/scale,sh=rect.Height/scale;float sx=(img.Width-sw)*horizontal,sy=(img.Height-sh)*.5f;g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;g.DrawImage(img,rect,new System.Drawing.RectangleF(sx,sy,sw,sh),System.Drawing.GraphicsUnit.Pixel);}
        void PaintBanner(Panel panel,System.Drawing.Graphics g){var w=panel.ClientSize.Width;var h=panel.ClientSize.Height;if(w<1||h<5)return;var rect=new System.Drawing.Rectangle(Math.Max(0,w-350),0,Math.Min(350,w),h);Cover(g,city,rect,.53f);using(var fade=new System.Drawing.Drawing2D.LinearGradientBrush(rect,navy,System.Drawing.Color.FromArgb(75,23,18,19),System.Drawing.Drawing2D.LinearGradientMode.Horizontal))g.FillRectangle(fade,rect);using(var tint=new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(36,170,25,33)))g.FillRectangle(tint,rect);using(var red=new System.Drawing.SolidBrush(accent))g.FillRectangle(red,0,h-4,w,4);}
        void PaintHero(Panel panel,System.Drawing.Graphics g){int w=panel.ClientSize.Width,h=panel.ClientSize.Height;if(w<1||h<1)return;g.Clear(navy);Cover(g,kiryu,new System.Drawing.Rectangle(0,0,w,h),.50f);using(var red=new System.Drawing.SolidBrush(accent))g.FillRectangle(red,w-4,0,4,h);}
        void Hero(string title,string copy){body.Controls.Add(Para(copy,250));body.Controls.Add(Para(title,58,true));}
        void ShowPage(int n){page=n;body.SuspendLayout();body.Controls.Clear();location=null;details=null;launchAfter=null;progressText=null;progress=null;detailButton=null;
            step.Text="";step.Visible=false;back.Enabled=((n>0&&n<4)||n==6)&&!busy;next.Enabled=!busy;cancel.Enabled=!busy;next.Text=n==3?(uninstall?"Удалить":repair?"Переустановить":"Установить"):n==5?"Завершить":"Далее >";cancel.Text=n==5?"Закрыть":"Отмена";cancel.Visible=n!=5||!succeeded;back.Visible=((n>0&&n<4)||n==6)&&!(n==1&&initialMaintenance);next.Visible=n!=4;
            var operation=uninstall?"Удаление":repair?"Переустановка":"Установка";
            switch(n){
              case 0: heading.Text="Добро пожаловать";subhead.Text="Русский перевод • Yakuza 3 Remastered";Hero(uninstall?"Мастер удаления перевода":"Мастер установки русского перевода",uninstall?"Мастер восстановит оригинальные ресурсы игры из проверенной резервной копии. Сохранения и исполняемый файл игры не будут изменены.\r\n\r\nЧтобы продолжить, нажмите «Далее».":"Этот мастер установит русский перевод для Yakuza 3 Remastered (Steam).\r\n\r\nПеред запуском игры выберите английский язык в её свойствах Steam.\r\n\r\nСохранения и EXE игры не изменяются. Перед установкой будет создана резервная копия.");break;
              case 1:
                heading.Text="Русификатор обнаружен";subhead.Text=maintenanceStatus=="INSTALLED"?"Перевод уже установлен":maintenanceStatus=="LEGACY"?"Обнаружена прежняя версия перевода":"Некоторые файлы перевода изменены или отсутствуют";
                removeChoice=new RadioButton{Text="Удалить русификатор",ForeColor=System.Drawing.Color.White,Dock=DockStyle.Top,Height=50,Font=new System.Drawing.Font("Segoe UI",11)};
                var reinstallChoice=new RadioButton{Text="Переустановить или сменить вариант",ForeColor=System.Drawing.Color.White,Dock=DockStyle.Top,Height=50,Checked=true,Font=new System.Drawing.Font("Segoe UI",11)};
                body.Controls.Add(Para("Оригинальные файлы проверены. Перед изменениями текущие файлы будут сохранены отдельно. Сохранения и EXE игры не затрагиваются.",115));
                body.Controls.Add(removeChoice);body.Controls.Add(reinstallChoice);body.Controls.Add(Para("Выберите действие",48,true));break;
              case 2:heading.Text="Папка игры";subhead.Text="Выберите папку, где находится Yakuza3.exe";var pathRow=new TableLayoutPanel{Dock=DockStyle.Top,Height=46,ColumnCount=2,RowCount=1};pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,122));location=new TextBox{Text=gamePath,Dock=DockStyle.Fill,BackColor=System.Drawing.Color.FromArgb(48,42,46),ForeColor=System.Drawing.Color.White,BorderStyle=BorderStyle.FixedSingle,ReadOnly=uninstall&&embeddedBackup!=null,Margin=new Padding(0,6,9,0)};var browse=Nav("Обзор…",false);browse.Dock=DockStyle.Fill;browse.Margin=new Padding(0,4,0,4);browse.Enabled=!(uninstall&&embeddedBackup!=null);browse.Click+=delegate{using(var d=new FolderBrowserDialog()){d.Description="Выберите папку Yakuza 3 Remastered";if(Directory.Exists(location.Text))d.SelectedPath=location.Text;if(d.ShowDialog()==DialogResult.OK)location.Text=d.SelectedPath;}};pathRow.Controls.Add(location,0,0);pathRow.Controls.Add(browse,1,0);var hint=Para("Установщик проверит совместимость игры перед изменением файлов. Если папка не определилась автоматически, укажите её вручную.",90);body.Controls.Add(hint);body.Controls.Add(pathRow);body.Controls.Add(Para("Каталог Steam-версии",38,true));break;
              case 6:
                heading.Text="Вариант перевода";subhead.Text="Написание японских имён и названий";
                var recommendedChoice=new RadioButton{Text="Без системы Поливанова (рекомендовано автором)",ForeColor=System.Drawing.Color.White,Dock=DockStyle.Top,Height=40,Font=new System.Drawing.Font("Segoe UI Semibold",11),Checked=!selectedPolivanov};
                polivanovChoice=new RadioButton{Text="По системе Поливанова",ForeColor=System.Drawing.Color.White,Dock=DockStyle.Top,Height=40,Font=new System.Drawing.Font("Segoe UI Semibold",11),Checked=selectedPolivanov};
                body.Controls.Add(Para("Обе редакции содержат полный перевод и все исправления. Различается только написание японских имён и названий.",82));
                body.Controls.Add(Para("Пример: Камуротё, Мадзима, Тодзё",42));
                body.Controls.Add(polivanovChoice);
                body.Controls.Add(Para("Пример: Камурочо, Маджима, Тоджо",42));
                body.Controls.Add(recommendedChoice);
                body.Controls.Add(Para("Выберите вариант",42,true));break;
              case 3:heading.Text="Всё готово";subhead.Text=uninstall?operation+" русского перевода":EditionTitle(selectedPolivanov);body.Controls.Add(Para("Папка игры:\r\n"+gamePath+"\r\n\r\n"+(uninstall?"Будут возвращены оригинальные ресурсы. После успешной проверки резервная копия будет удалена. Сохранения и EXE игры не затрагиваются.":repair?"Ресурсы будут проверены и восстановлены из установщика. Изменённые настройки и исходная резервная копия сохранятся.":"Будут заменены ресурсы перевода, создана резервная копия и установлен деинсталлятор. Сохранения и EXE игры не затрагиваются.")+"\r\n\r\nНажмите «"+(uninstall?"Удалить":repair?"Переустановить":"Установить")+"», чтобы начать.",250));body.Controls.Add(Para("Подтверждение",42,true));break;
              case 4:
                heading.Text=uninstall?"Удаление русификатора":repair?"Переустановка русификатора":"Установка русификатора";subhead.Text="Проверка и обработка игровых ресурсов";
                progressText=Para("Подготовка файлов…",58,true);
                progress=new ProgressStrip{Dock=DockStyle.Top,Height=55,Maximum=uninstall?45:65};
                var gap=new Panel{Dock=DockStyle.Top,Height=18};
                details=new TextBox{Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill,Visible=false,Font=new System.Drawing.Font("Consolas",10),BackColor=System.Drawing.Color.FromArgb(26,23,27),ForeColor=grey,BorderStyle=BorderStyle.FixedSingle};
                body.Controls.Add(details);body.Controls.Add(Para(uninstall?"Не закрывайте окно до завершения удаления.":"Не закрывайте окно до завершения установки.",44));body.Controls.Add(gap);body.Controls.Add(progress);body.Controls.Add(progressText);cancel.Visible=false;break;
              case 5:
                heading.Text=succeeded?"Готово":"Операция остановлена";subhead.Text=succeeded?"Операция завершена":"Проверьте указанную причину";
                if(succeeded&&!uninstall){
                    launchAfter=new CheckBox{Text="Запустить игру",Checked=false,Dock=DockStyle.Top,Height=46,ForeColor=System.Drawing.Color.White,Font=new System.Drawing.Font("Segoe UI",11),TabStop=true};
                    body.Controls.Add(launchAfter);
                    body.Controls.Add(Para("Все ресурсы русского перевода проверены.\r\n\r\nДля удаления используйте запись в списке установленных приложений или файл Uninstall-Russian.exe в папке игры.",145));
                    body.Controls.Add(Para("Русификатор установлен",58,true));
                }else Hero(succeeded?"Русский перевод удалён":"Не удалось завершить операцию",succeeded?"Оригинальные файлы игры восстановлены и сверены.\r\n\r\n"+(String.IsNullOrEmpty(cleanupWarning)?"Резервная копия этой установки удалена.":cleanupWarning)+"\r\n\r\nНажмите «Завершить», чтобы закрыть установщик.":failure);
                break;
            }body.ResumeLayout(true);
        }
        void Busy(bool on){busy=on;back.Enabled=!on&&((page>0&&page<4)||page==6);next.Enabled=!on;cancel.Enabled=!on;if(location!=null)location.Enabled=!on;}
        async Task GoNext(){if(busy)return;if(page==5){if(succeeded&&!uninstall&&launchAfter!=null&&launchAfter.Checked){StartLaunchWorker(launchGame);}Close();return;}
            if(page==2||(page==0&&uninstallOnly&&embeddedBackup!=null)){if(page==2)gamePath=location.Text;Busy(true);try{var g=gamePath;var pending=await Task.Run(()=>PendingForUi(g));if(pending.Count>0){if(MessageBox.Show("Обнаружена прерванная операция. Восстановить предыдущее состояние из резервной копии?","Восстановление",MessageBoxButtons.YesNo,MessageBoxIcon.Warning)!=DialogResult.Yes){Busy(false);return;}await Task.Run(()=>{log=delegate{};RecoverPending(g,true);});MessageBox.Show("Предыдущее состояние восстановлено. Проверьте выбранное действие.","Восстановление",MessageBoxButtons.OK,MessageBoxIcon.Information);}await Task.Run(()=>{log=delegate{};Setup.Closed();maintenanceStatus=Inspect(g,out backupPath);selectedPolivanov=backupPath!=null&&InstalledPolivanov(g);if(uninstallOnly){Require(backupPath!=null,"Русификатор не установлен.");if(embeddedBackup!=null)Require(Eq(embeddedBackup,backupPath),"Выбрана другая резервная копия.");}else if(maintenanceStatus=="CLEAN")Check(g);});gamePath=Root(gamePath);maintenance=backupPath!=null;initialMaintenance=false;uninstall=uninstallOnly;repair=false;Busy(false);ShowPage(maintenance&&!uninstallOnly?1:uninstallOnly?3:6);}catch(Exception e){Busy(false);MessageBox.Show(VisibleText(e.Message),"Проверка папки игры",MessageBoxButtons.OK,MessageBoxIcon.Warning);}return;}
            if(page==1){uninstall=removeChoice.Checked;repair=!uninstall;ShowPage(uninstall?3:6);return;}
            if(page==6){selectedPolivanov=polivanovChoice.Checked;SelectEdition(selectedPolivanov);ShowPage(3);return;}
            if(page==3){await RunOperation();return;}ShowPage(2);}
        async Task RunOperation(){if(!uninstall)SelectEdition(selectedPolivanov);count=0;succeeded=false;failure="";cleanupWarning="";ShowPage(4);Busy(true);var g=gamePath;var b=backupPath;log=delegate(string s){if(!IsDisposed)BeginInvoke((Action)(()=>{if(page!=4||progress==null||details==null||progressText==null)return;details.AppendText(VisibleText(s)+Environment.NewLine);if(s.StartsWith("Резервная копия:"))progressText.Text="Создание резервной копии…";else if(s.StartsWith("Подготовлен:"))progressText.Text="Проверка файлов перевода…";else if(s.StartsWith("Установлен:"))progressText.Text="Установка русификатора…";else if(s.StartsWith("Восстановлен:"))progressText.Text="Восстановление оригиналов…";if(s.StartsWith("Резервная копия:")||s.StartsWith("Подготовлен:")||s.StartsWith("Установлен:")||s.StartsWith("Восстановлен:"))progress.Value=Math.Min(progress.Maximum-1,++count);}));};try{await Task.Run(()=>{if(maintenance&&uninstall)cleanupWarning=RemoveAndCleanup(g,b,true);else if(maintenance)Maintain(g,b,false,true);else Install(g,true);});succeeded=true;if(!uninstall){var retained=PreservedSupplemental(g);if(retained!=null)MessageBox.Show(VisibleText(retained),"Сохранены дополнительные файлы",MessageBoxButtons.OK,MessageBoxIcon.Information);}}catch(Exception e){failure=VisibleText(e.Message)+"\r\n\r\nЕсли операция была прервана после подготовки, резервная копия находится в папке Yakuza3-RU-Backup.";}finally{Busy(false);ShowPage(5);}}
    }
    sealed class ProgressStrip:Control{
        int max=65,val;public int Maximum{get{return max;}set{max=Math.Max(1,value);Invalidate();}}public int Value{get{return val;}set{val=Math.Max(0,Math.Min(max,value));Invalidate();}}
        public ProgressStrip(){DoubleBuffered=true;SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer,true);}
        protected override void OnPaint(PaintEventArgs e){base.OnPaint(e);var g=e.Graphics;var w=ClientSize.Width;if(w<2)return;int h=13;var track=new System.Drawing.Rectangle(0,29,w,h);using(var b=new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(69,60,66)))g.FillRectangle(b,track);int fill=(int)((long)w*val/max);if(fill>0)using(var b=new System.Drawing.Drawing2D.LinearGradientBrush(new System.Drawing.Rectangle(0,29,fill,h),System.Drawing.Color.FromArgb(160,27,42),System.Drawing.Color.FromArgb(235,77,64),System.Drawing.Drawing2D.LinearGradientMode.Horizontal))g.FillRectangle(b,0,29,fill,h);using(var f=new System.Drawing.Font("Segoe UI Semibold",15))using(var b=new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(255,235,219)))g.DrawString((val*100/max).ToString()+"%",f,b,0,0);}
    }

}
