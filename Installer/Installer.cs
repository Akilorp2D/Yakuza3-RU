using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

// Release installer. Only the exact translation targets in manifest.json are changed.
public sealed class Target { public string path {get;set;} public string stock {get;set;} public string translated {get;set;} public long size {get;set;} }
public sealed class Manifest { public string version {get;set;} public string gameExeSha {get;set;} public Target[] targets {get;set;} }
public static class Setup {
    static readonly byte[] Magic=Encoding.ASCII.GetBytes("YUI-RU-PAYLOAD-V1");
    static readonly string Exe=Assembly.GetExecutingAssembly().Location;
    static readonly string RegistryKey=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\Yakuza3-RU";
    static readonly string LegacyRegistryKey=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\Yakuza3-Yui-RU";
    static readonly byte[] ManifestBytes=Resource("manifest.json");
    static readonly Manifest M=new JavaScriptSerializer().Deserialize<Manifest>(Encoding.UTF8.GetString(ManifestBytes));
    static Action<string> log=delegate{};
    static string VisibleText(string s){return (s??"").Replace("YuiRuntime.ini","прежний файл настроек").Replace("YuiRuntime.log","прежний журнал").Replace("Yui-Russian-Backup","резервный каталог прежней версии").Replace("Yakuza3_Yui_Uninstall.exe","прежний деинсталлятор");} static void Say(string s){log(VisibleText(s));}
    static byte[] Resource(string n){using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream(n)){if(s==null)throw new IOException("Resource missing: "+n);using(var b=new MemoryStream()){s.CopyTo(b);return b.ToArray();}}}
    static string Hash(string p){using(var s=File.OpenRead(p))using(var h=SHA256.Create()){return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}}
    static bool Eq(string a,string b){return String.Equals(a,b,StringComparison.OrdinalIgnoreCase);}
    static void Require(bool good,string msg){if(!good)throw new InvalidOperationException(msg);}
    static void Closed(){Require(Process.GetProcessesByName("Yakuza3").Length==0,"Закройте Yakuza 3 перед установкой или удалением.");}
    static string Root(string p){Require(!String.IsNullOrWhiteSpace(p),"Выберите папку игры.");return Path.GetFullPath(p.Trim()).TrimEnd(Path.DirectorySeparatorChar);}
    static void NoLinks(string p){for(string x=Path.GetFullPath(p);!String.IsNullOrEmpty(x);x=Path.GetDirectoryName(x)){if(File.Exists(x)||Directory.Exists(x))Require((File.GetAttributes(x)&FileAttributes.ReparsePoint)==0,"Символическая ссылка или точка подключения: "+x);}}
    static string In(string root,string relative){Require(!Path.IsPathRooted(relative)&&relative.IndexOf(':')<0,"Недопустимый путь.");var x=Path.GetFullPath(Path.Combine(root,relative.Replace('/',Path.DirectorySeparatorChar)));Require(x.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Путь вне папки.");NoLinks(x);return x;}
    static string Game(string p){var g=Root(p);NoLinks(g);Require(Directory.Exists(g),"Папка игры не найдена.");var exe=In(g,"Yakuza3.exe");Require(File.Exists(exe)&&Eq(Hash(exe),M.gameExeSha),"Версия Yakuza 3 Remastered не совпадает с поддерживаемой сборкой Steam.");return g;}
    static string Actual(string p){return File.Exists(p)?Hash(p):null;}
    static bool Compatible(Target t,string actual){return Eq(actual,t.stock)||(t.stock==null&&Eq(actual,t.translated));}
    static void VerifyManifest(){Require(M.targets!=null&&M.targets.Length>0&&M.targets.Select(x=>x.path).Distinct(StringComparer.OrdinalIgnoreCase).Count()==M.targets.Length,"Invalid manifest");foreach(var t in M.targets){Require(t.path!="Yakuza3.exe"&&!t.path.Contains("..")&&t.size>0&&t.translated.Length==64&&(t.stock==null||t.stock.Length==64),"Invalid manifest target");}}
    public static void Check(string p){VerifyManifest();var g=Game(p);var bad=new List<string>();foreach(var t in M.targets){var f=In(g,t.path);if(!Compatible(t,Actual(f)))bad.Add(t.path);else Say("Совместим: "+t.path);}Require(bad.Count==0,"Нужна чистая английская версия игры. Изменённые или отсутствующие файлы:\r\n"+String.Join("\r\n",bad));Say("Проверка совместимости пройдена. Ничего не изменено.");}
    static void Copy(string from,string to){Directory.CreateDirectory(Path.GetDirectoryName(to));File.Copy(from,to,false);}
    static void ReplaceVerified(string from,string to,string expected){Require(Eq(Hash(from),expected),"Повреждён исходный файл: "+from);Directory.CreateDirectory(Path.GetDirectoryName(to));var tmp=to+".ru-"+Guid.NewGuid().ToString("N")+".tmp";try{Copy(from,tmp);Require(Eq(Hash(tmp),expected),"Ошибка копирования: "+to);Closed();if(File.Exists(to))File.Replace(tmp,to,null);else File.Move(tmp,to);Require(Eq(Hash(to),expected),"Ошибка проверки после записи: "+to);}finally{if(File.Exists(tmp))File.Delete(tmp);}}
    static ZipArchive OpenPayload(){var f=File.OpenRead(Exe);try{var end=Magic.Length+8;Require(f.Length>end,"Архив перевода отсутствует.");f.Position=f.Length-end;var b=new byte[end];int n=0;while(n<b.Length){int k=f.Read(b,n,b.Length-n);Require(k>0,"Неполный архив");n+=k;}long len=BitConverter.ToInt64(b,0);Require(b.Skip(8).SequenceEqual(Magic)&&len>0&&len<f.Length-end,"В этом EXE отсутствует корректный архив перевода. Запустите полный установщик, а не SetupStub.exe.");return new ZipArchive(new Slice(f,f.Length-end-len,len),ZipArchiveMode.Read,false);}catch{f.Dispose();throw;}}
    static void Marker(string b,string state){File.WriteAllText(In(b,"state.txt"),state,Encoding.UTF8);}
    static string BackupBase(string g){return In(g,"Yakuza3-RU-Backup");}
    static string[] BackupRoots(string g){return new[]{BackupBase(g),In(g,"Yui-Russian-Backup")};}
    static bool IsBackupForGame(string g,string b){var parent=Directory.GetParent(Root(b));return parent!=null&&BackupRoots(g).Any(x=>Eq(x,parent.FullName));}
    static bool OwnRegistration(RegistryKey k,string b){if(k==null)return false;var s=k.GetValue("UninstallString") as string;return Eq(s,"\""+BackupUninstaller(b)+"\"")||Eq(s,"\""+In(b,"Yakuza3_Yui_Uninstall.exe")+"\"");}
    static void Register(string g,string b){try{
        using(var k=Registry.CurrentUser.CreateSubKey(RegistryKey)){k.SetValue("DisplayName","Yakuza 3 Remastered — русификатор");k.SetValue("DisplayVersion",M.version);k.SetValue("InstallLocation",g);k.SetValue("UninstallString","\""+BackupUninstaller(b)+"\"");k.SetValue("NoModify",1,RegistryValueKind.DWord);k.SetValue("NoRepair",1,RegistryValueKind.DWord);}
        bool remove;using(var old=Registry.CurrentUser.OpenSubKey(LegacyRegistryKey))remove=OwnRegistration(old,b);
        if(remove)Registry.CurrentUser.DeleteSubKeyTree(LegacyRegistryKey,false);
    }catch(Exception e){Say("Не удалось обновить запись в списке приложений: "+e.Message);}}
    static void Unregister(string b){try{foreach(var key in new[]{RegistryKey,LegacyRegistryKey}){bool remove;using(var k=Registry.CurrentUser.OpenSubKey(key))remove=OwnRegistration(k,b);if(remove)Registry.CurrentUser.DeleteSubKeyTree(key,false);}}catch(Exception e){Say("Не удалось убрать запись в списке приложений: "+e.Message);}}
    static void ArchiveLegacyArtifacts(string g,string b){
        foreach(var name in new[]{"YuiRuntime.ini","YuiRuntime.log"}){
            var file=In(g,name);if(!File.Exists(file))continue;var expected=Hash(file);var dst=In(b,"legacy/"+(name.EndsWith(".ini")?"previous-settings.ini":"previous-runtime.log"));
            Copy(file,dst);Require(Eq(Hash(dst),expected)&&Eq(Hash(file),expected),"Прежний файл изменён, сохранение остановлено.");Closed();File.Delete(file);
        }
    }
    public static void Install(string p,bool register){var g=Game(p);Closed();using(var payload=OpenPayload()){Require(payload.Entries.Count==M.targets.Length,"Архив перевода неполный.");}Check(g);Require(ActiveBackup(g)==null,"Русификатор уже установлен; выберите переустановку.");CheckRootUninstaller(g,null);var baseDir=BackupBase(g);var b=In(baseDir,"1.0-"+Guid.NewGuid().ToString("N"));Require(!Directory.Exists(b),"Конфликт папки бэкапа");long need=M.targets.Sum(t=>t.size)+(M.targets.Where(t=>t.stock!=null).Sum(t=>new FileInfo(In(g,t.path)).Length))+64L*1024*1024;Require(new DriveInfo(Path.GetPathRoot(g)).AvailableFreeSpace>=need,"Недостаточно места для резервной копии и установки.");Directory.CreateDirectory(b);bool prepared=false;try{
        File.WriteAllBytes(In(b,"manifest.json"),ManifestBytes);Marker(b,"PREPARING");
        foreach(var t in M.targets){if(t.stock!=null){var f=In(g,t.path);Require(Eq(Hash(f),t.stock),"Файл игры изменился: "+t.path);var bak=In(b,"original/"+t.path);Copy(f,bak);Require(Eq(Hash(bak),t.stock),"Ошибка копии: "+t.path);}Say("Резервная копия: "+t.path);}
        using(var z=OpenPayload()){Require(z.Entries.Count==M.targets.Length,"Архив содержит неожиданные записи.");foreach(var t in M.targets){var es=z.Entries.Where(x=>x.FullName==t.path).ToArray();Require(es.Length==1&&es[0].Length==t.size,"Неверный ресурс: "+t.path);var stage=In(b,"stage/"+t.path);Directory.CreateDirectory(Path.GetDirectoryName(stage));using(var from=es[0].Open())using(var to=new FileStream(stage,FileMode.CreateNew,FileAccess.Write,FileShare.None)){from.CopyTo(to);}Require(Eq(Hash(stage),t.translated),"Ошибка хеша ресурса: "+t.path);Say("Подготовлен: "+t.path);}}
        File.WriteAllBytes(BackupUninstaller(b),Resource("uninstaller.exe"));Marker(b,"READY");prepared=true;
        Check(g);foreach(var t in M.targets){Closed();var dst=In(g,t.path);var actual=Actual(dst);Require(Compatible(t,actual),"Файл игры изменился: "+t.path);if(!Eq(actual,t.translated))ReplaceVerified(In(b,"stage/"+t.path),dst,t.translated);Say("Установлен: "+t.path);}
        foreach(var t in M.targets)Require(Eq(Actual(In(g,t.path)),t.translated),"Проверка ресурса: "+t.path);PublishUninstaller(g,b);ArchiveLegacyArtifacts(g,b);Marker(b,"INSTALLED");if(register)Register(g,b);
        foreach(var t in M.targets){var f=In(b,"stage/"+t.path);if(File.Exists(f))File.Delete(f);}Say("Установка завершена. EXE игры и сохранения не затронуты. Деинсталлятор: "+BackupUninstaller(b));
    }catch(Exception e){if(prepared){try{Restore(g,b,register);Say("При ошибке оригинальные файлы восстановлены.");}catch(Exception r){Say("Автовосстановление не завершено: "+r.Message+". Сохраните папку "+b);}}else Say("Файлы игры не заменялись. Неполная подготовка: "+b);throw new InvalidOperationException(e.Message,e);}}
    public static void Restore(string p,string backup,bool register){VerifyManifest();Closed();var g=Game(p);var b=Root(backup);NoLinks(b);Require(IsBackupForGame(g,b),"Резервная папка не относится к выбранной игре.");Require(MatchesBackupManifest(In(b,"manifest.json")),"Версия резерва не совпадает.");foreach(var t in M.targets){var actual=Actual(In(g,t.path));Require(Eq(actual,t.stock)||Eq(actual,t.translated),"Файл изменён после установки, восстановление остановлено: "+t.path);if(t.stock!=null)Require(Eq(Actual(In(b,"original/"+t.path)),t.stock),"Повреждён резервный файл: "+t.path);}
        foreach(var t in M.targets){Closed();var dst=In(g,t.path);var actual=Actual(dst);Require(Eq(actual,t.stock)||Eq(actual,t.translated),"Файл изменился: "+t.path);if(t.stock==null){if(File.Exists(dst)){Require(Eq(actual,t.translated),"Неизвестный DLL/INI");File.Delete(dst);}}else if(!Eq(actual,t.stock))ReplaceVerified(In(b,"original/"+t.path),dst,t.stock);Require(Eq(Actual(dst),t.stock),"Не удалось восстановить: "+t.path);Say("Восстановлен: "+t.path);}
        Marker(b,"RESTORED");if(register)Unregister(b);RemoveRootUninstaller(g,b);Say("Русификатор удалён, исходные файлы проверены по SHA-256. Резервная копия оставлена: "+b);}
    const string RootUninstallerName="Uninstall-Russian.exe";
    static string BackupUninstaller(string b){return In(b,"Yakuza3_RU_Uninstall.exe");}
    static string ExistingBackupUninstaller(string b){var p=BackupUninstaller(b);return File.Exists(p)?p:In(b,"Yakuza3_Yui_Uninstall.exe");}
    static bool MatchesBackupManifest(string p){return File.Exists(p)&&(File.ReadAllBytes(p).SequenceEqual(ManifestBytes)||Eq(Hash(p),"e9ab5162b0556bcfcd9edee9e20aace7a94576e87274922d9deaf4d1f6732cb4")||Eq(Hash(p),"c655888a1d9b7b191ba9955d257be8be7024e8eebc1533a0e1dcf9122b2b5861")||Eq(Hash(p),"30af34869135c060446024c96fef4d1dc772e57cc11257ef89870c818482e817")||Eq(Hash(p),"3e561c806ecf7d8467ee853ebc8a28f2e962a35b3f6185fcf5cfd92c436dbcf7")||Eq(Hash(p),"433e5ad096e927aad0a4d9d4bd3bf490fe749e2bdb0fe6bd75f3e9a207cda30d"));}
    static void ValidateBackup(string g,string b){
        b=Root(b);NoLinks(b);
        Require(IsBackupForGame(g,b),"Резервная папка не относится к игре.");
        Require(MatchesBackupManifest(In(b,"manifest.json")),"Версия резерва не совпадает.");
        var state=File.ReadAllText(In(b,"state.txt")).Trim();
        Require(state=="READY"||state=="INSTALLED","Резервная копия не активна.");
        foreach(var t in M.targets.Where(x=>x.stock!=null))Require(Eq(Actual(In(b,"original/"+t.path)),t.stock),"Повреждён оригинал в резерве: "+t.path);
    }
    static string ActiveBackup(string g){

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
    public static string Inspect(string p,out string backup){
        VerifyManifest();var g=Game(p);backup=ActiveBackup(g);
        var actual=M.targets.Select(t=>Actual(In(g,t.path))).ToArray();
        if(backup!=null)return M.targets.Select((t,i)=>Eq(actual[i],t.translated)).All(x=>x)?"INSTALLED":!File.ReadAllBytes(In(backup,"manifest.json")).SequenceEqual(ManifestBytes)?"LEGACY":"DAMAGED";
        Require(M.targets.Select((t,i)=>Eq(actual[i],t.stock)).All(x=>x),"Обнаружены изменённые или отсутствующие игровые файлы, но действующей резервной копии нет. Используйте деинсталлятор прежней версии или проверьте файлы игры в Steam. Ничего не изменено.");
        return "CLEAN";
    }
    static void CheckRootUninstaller(string g,string b){
        var dst=In(g,RootUninstallerName);if(!File.Exists(dst))return;
        Require(b!=null&&File.Exists(ExistingBackupUninstaller(b))&&Eq(Hash(dst),Hash(ExistingBackupUninstaller(b))),"В папке игры уже есть неизвестный "+RootUninstallerName+". Он не будет заменён.");
    }
    static void PublishUninstaller(string g,string b){
        CheckRootUninstaller(g,b);
        var dst=In(g,RootUninstallerName);var bytes=Resource("uninstaller.exe");
        var tmp=In(b,"uninstaller-new-"+Guid.NewGuid().ToString("N")+".exe");
        File.WriteAllBytes(tmp,bytes);var expected=Hash(tmp);
        ReplaceVerified(tmp,BackupUninstaller(b),expected);ReplaceVerified(tmp,dst,expected);
        Say("Деинсталлятор: "+dst);
    }
    static void RemoveRootUninstaller(string g,string b){
        var dst=In(g,RootUninstallerName);
        if(!File.Exists(dst))return;
        if(!File.Exists(ExistingBackupUninstaller(b))||!Eq(Hash(dst),Hash(ExistingBackupUninstaller(b)))){Say("Неизвестный деинсталлятор оставлен без изменений: "+dst);return;}
        try{File.Delete(dst);}catch(IOException){Say("Деинсталлятор запущен или занят: "+dst);}catch(UnauthorizedAccessException){Say("Не удалось удалить деинсталлятор: "+dst);}
    }
    static void StagePayload(string dir){
        using(var z=OpenPayload()){
            Require(z.Entries.Count==M.targets.Length,"Архив содержит неожиданные записи.");
            foreach(var t in M.targets){var es=z.Entries.Where(x=>x.FullName==t.path).ToArray();
                Require(es.Length==1&&es[0].Length==t.size,"Неверный ресурс: "+t.path);
                var stage=In(dir,"stage/"+t.path);Directory.CreateDirectory(Path.GetDirectoryName(stage));
                using(var from=es[0].Open())using(var to=new FileStream(stage,FileMode.CreateNew,FileAccess.Write,FileShare.None))from.CopyTo(to);
                Require(Eq(Hash(stage),t.translated),"Ошибка хеша ресурса: "+t.path);Say("Подготовлен: "+t.path);
            }
        }
    }
    static string SnapshotRelative(string path){return path=="YuiRuntime.ini"?"previous-settings.ini":path=="YuiRuntime.log"?"previous-runtime.log":path;}
    public static void Maintain(string p,string backup,bool remove,bool register){
        VerifyManifest();Closed();var g=Game(p);var b=Root(backup);
        Require(Eq(ActiveBackup(g),b),"Состояние резервной копии изменилось.");ValidateBackup(g,b);
        if(!remove)CheckRootUninstaller(g,b);
        var tx=In(b,"maintenance-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(tx);
        var extras=new List<Target>{new Target{path="YuiRuntime.ini"},new Target{path="YuiRuntime.log"}};if(remove)extras.Add(new Target{path="Yakuza3RU.log"});var managed=M.targets.Concat(extras.Where(x=>File.Exists(In(g,x.path)))).ToArray();var previous=new Dictionary<string,string>();var changed=new List<Target>();
        foreach(var t in managed){
            var dst=In(g,t.path);var before=Actual(dst);previous.Add(t.path,before);
            if(before!=null){var copy=In(tx,"before/"+SnapshotRelative(t.path));Copy(dst,copy);Require(Eq(Hash(copy),before),"Ошибка резервной копии: "+t.path);}
            Say("Резервная копия: "+t.path);
        }
        File.WriteAllText(In(tx,"before.json"),new JavaScriptSerializer().Serialize(previous),Encoding.UTF8);
        Marker(tx,"PREPARED");if(!remove)StagePayload(tx);
        foreach(var t in managed)Require(Eq(Actual(In(g,t.path)),previous[t.path]),"Файл изменился после проверки: "+t.path);
        string previousState=File.ReadAllText(In(b,"state.txt")).Trim();
        try{
            Marker(tx,"APPLYING");
            foreach(var t in managed){
                Closed();var dst=In(g,t.path);Require(Eq(Actual(dst),previous[t.path]),"Файл изменился: "+t.path);
                string expected=remove?t.stock:t.translated;
                if(!Eq(previous[t.path],expected)){
                    changed.Add(t);
                    if(expected==null){File.Delete(dst);}
                    else ReplaceVerified(In(remove?b:tx,(remove?"original/":"stage/")+t.path),dst,expected);
                }
                Require(Eq(Actual(dst),expected),"Ошибка проверки: "+t.path);
                Say((remove?"Восстановлен: ":"Установлен: ")+t.path);
            }
            foreach(var t in managed)Require(Eq(Actual(In(g,t.path)),remove?t.stock:t.translated),"Ошибка итоговой проверки: "+t.path);
            if(remove){Marker(b,"RESTORED");if(register)Unregister(b);RemoveRootUninstaller(g,b);}
            else{PublishUninstaller(g,b);Marker(b,"INSTALLED");if(register)Register(g,b);}
            Marker(tx,"COMMITTED");Say("Готово. Предыдущие файлы сохранены: "+tx);
        }catch(Exception e){
            try{
                foreach(var t in changed.AsEnumerable().Reverse()){
                    Closed();var dst=In(g,t.path);var now=Actual(dst);string wanted=previous[t.path];string target=remove?t.stock:t.translated;
                    Require(Eq(now,wanted)||Eq(now,target),"Файл изменён извне: "+t.path);
                    if(!Eq(now,wanted)){if(wanted==null)File.Delete(dst);else ReplaceVerified(In(tx,"before/"+SnapshotRelative(t.path)),dst,wanted);}
                    Require(Eq(Actual(dst),wanted),"Ошибка отката: "+t.path);
                }
                Marker(b,previousState);Marker(tx,"ROLLED_BACK");Say("Предыдущие файлы восстановлены.");
            }catch(Exception rollback){Say("Откат остановлен: "+rollback.Message+"; предыдущие файлы: "+tx);}
            throw new InvalidOperationException(e.Message+"; предыдущие файлы: "+tx,e);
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
    static string DefaultGame(){foreach(var drive in DriveInfo.GetDrives().Where(x=>x.DriveType==DriveType.Fixed)){foreach(var rel in new[]{@"SteamLibrary\steamapps\common\Yakuza 3",@"Program Files (x86)\Steam\steamapps\common\Yakuza 3",@"Steam\steamapps\common\Yakuza 3"}){var p=Path.Combine(drive.RootDirectory.FullName,rel);if(File.Exists(Path.Combine(p,"Yakuza3.exe")))return p;}}return "";}
    static string FindBackup(string p){var b=ActiveBackup(Game(p));Require(b!=null,"Нет активной резервной копии русификатора.");return b;}
    static string OwnBackup(){return Path.GetDirectoryName(Exe);}
    static bool IsOwnBackup(){var b=OwnBackup();var parent=Directory.GetParent(b);return parent!=null&&(Eq(parent.Name,"Yakuza3-RU-Backup")||Eq(parent.Name,"Yui-Russian-Backup"))&&MatchesBackupManifest(In(b,"manifest.json"));}
    static string OwnGame(){return Directory.GetParent(Directory.GetParent(OwnBackup()).FullName).FullName;}
    [STAThread] public static int Main(string[] a){try{if(a.Length>0){log=Console.WriteLine;switch(a[0]){case "--inspect":Require(a.Length==2,"--inspect GAME");string active;Say(Inspect(a[1],out active));Say(active??"");return 0;case "--repair":Require(a.Length==2,"--repair GAME");string repairBackup;Require(Inspect(a[1],out repairBackup)!="CLEAN","Перевод не установлен.");Maintain(a[1],repairBackup,false,true);return 0;case "--check":Require(a.Length==2,"--check GAME");Check(a[1]);return 0;case "--install":Require(a.Length==2,"--install GAME");Install(a[1],true);return 0;case "--restore":Require(a.Length==3,"--restore GAME BACKUP");Restore(a[1],a[2],true);return 0;case "--verify-installed":Require(a.Length==2,"--verify-installed GAME");var g=Game(a[1]);foreach(var t in M.targets)Require(Eq(Actual(In(g,t.path)),t.translated),"Не совпадает: "+t.path);Say("PASS: "+M.targets.Length+" файлов");return 0;default:return 2;}}
        Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
#if UNINSTALLER
        if(Eq(Path.GetFileName(Exe),RootUninstallerName)&&File.Exists(Path.Combine(OwnBackup(),"Yakuza3.exe"))){var g=Game(OwnBackup());var b=ActiveBackup(g);Require(b!=null,"Русификатор не установлен.");var target=ExistingBackupUninstaller(b);Require(File.Exists(target)&&Eq(Hash(target),Hash(Exe)),"Копия деинсталлятора не совпадает.");Process.Start(new ProcessStartInfo(target){WorkingDirectory=b,UseShellExecute=true});return 0;}Application.Run(IsOwnBackup()?new InstallerForm(true,OwnGame(),OwnBackup()):new InstallerForm(true,DefaultGame(),null));
#else
        Application.Run(new InstallerForm(false,StartupGame(),null));
#endif
        return 0;
    }catch(Exception e){if(a.Length>0)Console.Error.WriteLine(e.Message);else MessageBox.Show(VisibleText(e.Message),"Ошибка установки",MessageBoxButtons.OK,MessageBoxIcon.Error);return 2;}}
    // Maintenance wizard; installs and repairs only the manifest targets.
    sealed class InstallerForm:Form {
        bool uninstall,repair,maintenance,initialMaintenance; readonly bool uninstallOnly; string maintenanceStatus; RadioButton removeChoice; readonly string embeddedBackup; readonly System.Drawing.Image kiryu, city;
        string gamePath, backupPath; int page; bool busy, succeeded; string failure="";
        readonly Panel body; readonly Label heading, subhead, step; readonly Button back, next, cancel;
        TextBox location, details; Label progressText; ProgressStrip progress; Button detailButton; int count;
        readonly System.Drawing.Color navy=System.Drawing.Color.FromArgb(25,21,24), accent=System.Drawing.Color.FromArgb(190,38,47), grey=System.Drawing.Color.FromArgb(218,210,207);
        public InstallerForm(bool u,string g,string b) {
            uninstall=u;uninstallOnly=u; gamePath=g??""; embeddedBackup=b; backupPath=b; kiryu=LoadArt("kiryu.jpg"); city=LoadArt("kamurocho.jpg");
            Text=u?"Удаление русификатора":"Установка русификатора";
            Icon=System.Drawing.Icon.ExtractAssociatedIcon(Exe); MaximizeBox=false; AutoScaleMode=AutoScaleMode.Dpi; ClientSize=new System.Drawing.Size(880,550); MinimumSize=new System.Drawing.Size(840,570); StartPosition=FormStartPosition.CenterScreen;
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
            back.Click+=delegate{if(!busy&&page>0&&page<4){if(page==2&&location!=null)gamePath=location.Text;if(page==1){uninstall=uninstallOnly;repair=false;ShowPage(2);}else if(page==3){ShowPage(maintenance&&!uninstallOnly?1:2);}else ShowPage(0);}};next.Click+=async delegate{await GoNext();};cancel.Click+=delegate{if(!busy)Close();};
            FormClosing+=delegate(object o,FormClosingEventArgs e){if(busy){e.Cancel=true;MessageBox.Show("Операция выполняется. Дождитесь завершения.",Text,MessageBoxButtons.OK,MessageBoxIcon.Information);}};
            AcceptButton=next;CancelButton=cancel;if(!uninstallOnly){try{if(MayHaveInstalled(gamePath)){maintenanceStatus=Inspect(gamePath,out backupPath);if(backupPath!=null){gamePath=Root(gamePath);maintenance=true;initialMaintenance=true;ShowPage(1);return;}}}catch{maintenance=false;initialMaintenance=false;backupPath=null;}}ShowPage(0);
        }
        Button Nav(string text,bool primary){var b=new Button{Text=text,Width=132,Height=39,Margin=new Padding(6,0,0,0),UseVisualStyleBackColor=false,FlatStyle=FlatStyle.Flat,ForeColor=System.Drawing.Color.White,BackColor=System.Drawing.Color.FromArgb(56,48,53),Font=new System.Drawing.Font("Segoe UI Semibold",10)};b.FlatAppearance.BorderColor=System.Drawing.Color.FromArgb(88,74,79);b.FlatAppearance.BorderSize=1;if(primary){b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;b.BackColor=accent;b.ForeColor=System.Drawing.Color.White;}return b;}
        Label Para(string text,int height,bool bold=false){return new Label{Text=text,Dock=DockStyle.Top,Height=height,Font=new System.Drawing.Font("Segoe UI",bold?14:11,bold?System.Drawing.FontStyle.Bold:System.Drawing.FontStyle.Regular),ForeColor=bold?System.Drawing.Color.FromArgb(255,244,232):grey,Padding=new Padding(0,0,0,6),TextAlign=System.Drawing.ContentAlignment.TopLeft};}
        static System.Drawing.Image LoadArt(string name){using(var m=new MemoryStream(Resource(name)))using(var image=System.Drawing.Image.FromStream(m)){return new System.Drawing.Bitmap(image);}}
        static void Cover(System.Drawing.Graphics g,System.Drawing.Image img,System.Drawing.Rectangle rect,float horizontal){if(rect.Width<1||rect.Height<1)return;float scale=Math.Max((float)rect.Width/img.Width,(float)rect.Height/img.Height);float sw=rect.Width/scale,sh=rect.Height/scale;float sx=(img.Width-sw)*horizontal,sy=(img.Height-sh)*.5f;g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;g.DrawImage(img,rect,new System.Drawing.RectangleF(sx,sy,sw,sh),System.Drawing.GraphicsUnit.Pixel);}
        void PaintBanner(Panel panel,System.Drawing.Graphics g){var w=panel.ClientSize.Width;var h=panel.ClientSize.Height;if(w<1||h<5)return;var rect=new System.Drawing.Rectangle(Math.Max(0,w-350),0,Math.Min(350,w),h);Cover(g,city,rect,.53f);using(var fade=new System.Drawing.Drawing2D.LinearGradientBrush(rect,navy,System.Drawing.Color.FromArgb(75,23,18,19),System.Drawing.Drawing2D.LinearGradientMode.Horizontal))g.FillRectangle(fade,rect);using(var tint=new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(36,170,25,33)))g.FillRectangle(tint,rect);using(var red=new System.Drawing.SolidBrush(accent))g.FillRectangle(red,0,h-4,w,4);}
        void PaintHero(Panel panel,System.Drawing.Graphics g){int w=panel.ClientSize.Width,h=panel.ClientSize.Height;if(w<1||h<1)return;g.Clear(navy);Cover(g,kiryu,new System.Drawing.Rectangle(0,0,w,h),.50f);using(var red=new System.Drawing.SolidBrush(accent))g.FillRectangle(red,w-4,0,4,h);}
        void Hero(string title,string copy){body.Controls.Add(Para(copy,250));body.Controls.Add(Para(title,58,true));}
        void ShowPage(int n){page=n;body.SuspendLayout();body.Controls.Clear();location=null;details=null;progressText=null;progress=null;detailButton=null;
            step.Text="";step.Visible=false;back.Enabled=n>0&&n<4&&!busy;next.Enabled=!busy;cancel.Enabled=!busy;next.Text=n==3?(uninstall?"Удалить":repair?"Переустановить":"Установить"):n==5?"Готово":"Далее >";cancel.Text=n==5?"Закрыть":"Отмена";cancel.Visible=n!=5||!succeeded;back.Visible=n>0&&n<4&&!(n==1&&initialMaintenance);next.Visible=n!=4;
            var operation=uninstall?"Удаление":repair?"Переустановка":"Установка";
            switch(n){
              case 0: heading.Text="Добро пожаловать";subhead.Text="Русский перевод • Yakuza 3 Remastered";Hero(uninstall?"Мастер удаления перевода":"Мастер установки русского перевода",uninstall?"Мастер восстановит оригинальные ресурсы игры из проверенной резервной копии. Сохранения и исполняемый файл игры не будут изменены.\r\n\r\nЧтобы продолжить, нажмите «Далее».":"Этот мастер установит русский перевод для Yakuza 3 Remastered (Steam).\r\n\r\nПеред запуском игры выберите английский язык в её свойствах Steam.\r\n\r\nСохранения и EXE игры не изменяются. Перед установкой будет создана резервная копия.");break;
              case 1:
                heading.Text="Русификатор обнаружен";subhead.Text=maintenanceStatus=="INSTALLED"?"Перевод уже установлен":maintenanceStatus=="LEGACY"?"Обнаружена прежняя версия перевода":"Некоторые файлы перевода изменены или отсутствуют";
                removeChoice=new RadioButton{Text="Удалить русификатор",ForeColor=System.Drawing.Color.White,Dock=DockStyle.Top,Height=50,Font=new System.Drawing.Font("Segoe UI",11)};
                var reinstallChoice=new RadioButton{Text="Переустановить русификатор",ForeColor=System.Drawing.Color.White,Dock=DockStyle.Top,Height=50,Checked=true,Font=new System.Drawing.Font("Segoe UI",11)};
                body.Controls.Add(Para("Оригинальные файлы проверены. Перед изменениями текущие файлы будут сохранены отдельно. Сохранения и EXE игры не затрагиваются.",115));
                body.Controls.Add(removeChoice);body.Controls.Add(reinstallChoice);body.Controls.Add(Para("Выберите действие",48,true));break;
              case 2:heading.Text="Папка игры";subhead.Text="Выберите папку, где находится Yakuza3.exe";var pathRow=new TableLayoutPanel{Dock=DockStyle.Top,Height=46,ColumnCount=2,RowCount=1};pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,122));location=new TextBox{Text=gamePath,Dock=DockStyle.Fill,BackColor=System.Drawing.Color.FromArgb(48,42,46),ForeColor=System.Drawing.Color.White,BorderStyle=BorderStyle.FixedSingle,ReadOnly=uninstall&&embeddedBackup!=null,Margin=new Padding(0,6,9,0)};var browse=Nav("Обзор…",false);browse.Dock=DockStyle.Fill;browse.Margin=new Padding(0,4,0,4);browse.Enabled=!(uninstall&&embeddedBackup!=null);browse.Click+=delegate{using(var d=new FolderBrowserDialog()){d.Description="Выберите папку Yakuza 3 Remastered";if(Directory.Exists(location.Text))d.SelectedPath=location.Text;if(d.ShowDialog()==DialogResult.OK)location.Text=d.SelectedPath;}};pathRow.Controls.Add(location,0,0);pathRow.Controls.Add(browse,1,0);var hint=Para("Установщик проверит совместимость игры перед изменением файлов. Если папка не определилась автоматически, укажите её вручную.",90);body.Controls.Add(hint);body.Controls.Add(pathRow);body.Controls.Add(Para("Каталог Steam-версии",38,true));break;
              case 3:heading.Text="Всё готово";subhead.Text=operation+" русского перевода";body.Controls.Add(Para("Папка игры:\r\n"+gamePath+"\r\n\r\n"+(uninstall?"Будут возвращены оригинальные ресурсы. Текущие изменённые файлы сохранятся отдельно. Сохранения и EXE игры не затрагиваются.":repair?"Все 21 ресурс будут проверены и восстановлены из установщика. Исходная резервная копия сохранится.":"Будет заменён 21 ресурс, создана резервная копия и установлен деинсталлятор. Сохранения и EXE игры не затрагиваются.")+"\r\n\r\nНажмите «"+(uninstall?"Удалить":repair?"Переустановить":"Установить")+"», чтобы начать.",250));body.Controls.Add(Para("Подтверждение",42,true));break;
              case 4:
                heading.Text=uninstall?"Удаление русификатора":repair?"Переустановка русификатора":"Установка русификатора";subhead.Text="Проверка и обработка игровых ресурсов";
                progressText=Para("Подготовка файлов…",58,true);
                progress=new ProgressStrip{Dock=DockStyle.Top,Height=55,Maximum=uninstall?45:65};
                var gap=new Panel{Dock=DockStyle.Top,Height=18};
                details=new TextBox{Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill,Visible=false,Font=new System.Drawing.Font("Consolas",10),BackColor=System.Drawing.Color.FromArgb(26,23,27),ForeColor=grey,BorderStyle=BorderStyle.FixedSingle};
                body.Controls.Add(details);body.Controls.Add(Para(uninstall?"Не закрывайте окно до завершения удаления.":"Не закрывайте окно до завершения установки.",44));body.Controls.Add(gap);body.Controls.Add(progress);body.Controls.Add(progressText);cancel.Visible=false;break;
              case 5:heading.Text=succeeded?"Готово":"Операция остановлена";subhead.Text=succeeded?"Мастер завершил работу":"Проверьте указанную причину";Hero(succeeded?(uninstall?"Русский перевод удалён":"Русский перевод установлен"):"Не удалось завершить операцию",succeeded?(uninstall?"Оригинальные файлы игры восстановлены и сверены.\r\n\r\nНажмите «Готово», чтобы закрыть мастер.":"Все ресурсы русского перевода проверены. Вы можете запустить игру через Steam.\r\n\r\nДля удаления используйте запись в списке установленных приложений или файл Uninstall-Russian.exe в папке игры.\r\n\r\nНажмите «Готово»."):failure);break;
            }body.ResumeLayout(true);
        }
        void Busy(bool on){busy=on;back.Enabled=!on&&page>0&&page<4;next.Enabled=!on;cancel.Enabled=!on;if(location!=null)location.Enabled=!on;}
        async Task GoNext(){if(busy)return;if(page==5){Close();return;}
            if(page==2){gamePath=location.Text;Busy(true);try{var g=gamePath;await Task.Run(()=>{log=delegate{};Setup.Closed();maintenanceStatus=Inspect(g,out backupPath);if(uninstallOnly){Require(backupPath!=null,"Русификатор не установлен.");if(embeddedBackup!=null)Require(Eq(embeddedBackup,backupPath),"Выбрана другая резервная копия.");}else if(maintenanceStatus=="CLEAN")Check(g);});gamePath=Root(gamePath);maintenance=backupPath!=null;initialMaintenance=false;uninstall=uninstallOnly;repair=false;Busy(false);ShowPage(maintenance&&!uninstallOnly?1:3);}catch(Exception e){Busy(false);MessageBox.Show(VisibleText(e.Message),"Проверка папки игры",MessageBoxButtons.OK,MessageBoxIcon.Warning);}return;}
            if(page==1){uninstall=removeChoice.Checked;repair=!uninstall;ShowPage(3);return;}
            if(page==3){await RunOperation();return;}ShowPage(2);}
        async Task RunOperation(){count=0;succeeded=false;failure="";ShowPage(4);Busy(true);var g=gamePath;var b=backupPath;log=delegate(string s){if(!IsDisposed)BeginInvoke((Action)(()=>{if(page!=4||progress==null||details==null||progressText==null)return;details.AppendText(VisibleText(s)+Environment.NewLine);if(s.StartsWith("Резервная копия:"))progressText.Text="Создание резервной копии…";else if(s.StartsWith("Подготовлен:"))progressText.Text="Проверка файлов перевода…";else if(s.StartsWith("Установлен:"))progressText.Text="Установка русификатора…";else if(s.StartsWith("Восстановлен:"))progressText.Text="Восстановление оригиналов…";if(s.StartsWith("Резервная копия:")||s.StartsWith("Подготовлен:")||s.StartsWith("Установлен:")||s.StartsWith("Восстановлен:"))progress.Value=Math.Min(progress.Maximum-1,++count);}));};try{await Task.Run(()=>{if(maintenance)Maintain(g,b,uninstall,true);else Install(g,true);});succeeded=true;}catch(Exception e){failure=VisibleText(e.Message)+"\r\n\r\nЕсли операция была прервана после подготовки, резервная копия находится в папке Yakuza3-RU-Backup.";}finally{Busy(false);ShowPage(5);}}
    }
    sealed class ProgressStrip:Control{
        int max=65,val;public int Maximum{get{return max;}set{max=Math.Max(1,value);Invalidate();}}public int Value{get{return val;}set{val=Math.Max(0,Math.Min(max,value));Invalidate();}}
        public ProgressStrip(){DoubleBuffered=true;SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer,true);}
        protected override void OnPaint(PaintEventArgs e){base.OnPaint(e);var g=e.Graphics;var w=ClientSize.Width;if(w<2)return;int h=13;var track=new System.Drawing.Rectangle(0,29,w,h);using(var b=new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(69,60,66)))g.FillRectangle(b,track);int fill=(int)((long)w*val/max);if(fill>0)using(var b=new System.Drawing.Drawing2D.LinearGradientBrush(new System.Drawing.Rectangle(0,29,fill,h),System.Drawing.Color.FromArgb(160,27,42),System.Drawing.Color.FromArgb(235,77,64),System.Drawing.Drawing2D.LinearGradientMode.Horizontal))g.FillRectangle(b,0,29,fill,h);using(var f=new System.Drawing.Font("Segoe UI Semibold",15))using(var b=new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(255,235,219)))g.DrawString((val*100/max).ToString()+"%",f,b,0,0);}
    }
    sealed class Slice:Stream{readonly Stream source;readonly long start,len;long pos;public Slice(Stream s,long a,long n){source=s;start=a;len=n;}public override bool CanRead{get{return true;}}public override bool CanSeek{get{return true;}}public override bool CanWrite{get{return false;}}public override long Length{get{return len;}}public override long Position{get{return pos;}set{Seek(value,SeekOrigin.Begin);}}public override int Read(byte[] b,int off,int count){source.Position=start+pos;int n=source.Read(b,off,(int)Math.Min(count,len-pos));pos+=n;return n;}public override long Seek(long x,SeekOrigin o){long p=o==SeekOrigin.Begin?x:o==SeekOrigin.Current?pos+x:len+x;if(p<0||p>len)throw new IOException("ZIP offset out of range");return pos=p;}public override void Flush(){}public override void SetLength(long x){throw new NotSupportedException();}public override void Write(byte[] b,int o,int c){throw new NotSupportedException();}protected override void Dispose(bool d){if(d)source.Dispose();base.Dispose(d);}}
}
