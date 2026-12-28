using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Globalization;
using System.Threading;
using System.Web.Script.Serialization;
using Microsoft.Win32;

public sealed class FileChange {
    public string location {get;set;}
    public string path {get;set;}
    public string before {get;set;}
    public string after {get;set;}
    public bool stockSnapshot {get;set;}
    public long beforeLength {get;set;}
    public long afterLength {get;set;}
}
public sealed class RegValue {
    public string name {get;set;}
    public string kind {get;set;}
    public string[] data {get;set;}
}
public sealed class RegState {
    public bool exists {get;set;}
    public RegValue[] values {get;set;}
}
public sealed class RegChange {
    public string role {get;set;}
    public RegState before {get;set;}
    public RegState after {get;set;}
}
public sealed class OperationJournal {
    public int format {get;set;}
    public string gamePath {get;set;}
    public string backupName {get;set;}
    public string transactionName {get;set;}
    public string manifestHash {get;set;}
    public bool register {get;set;}
    public bool fresh {get;set;}
    public bool remove {get;set;}
    public string previousState {get;set;}
    public string finalState {get;set;}
    public FileChange[] files {get;set;}
    public RegChange[] registry {get;set;}
}

public static partial class Setup {
    // All operations share a machine-wide lock; no pending-transaction check without it.
    sealed class OperationLock : IDisposable {
        readonly Mutex mutex;
        public OperationLock(){
            mutex=new Mutex(false,@"Global\Yakuza3RU.Installation.Transaction.v1");
            bool held=false;
            try{try{held=mutex.WaitOne(0);}catch(AbandonedMutexException){held=true;}
                Require(held,"Установщик или деинсталлятор уже выполняет операцию. Дождитесь его завершения.");
            }catch{mutex.Dispose();throw;}
        }
        public void Dispose(){try{mutex.ReleaseMutex();}finally{mutex.Dispose();}}
    }
    static IDisposable AcquireOperation(){return new OperationLock();}
    static List<string> PendingForUi(string p){using(AcquireOperation())return PendingTransactions(Game(p));}
    static void AtomicText(string path,string value) {
        var temp=path+".writing-"+Guid.NewGuid().ToString("N");
        try {
            using(var f=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
            using(var w=new StreamWriter(f,new UTF8Encoding(false))) {w.Write(value);w.Flush();f.Flush(true);}
            if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
        } finally {if(File.Exists(temp))File.Delete(temp);}
    }
    static void SafeSay(string s){try{Say(s);}catch{}}
    static string ReadState(string dir){var p=In(dir,"state.txt");return File.Exists(p)?File.ReadAllText(p).Trim():"";}
    static string RegPath(string role) {
        Require(role=="current"||role=="legacy","Неизвестная запись реестра.");
        return role=="current"?RegistryKey:LegacyRegistryKey;
    }
    static RegValue EncodeValue(string name,RegistryValueKind kind,object val) {
        string[] data;
        switch(kind){
            case RegistryValueKind.String:case RegistryValueKind.ExpandString:data=new[]{(string)val};break;
            case RegistryValueKind.MultiString:data=(string[])val;break;
            case RegistryValueKind.DWord:data=new[]{((int)val).ToString(CultureInfo.InvariantCulture)};break;
            case RegistryValueKind.QWord:data=new[]{((long)val).ToString(CultureInfo.InvariantCulture)};break;
            case RegistryValueKind.Binary:case RegistryValueKind.None:data=new[]{Convert.ToBase64String((byte[])val)};break;
            default:throw new InvalidOperationException("Неизвестный тип значения реестра.");
        }
        return new RegValue{name=name,kind=kind.ToString(),data=data};
    }
    static object DecodeValue(RegValue v) {
        var k=(RegistryValueKind)Enum.Parse(typeof(RegistryValueKind),v.kind);
        switch(k){
            case RegistryValueKind.String:case RegistryValueKind.ExpandString:return v.data.Single();
            case RegistryValueKind.MultiString:return v.data;
            case RegistryValueKind.DWord:return Int32.Parse(v.data.Single(),CultureInfo.InvariantCulture);
            case RegistryValueKind.QWord:return Int64.Parse(v.data.Single(),CultureInfo.InvariantCulture);
            case RegistryValueKind.Binary:case RegistryValueKind.None:return Convert.FromBase64String(v.data.Single());
            default:throw new InvalidOperationException("Неизвестный тип значения реестра.");
        }
    }
    static RegState CaptureReg(string role) {
        using(var k=Registry.CurrentUser.OpenSubKey(RegPath(role))) {
            if(k==null)return new RegState{exists=false,values=new RegValue[0]};
            Require(k.SubKeyCount==0,"В записи русификатора обнаружены неизвестные подразделы реестра.");
            return new RegState{exists=true,values=k.GetValueNames().OrderBy(x=>x,StringComparer.OrdinalIgnoreCase)
                .Select(x=>EncodeValue(x,k.GetValueKind(x),k.GetValue(x,null,RegistryValueOptions.DoNotExpandEnvironmentNames))).ToArray()};
        }
    }
    static bool ValueEquals(RegValue a,RegValue b){return a!=null&&b!=null&&Eq(a.name,b.name)&&a.kind==b.kind&&a.data.SequenceEqual(b.data);}
    static bool RegEquals(RegState a,RegState b){return a.exists==b.exists&&a.values.Length==b.values.Length&&a.values.All(v=>b.values.Any(w=>ValueEquals(v,w)));}
    static bool RegCompatible(RegState current,RegState before,RegState after) {
        if(!current.values.All(v=>before.values.Concat(after.values).Any(w=>ValueEquals(v,w))))return false;
        if(before.exists&&after.exists){
            if(!current.exists)return false;
            if(before.values.Where(v=>after.values.Any(w=>Eq(v.name,w.name))).Any(v=>!current.values.Any(w=>Eq(v.name,w.name))))return false;
        }
        return true;
    }
    static bool OwnReg(string role,string b) {
        using(var k=Registry.CurrentUser.OpenSubKey(RegPath(role)))return OwnRegistration(k,b);
    }
    static RegState ExpectedRegistration(string g,string b,RegState before){
            var values=before.values.ToDictionary(v=>v.name,StringComparer.OrdinalIgnoreCase);
            foreach(var v in new[]{
                EncodeValue("DisplayName",RegistryValueKind.String,"Yakuza 3 Remastered — русификатор"),
                EncodeValue("DisplayVersion",RegistryValueKind.String,M.version),
                EncodeValue("InstallLocation",RegistryValueKind.String,g),
                EncodeValue("UninstallString",RegistryValueKind.String,"\""+BackupUninstaller(b)+"\""),
                EncodeValue("NoModify",RegistryValueKind.DWord,1),EncodeValue("NoRepair",RegistryValueKind.DWord,1)
            })values[v.name]=v;
        return new RegState{exists=true,values=values.Values.ToArray()};
    }
    static RegChange[] PlanRegistry(string g,string b,bool remove,bool register) {
        if(!register)return new RegChange[0];
        var changes=new List<RegChange>();
        foreach(var role in new[]{"current","legacy"}) {
            var before=CaptureReg(role);bool own=OwnReg(role,b);
            if(remove||role=="legacy"){
                if(own)changes.Add(new RegChange{role=role,before=before,after=new RegState{exists=false,values=new RegValue[0]}});
                continue;
            }
            Require(!before.exists||own,"Запись удаления относится к другой установке русификатора. Ничего не изменено.");
            changes.Add(new RegChange{role=role,before=before,after=ExpectedRegistration(g,b,before)});
        }
        return changes.ToArray();
    }
    static void WriteReg(string role,RegState state) {
        string key=RegPath(role);
        if(!state.exists){
            using(var k=Registry.CurrentUser.OpenSubKey(key))if(k!=null)Require(k.SubKeyCount==0,"Неизвестные подразделы реестра.");
            Registry.CurrentUser.DeleteSubKey(key,false);
        }else using(var k=Registry.CurrentUser.CreateSubKey(key)){
            Require(k.SubKeyCount==0,"Неизвестные подразделы реестра.");
            foreach(var name in k.GetValueNames())if(!state.values.Any(v=>Eq(v.name,name)))k.DeleteValue(name,false);
            foreach(var v in state.values)k.SetValue(v.name,DecodeValue(v),(RegistryValueKind)Enum.Parse(typeof(RegistryValueKind),v.kind));
        }
        Require(RegEquals(CaptureReg(role),state),"Не удалось проверить запись реестра.");
    }
    static void CheckMaintenanceDll(string g,string actual){
        var dll=M.targets.Single(t=>Eq(t.path,"dinput8.dll"));
        Require(actual==null||Eq(actual,dll.translated)||Eq(actual,"b84f806711ca5d89e8717894f70d9d98d83c2541a0908f52a3aadc550baf16fe"),
            "Обнаружена неизвестная dinput8.dll. Возможно, она принадлежит другому моду. Автоматическое изменение отменено: "+In(g,dll.path));
    }
    static string Destination(string g,string b,FileChange c) {
        Require(c.location=="game"||c.location=="backup","Неизвестное расположение файла транзакции.");
        bool allowed=c.location=="backup"?Eq(c.path,"Yakuza3_RU_Uninstall.exe"):
            M.targets.Any(t=>Eq(t.path,c.path))||new[]{RootUninstallerName,"YuiRuntime.ini","YuiRuntime.log","Yakuza3RU.log"}.Any(x=>Eq(x,c.path));
        Require(allowed,"Неизвестный файл транзакции: "+c.path);
        return In(c.location=="game"?g:b,c.path);
    }
    static string Snapshot(string b,string tx,FileChange c) {
        if(c.stockSnapshot){
            var t=M.targets.SingleOrDefault(x=>Eq(x.path,c.path));
            Require(c.location=="game"&&t!=null&&t.stock!=null&&Eq(c.before,t.stock),"Неверный оригинал транзакции.");
            return In(b,"original/"+c.path);
        }
        return In(tx,"before/"+c.location+"/"+c.path);
    }
    static string Digest(byte[] bytes) {
        using(var h=System.Security.Cryptography.SHA256.Create())return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
    }
    static long Size(string file){return File.Exists(file)?new FileInfo(file).Length:0;}
    static long RequiredSpace(long backups,long stage,long largest) {
        Require(backups>=0&&stage>=0&&largest>=0,"Некорректный расчёт места.");
        return checked(backups+stage+largest+64L*1024*1024);
    }
    static void NeedSpace(string g,long need){
        var free=new DriveInfo(Path.GetPathRoot(g)).AvailableFreeSpace;
        Require(free>=need,"Недостаточно места: необходимо "+((need+1048575)/1048576)+" МиБ, доступно "+(free/1048576)+" МиБ.");
    }
    static FileChange Entry(string g,string b,string location,string path,string after,bool stockSnapshot=false) {
        var c=new FileChange{location=location,path=path,after=after,stockSnapshot=stockSnapshot};
        var dst=Destination(g,b,c);c.before=Actual(dst);c.beforeLength=Size(dst);return c;
    }
    static OperationJournal Plan(string g,string b,bool fresh,bool remove,bool register,byte[] uninstaller) {
        var list=new List<FileChange>();
        foreach(var t in M.targets){
            var c=Entry(g,b,"game",t.path,remove?t.stock:t.translated,fresh&&t.stock!=null);
            if(fresh)Require(Compatible(t,c.before),"Исходный файл изменился: "+t.path);
            if(Eq(t.path,"dinput8.dll"))CheckMaintenanceDll(g,c.before);
            // Existing settings are user-editable. Never replace them on repair.
            if(!fresh&&!remove&&Eq(t.path,"Yakuza3RU.ini")&&c.before!=null)c.after=c.before;
            c.afterLength=c.after==null?0:Eq(c.before,c.after)?c.beforeLength:remove?Size(In(b,"original/"+t.path)):t.size;
            list.Add(c);
        }
        foreach(var name in new[]{"YuiRuntime.ini","YuiRuntime.log","Yakuza3RU.log"}){
            if(name=="Yakuza3RU.log"&&!remove)continue;
            var c=Entry(g,b,"game",name,null);
            if(c.before!=null)list.Add(c);
        }
        CheckRootUninstaller(g,fresh?null:b);
        var root=Entry(g,b,"game",RootUninstallerName,remove?null:Digest(uninstaller));
        root.afterLength=remove?0:uninstaller.Length;
        if(root.before!=null||root.after!=null)list.Add(root);
        if(!remove){var u=Entry(g,b,"backup","Yakuza3_RU_Uninstall.exe",Digest(uninstaller));u.afterLength=uninstaller.Length;list.Add(u);}
        return new OperationJournal{format=3,fresh=fresh,remove=remove,register=register,previousState=fresh?"PREPARING":ReadState(b),finalState=remove?"RESTORED":"INSTALLED",files=list.ToArray(),registry=PlanRegistry(g,b,remove,register)};
    }
    static bool Changed(FileChange c){return !Eq(c.before,c.after);}
    static bool ResourceStageNeeded(OperationJournal j){return !j.remove&&j.files.Any(c=>c.location=="game"&&Changed(c)&&M.targets.Any(t=>Eq(t.path,c.path))&&c.after!=null);}
    static bool ServiceStageNeeded(OperationJournal j){return !j.remove&&j.files.Any(c=>Changed(c)&&(c.location=="backup"||Eq(c.path,RootUninstallerName)));}
    static long PeakTransient(long[] before,long[] after){
        Require(before.Length==after.Length,"Некорректный расчёт места.");
        long cumulative=0,peak=0;
        for(int i=0;i<before.Length;i++){
            Require(before[i]>=0&&after[i]>=0,"Некорректный размер файла.");
            // Forward: new temporary copy plus cumulative growth. Reverse:
            // prefix[i] + old[i] is the same bound as prefix[i-1] + new[i].
            peak=Math.Max(peak,checked(cumulative+after[i]));
            cumulative=checked(cumulative+after[i]-before[i]);
            peak=Math.Max(peak,cumulative);
        }
        return peak;
    }
    static long PlanSpace(OperationJournal j,long uninstallerLength){
        long backups=j.files.Where(c=>c.before!=null&&(c.stockSnapshot||Changed(c))).Sum(c=>c.beforeLength);
        long stage=(ResourceStageNeeded(j)?M.targets.Sum(t=>t.size):0)+(ServiceStageNeeded(j)?uninstallerLength:0);
        var changed=j.files.Where(Changed).ToArray();
        return RequiredSpace(backups,stage,PeakTransient(changed.Select(x=>x.beforeLength).ToArray(),changed.Select(x=>x.afterLength).ToArray()));
    }
    static void PreflightSpace(string g,string b,OperationJournal j,byte[] uninstaller) {
        foreach(var c in j.files)Require(Size(Destination(g,b,c))==c.beforeLength,"Размер файла изменился: "+c.path);
        NeedSpace(g,PlanSpace(j,uninstaller.LongLength));
    }
    static string SourceFor(string b,string tx,OperationJournal j,FileChange c) {
        if(c.location=="backup"||Eq(c.path,RootUninstallerName))return In(tx,"uninstaller-stage.exe");
        return In(j.remove?b:tx,(j.remove?"original/":"stage/")+c.path);
    }
    static void SaveSnapshots(string g,string b,string tx,OperationJournal j) {
        foreach(var c in j.files) {
            var dst=Destination(g,b,c);
            Require(Eq(Actual(dst),c.before),"Файл изменился после проверки: "+c.path);
            if(c.before==null||(!Changed(c)&&!c.stockSnapshot))continue;
            var s=Snapshot(b,tx,c);
            if(!c.stockSnapshot)Copy(dst,s);
            Require(Eq(Actual(s),c.before),"Ошибка резервной копии: "+c.path);
            Say("Резервная копия: "+c.path);
        }
    }
    static void ChangeFile(string g,string b,string tx,OperationJournal j,FileChange c) {
        Closed();var dst=Destination(g,b,c);
        Require(Eq(Actual(dst),c.before),"Файл изменился: "+c.path);
        if(!Eq(c.before,c.after)){
            if(c.after==null)File.Delete(dst);
            else ReplaceVerified(SourceFor(b,tx,j,c),dst,c.after);
        }
        Require(Eq(Actual(dst),c.after),"Ошибка проверки: "+c.path);
        Say((j.remove?"Восстановлен: ":"Установлен: ")+c.path);
    }
    static void CleanStages(string tx) {
        // Only known stage files, never backups/snapshots or unrelated files.
        foreach(var t in M.targets)try{var p=In(tx,"stage/"+t.path);if(File.Exists(p))File.Delete(p);}catch(Exception e){SafeSay("Временный файл сохранён: "+e.Message);}
        try{var p=In(tx,"uninstaller-stage.exe");if(File.Exists(p))File.Delete(p);}catch(Exception e){SafeSay("Временный файл сохранён: "+e.Message);}
    }
    static bool ValidDigest(string h){return h==null||(h.Length==64&&h.All(c=>(c>='0'&&c<='9')||(c>='a'&&c<='f')||(c>='A'&&c<='F')));}
    static void ValidateRegState(RegState state,string b){
        Require(state!=null&&state.values!=null&&state.values.Length<=1024,"Неполный журнал реестра.");
        Require(state.values.All(v=>v!=null&&v.name!=null&&v.kind!=null&&v.data!=null&&v.data.All(x=>x!=null)),"Некорректное значение реестра.");
        Require(state.values.Select(v=>v.name).Distinct(StringComparer.OrdinalIgnoreCase).Count()==state.values.Length,"Повтор значения реестра.");
        Require(state.exists||state.values.Length==0,"Значения отсутствующей записи реестра.");
        foreach(var v in state.values){
            object decoded=DecodeValue(v);
            Require(ValueEquals(v,EncodeValue(v.name,(RegistryValueKind)Enum.Parse(typeof(RegistryValueKind),v.kind),decoded)),"Некорректный формат значения реестра.");
        }
        if(state.exists){
            var u=state.values.SingleOrDefault(v=>Eq(v.name,"UninstallString"));
            string quote=((char)34).ToString();
            Require(u!=null&&u.kind=="String"&&u.data.Length==1&&(Eq(u.data[0],quote+BackupUninstaller(b)+quote)||Eq(u.data[0],quote+In(b,"Yakuza3_Yui_Uninstall.exe")+quote)),"Журнал реестра относится к другой установке.");
        }
    }
    static void ValidateJournal(string g,string b,string tx,OperationJournal j) {
        Require(j!=null&&j.format==3&&j.files!=null&&j.registry!=null,"Неподдерживаемый или неполный журнал транзакции.");
        Require(IsBackupForGame(g,b)&&Eq(Path.GetDirectoryName(tx),b)&&Eq(j.gamePath,Root(g))&&Eq(j.backupName,Path.GetFileName(b))&&Eq(j.transactionName,Path.GetFileName(tx))&&MatchesBackupManifest(In(b,"manifest.json"))&&Eq(j.manifestHash,Hash(In(b,"manifest.json"))),"Журнал не относится к выбранной установке.");
        Require(j.previousState=="PREPARING"||j.previousState=="READY"||j.previousState=="INSTALLED","Некорректное предыдущее состояние.");
        Require(j.finalState=="RESTORED"||j.finalState=="INSTALLED","Некорректное конечное состояние.");
        Require(j.fresh==(j.previousState=="PREPARING")&&j.remove==(j.finalState=="RESTORED")&&!(j.fresh&&j.remove),"Несогласованный журнал.");
        var state=ReadState(b);
        Require(state==j.previousState||state==j.finalState||(j.fresh&&state=="ABORTED"),"Состояние резервной копии не совпадает с журналом.");
        Require(j.files.All(c=>c!=null&&c.location!=null&&c.path!=null),"Неполная запись файла.");
        Require(j.files.Select(c=>c.location+"/"+c.path).Distinct(StringComparer.OrdinalIgnoreCase).Count()==j.files.Length,"Повтор файла транзакции.");
        foreach(var t in M.targets)Require(j.files.Count(c=>c.location=="game"&&Eq(c.path,t.path))==1,"Неполный журнал ресурсов.");
        var root=j.files.SingleOrDefault(c=>c.location=="game"&&Eq(c.path,RootUninstallerName));
        var backupUn=j.files.SingleOrDefault(c=>c.location=="backup");
        Require(j.remove?backupUn==null:root!=null&&backupUn!=null,"Неполный журнал деинсталлятора.");
        if(!j.remove){
            Require(root.after!=null&&Eq(root.after,backupUn.after)&&root.afterLength==backupUn.afterLength,"Несогласованный деинсталлятор.");
            if(ServiceStageNeeded(j)){var stage=In(tx,"uninstaller-stage.exe");Require(Eq(Actual(stage),root.after)&&Size(stage)==root.afterLength,"Повреждён временный деинсталлятор.");}
            else Require(Eq(root.before,root.after)&&Eq(backupUn.before,backupUn.after),"Несогласованный неизменённый деинсталлятор.");
        }
        if(root!=null&&root.before!=null){
            string old=backupUn!=null&&backupUn.before!=null?backupUn.before:Actual(ExistingBackupUninstaller(b));
            // During recovery, the old legacy copy is still untouched if a new backup copy was absent.
            if(backupUn!=null&&backupUn.before==null)old=Actual(In(b,"Yakuza3_Yui_Uninstall.exe"));
            Require(Eq(root.before,old),"Исходные копии деинсталлятора не совпадают.");
        }
        foreach(var c in j.files){
            Destination(g,b,c);var snap=Snapshot(b,tx,c);
            Require(ValidDigest(c.before)&&ValidDigest(c.after)&&c.beforeLength>=0&&c.afterLength>=0&&(c.before!=null||c.beforeLength==0)&&(c.after!=null||c.afterLength==0),"Некорректный хеш или размер файла: "+c.path);
            var t=c.location=="game"?M.targets.SingleOrDefault(x=>Eq(x.path,c.path)):null;
            if(t!=null){
                Require(c.stockSnapshot==(j.fresh&&t.stock!=null),"Некорректный источник снимка: "+c.path);
                if(j.fresh)Require(Compatible(t,c.before),"Исходный ресурс не совпадает: "+c.path);
                if(Eq(t.path,"dinput8.dll"))CheckMaintenanceDll(g,c.before);
                bool keepIni=!j.remove&&!j.fresh&&Eq(t.path,"Yakuza3RU.ini")&&c.before!=null;
                var expected=j.remove?t.stock:keepIni?c.before:t.translated;
                long length=expected==null?0:keepIni?c.beforeLength:j.remove?Size(In(b,"original/"+t.path)):t.size;
                Require(Eq(c.after,expected)&&c.afterLength==length,"Неверный результат ресурса в журнале: "+c.path);
                if(j.remove&&t.stock!=null)Require(Eq(Actual(In(b,"original/"+t.path)),t.stock),"Повреждён оригинал: "+c.path);
            }else{
                Require(!c.stockSnapshot,"Некорректный источник служебного снимка.");
                if(c.location=="backup")Require(!j.remove&&Eq(c.path,"Yakuza3_RU_Uninstall.exe"),"Неожиданный служебный файл.");
                else if(Eq(c.path,RootUninstallerName))Require(j.remove?c.before!=null&&c.after==null:!j.fresh||c.before==null,"Неверный корневой деинсталлятор.");
                else Require(c.before!=null&&c.after==null&&(j.remove||!Eq(c.path,"Yakuza3RU.log")),"Неверный дополнительный файл.");
            }
            if(c.before!=null&&(Changed(c)||c.stockSnapshot))Require(Eq(Actual(snap),c.before)&&Size(snap)==c.beforeLength,"Повреждён снимок: "+c.path);
            if(!Changed(c))Require(c.beforeLength==c.afterLength,"Неверный размер неизменённого файла.");
        }
        Require(j.registry.All(x=>x!=null&&x.role!=null)&&j.registry.Select(x=>x.role).Distinct().Count()==j.registry.Length,"Повтор или отсутствие записи реестра.");
        Require(j.register||j.registry.Length==0,"Неожиданные изменения реестра.");
        if(j.register&&!j.remove)Require(j.registry.Count(x=>x.role=="current")==1,"Отсутствует запись установки.");
        foreach(var x in j.registry){
            RegPath(x.role);ValidateRegState(x.before,b);ValidateRegState(x.after,b);
            if(j.remove||x.role=="legacy")Require(x.before.exists&&!x.after.exists,"Неверный план удаления регистрации.");
            else Require(RegEquals(x.after,ExpectedRegistration(g,b,x.before)),"Неверный план регистрации.");
        }
    }
    // The seal binds the exact persisted plan, including optional file and registry
    // entries. It detects accidental corruption, not coordinated malicious edits.
    // It is written before APPLYING; never regenerate it during recovery.
    static string SealJournal(string tx,OperationJournal j) {
        string json=new JavaScriptSerializer().Serialize(j);
        AtomicText(In(tx,"journal.json"),json);
        string digest=Digest(new UTF8Encoding(false).GetBytes(json));
        AtomicText(In(tx,"journal.sha256"),digest);
        return digest;
    }
    static OperationJournal ReadSealedJournal(string tx,string expectedDigest=null) {
        var file=In(tx,"journal.json");var seal=In(tx,"journal.sha256");
        Require(File.Exists(file)&&File.Exists(seal),
            "Невозможно подтвердить полный план операции: отсутствует журнал или контрольная сумма. Снимки сохранены: "+tx);
        var bytes=File.ReadAllBytes(file);
        var expected=File.ReadAllText(seal);
        Require(expected!=null&&ValidDigest(expected)&&Eq(Digest(bytes),expected)&&(expectedDigest==null||Eq(expectedDigest,expected)),
            "Невозможно подтвердить полный план операции: контрольная сумма журнала не совпадает. Снимки сохранены: "+tx);
        var j=new JavaScriptSerializer().Deserialize<OperationJournal>(new UTF8Encoding(false,true).GetString(bytes));
        Require(j!=null&&j.format==3&&j.files!=null&&j.registry!=null,"Неподдерживаемый или неполный журнал транзакции. Снимки сохранены: "+tx);
        return j;
    }
    static void Rollback(string g,string b,string tx,OperationJournal j) {
        Closed();ValidateJournal(g,b,tx,j);
        // All preconditions before the first rollback write.
        var undo=new List<FileChange>();
        foreach(var c in j.files){
            var dst=Destination(g,b,c);var now=Actual(dst);long length=Size(dst);
            Require((Eq(now,c.before)&&length==c.beforeLength)||(Eq(now,c.after)&&length==c.afterLength),"Файл изменён извне; откат остановлен: "+c.path);
            if(!Eq(now,c.before))undo.Add(c);
        }
        foreach(var x in j.registry)Require(RegCompatible(CaptureReg(x.role),x.before,x.after),"Запись реестра изменена извне; откат остановлен.");
        undo.Reverse();
        NeedSpace(g,RequiredSpace(0,0,PeakTransient(undo.Select(c=>Size(Destination(g,b,c))).ToArray(),undo.Select(c=>c.beforeLength).ToArray())));
        foreach(var c in j.files.Reverse()){
            Closed();var dst=Destination(g,b,c);var now=Actual(dst);
            Require(Eq(now,c.before)||Eq(now,c.after),"Файл изменён извне: "+c.path);
            if(!Eq(now,c.before)){if(c.before==null)File.Delete(dst);else ReplaceVerified(Snapshot(b,tx,c),dst,c.before);}
            Require(Eq(Actual(dst),c.before),"Ошибка отката: "+c.path);
        }
        foreach(var x in j.registry.Reverse()){
            var now=CaptureReg(x.role);Require(RegCompatible(now,x.before,x.after),"Запись реестра изменена извне.");
            if(!RegEquals(now,x.before))WriteReg(x.role,x.before);
        }
        Marker(b,j.fresh?"ABORTED":j.previousState);Marker(tx,"ROLLED_BACK");
        CleanStages(tx);SafeSay("Предыдущее состояние восстановлено: "+tx);
    }
    static string Execute(string g,string b,OperationJournal j,byte[] uninstaller) {
        var tx=In(b,"maintenance-"+Guid.NewGuid().ToString("N"));
        j.gamePath=Root(g);j.backupName=Path.GetFileName(b);j.transactionName=Path.GetFileName(tx);j.manifestHash=Hash(In(b,"manifest.json"));
        Directory.CreateDirectory(tx);
        Marker(tx,"PREPARING");
        try{
            SaveSnapshots(g,b,tx,j);
            if(ResourceStageNeeded(j))StagePayload(tx,b);
            if(ServiceStageNeeded(j))File.WriteAllBytes(In(tx,"uninstaller-stage.exe"),uninstaller);
            string sealedDigest=SealJournal(tx,j);
            // Use the verified on-disk plan, not an unchecked deserialization.
            j=ReadSealedJournal(tx,sealedDigest);
            ValidateJournal(g,b,tx,j);
            Marker(tx,"PREPARED");
            foreach(var c in j.files)Require(Eq(Actual(Destination(g,b,c)),c.before),"Файл изменился: "+c.path);
            foreach(var x in j.registry)Require(RegEquals(CaptureReg(x.role),x.before),"Запись реестра изменилась после проверки.");
            // Recheck the seal at the transition before the first game write.
            j=ReadSealedJournal(tx,sealedDigest);
            Marker(tx,"APPLYING");
        }catch(Exception e){
            // No game writes occur before APPLYING. Keep original/snapshots.
            if(ReadState(tx)!="APPLYING"){CleanStages(tx);try{Marker(tx,"PREPARATION_ABORTED");if(j.fresh)Marker(b,"ABORTED");}catch{}}
            throw new InvalidOperationException(e.Message+"; подготовка: "+tx,e);
        }
        try{
            foreach(var c in j.files)ChangeFile(g,b,tx,j,c);
            Say("Служебные файлы проверены.");
            foreach(var x in j.registry){
                Require(RegEquals(CaptureReg(x.role),x.before),"Запись реестра изменилась после проверки.");
                WriteReg(x.role,x.after);
            }
            Say("Регистрация проверена.");
            foreach(var c in j.files)Require(Eq(Actual(Destination(g,b,c)),c.after),"Ошибка итоговой проверки: "+c.path);
            foreach(var x in j.registry)Require(RegEquals(CaptureReg(x.role),x.after),"Ошибка итоговой регистрации.");
            Marker(b,j.finalState);Marker(tx,"COMMITTED");
        }catch(Exception e){
            try{Rollback(g,b,tx,ReadSealedJournal(tx));}
            catch(Exception rb){try{Marker(tx,"ROLLBACK_BLOCKED");}catch{}SafeSay("Откат остановлен: "+rb.Message+"; снимки: "+tx);}
            throw new InvalidOperationException(e.Message+"; снимки: "+tx,e);
        }
        CleanStages(tx);
        SafeSay("Готово. Предыдущие файлы, включая настройки, сохранены: "+tx);return tx;
    }
    static List<string> PendingTransactions(string g) {
        var list=new List<string>();
        foreach(var root in BackupRoots(g).Where(Directory.Exists))
        foreach(var b in Directory.GetDirectories(root)){
            NoLinks(b);
            foreach(var tx in Directory.GetDirectories(b,"maintenance-*")){
                NoLinks(tx);
                string state=ReadState(tx);
                if(state=="APPLYING"||state=="ROLLBACK_BLOCKED")list.Add(tx);
            }
        }
        return list;
    }
    static void RequireNoPending(string g){
        var pending=PendingTransactions(g);
        Require(pending.Count==0,"Обнаружена прерванная операция. Выберите папку игры и подтвердите восстановление в установщике. Снимки: "+String.Join("; ",pending));
    }
    public static void RecoverPending(string p,bool register){using(AcquireOperation())RecoverPendingLocked(p,register);}
    static void RecoverPendingLocked(string p,bool register){
        var g=Game(p);Closed();var pending=PendingTransactions(g);
        Require(pending.Count==1,"Для восстановления нужна ровно одна незавершённая операция.");
        var tx=pending[0];var b=Directory.GetParent(tx).FullName;
        Require(IsBackupForGame(g,b)&&MatchesBackupManifest(In(b,"manifest.json")),"Резервная копия не относится к этой игре.");
        // Old unsealed pending operations cannot be safely recovered by R5.
        // Leave the journal, state and snapshots untouched for explicit recovery.
        var j=ReadSealedJournal(tx);
        Require(register||j.registry.Length==0,"Для восстановления реестра требуется явное подтверждение.");
        Rollback(g,b,tx,j);
    }
    public static void Install(string p,bool register){using(AcquireOperation())InstallLocked(p,register);}
    static void InstallLocked(string p,bool register){
        VerifyManifest();var g=Game(p);Closed();
        using(var payload=OpenPayload())Require(payload.Entries.Count==M.targets.Length,"Архив перевода неполный.");
        Check(g);Require(ActiveBackup(g)==null,"Русификатор уже установлен; выберите переустановку.");
        var b=In(BackupBase(g),"1.0-"+Guid.NewGuid().ToString("N"));
        Require(!Directory.Exists(b),"Конфликт папки бэкапа.");
        var uninstaller=Resource("uninstaller.exe");
        var j=Plan(g,b,true,false,register,uninstaller);PreflightSpace(g,b,j,uninstaller);
        Directory.CreateDirectory(b);
        File.WriteAllBytes(In(b,"manifest.json"),ManifestBytes);Marker(b,"PREPARING");
        foreach(var t in M.targets.Where(x=>x.stock!=null)){
            var f=In(g,t.path);Require(Eq(Actual(f),t.stock),"Файл игры изменился: "+t.path);
            var backup=In(b,"original/"+t.path);Copy(f,backup);
            Require(Eq(Actual(backup),t.stock),"Ошибка копии: "+t.path);
        }
        Execute(g,b,j,uninstaller);
    }
    public static void Maintain(string p,string backup,bool remove,bool register){using(AcquireOperation())MaintainLocked(p,backup,remove,register);}
    static string MaintainLocked(string p,string backup,bool remove,bool register){
        VerifyManifest();Closed();var g=Game(p);var b=Root(backup);
        Require(Eq(ActiveBackup(g),b),"Состояние резервной копии изменилось.");ValidateBackup(g,b);
        CheckMaintenanceDll(g,Actual(In(g,"dinput8.dll")));
        var uninstaller=remove?new byte[0]:Resource("uninstaller.exe");
        var j=Plan(g,b,false,remove,register,uninstaller);PreflightSpace(g,b,j,uninstaller);
        return Execute(g,b,j,uninstaller);
    }
    // Cleanup is intentionally outside the reversible transaction. It is allowed
    // only after the actual committed removal has been independently rechecked.
    // Unknown files or any reparse point block cleanup before any removal.
    static bool GuidSuffix(string name,string prefix){
        Guid id;return name.StartsWith(prefix,StringComparison.Ordinal)&&Guid.TryParseExact(name.Substring(prefix.Length),"N",out id);
    }
    static void AddCleanupPath(string b,string path,HashSet<string> files,HashSet<string> dirs){
        var full=Path.GetFullPath(path);
        Require(full.StartsWith(b+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Путь очистки вне резервной папки.");
        NoLinks(full);files.Add(full);
        for(var d=Path.GetDirectoryName(full);!Eq(d,b);d=Path.GetDirectoryName(d)){Require(d!=null&&d.StartsWith(b+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Путь очистки вне резервной папки.");dirs.Add(d);}
    }
    static void SurveyCleanup(string dir,HashSet<string> allowedFiles,HashSet<string> allowedDirs,List<string> files,List<string> dirs){
        NoLinks(dir);
        foreach(var f in Directory.GetFiles(dir)){
            NoLinks(f);Require(allowedFiles.Contains(f),"Неизвестный файл в резервной папке: "+f);files.Add(f);
        }
        foreach(var d in Directory.GetDirectories(dir)){
            NoLinks(d);Require(allowedDirs.Contains(d),"Неизвестная папка в резервной копии: "+d);
            SurveyCleanup(d,allowedFiles,allowedDirs,files,dirs);dirs.Add(d);
        }
    }
    static void CleanupRestored(string g,string b,string committed){
        g=Game(g);b=Root(b);Closed();NoLinks(b);
        Require(IsBackupForGame(g,b)&&GuidSuffix(Path.GetFileName(b),"1.0-")&&ReadState(b)=="RESTORED","Резервная папка не подтверждена как восстановленная.");
        Require(Eq(Path.GetDirectoryName(committed),b)&&ReadState(committed)=="COMMITTED","Нет подтверждённой операции удаления.");
        var final=ReadSealedJournal(committed);
        Require(final.remove&&final.finalState=="RESTORED","Журнал не подтверждает удаление.");
        ValidateJournal(g,b,committed,final);
        foreach(var c in final.files)Require(Eq(Actual(Destination(g,b,c)),c.after),"Итоговый файл изменён: "+c.path);
        foreach(var x in final.registry)Require(RegEquals(CaptureReg(x.role),x.after),"Регистрация изменилась после восстановления.");
        Require(!OwnReg("current",b)&&!OwnReg("legacy",b),"Регистрация удаления не очищена.");
        RequireNoPending(g);
        var allowedFiles=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var allowedDirs=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        Action<string> add=p=>AddCleanupPath(b,p,allowedFiles,allowedDirs);
                foreach(var x in new[]{"manifest.json","state.txt"})add(In(b,x));
        var backupUn=ExistingBackupUninstaller(b);
        var rootBefore=final.files.SingleOrDefault(x=>x.location=="game"&&Eq(x.path,RootUninstallerName));
        Require(File.Exists(backupUn)&&rootBefore!=null&&Eq(Hash(backupUn),rootBefore.before),"Не удалось подтвердить принадлежность резервного деинсталлятора.");
        add(backupUn);
        foreach(var t in M.targets.Where(x=>x.stock!=null))add(In(b,"original/"+t.path));
        foreach(var tx in Directory.GetDirectories(b,"maintenance-*")){
            NoLinks(tx);Require(GuidSuffix(Path.GetFileName(tx),"maintenance-"),"Неизвестный каталог операции.");
            string state=ReadState(tx);
            Require(state=="COMMITTED"||state=="ROLLED_BACK","Сохранена незавершённая или неполная операция: "+tx);
            var j=ReadSealedJournal(tx);
            Require(Eq(j.gamePath,g)&&Eq(j.backupName,Path.GetFileName(b))&&Eq(j.transactionName,Path.GetFileName(tx))&&Eq(j.manifestHash,Hash(In(b,"manifest.json"))),"Чужой журнал в резервной папке.");
            foreach(var x in new[]{"journal.json","journal.sha256","state.txt"})add(In(tx,x));
            foreach(var c in j.files){
                Require(c!=null&&ValidDigest(c.before)&&ValidDigest(c.after),"Повреждённая запись журнала.");
                Destination(g,b,c);
                if(c.before!=null&&(Changed(c)||c.stockSnapshot)){
                    var snap=Snapshot(b,tx,c);Require(Eq(Actual(snap),c.before)&&Size(snap)==c.beforeLength,"Снимок изменён: "+c.path);add(snap);
                }
            }
            // Stage files must already have been deleted. Allow only empty
            // directories created for the known staging paths.
            foreach(var t in M.targets){
                var stage=In(tx,"stage/"+t.path);
                Require(!File.Exists(stage),"Временный файл ещё существует: "+stage);
                for(var d=Path.GetDirectoryName(stage);!Eq(d,tx);d=Path.GetDirectoryName(d))allowedDirs.Add(d);
            }
            allowedDirs.Add(tx);
        }
        var files=new List<string>();var dirs=new List<string>();
        SurveyCleanup(b,allowedFiles,allowedDirs,files,dirs);
        // No recursive delete. Recheck every path immediately before a single
        // file or empty directory is removed; never traverse an unknown link.
        foreach(var file in files.OrderBy(f=>Eq(f,In(b,"manifest.json"))||Eq(f,In(b,"state.txt"))?1:0)){
            NoLinks(file);File.Delete(file);
        }
        foreach(var dir in dirs){NoLinks(dir);Directory.Delete(dir,false);}
        NoLinks(b);Directory.Delete(b,false);
        var parent=Path.GetDirectoryName(b);NoLinks(parent);
        if(!Directory.EnumerateFileSystemEntries(parent).Any())Directory.Delete(parent,false);
    }
    // Return a cleanup warning only, after restoration is already committed.
    static string RemoveAndCleanup(string p,string backup,bool register){
        using(AcquireOperation()){
            var committed=MaintainLocked(p,backup,true,register);
            try{CleanupRestored(p,backup,committed);return null;}
            catch(Exception e){return "Оригинальные файлы восстановлены, но резервная папка не удалена полностью: "+VisibleText(e.Message);}
        }
    }

    public static void Restore(string p,string backup,bool register){Maintain(p,backup,true,register);}
}