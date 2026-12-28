[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Payload,[Parameter(Mandatory=$true)][string]$Out)
$ErrorActionPreference='Stop'
$src=$PSScriptRoot;$payload=[IO.Path]::GetFullPath($Payload);$dest=[IO.Path]::GetFullPath($Out)
if(Test-Path -LiteralPath $dest){throw 'Output directory must not exist'}
$lock=Get-Content -LiteralPath "$src\payload-lock.json" -Raw|ConvertFrom-Json
$m=Get-Content -LiteralPath "$src\manifest.json" -Raw|ConvertFrom-Json
if(!(Test-Path -LiteralPath $payload -PathType Leaf)){throw 'Verified payload is required'}
if((Get-Item -LiteralPath $payload).Length -ne $lock.size -or (Get-FileHash -LiteralPath $payload -Algorithm SHA256).Hash -ne $lock.sha256){throw 'Payload hash/size mismatch; no output written'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$z=[IO.Compression.ZipFile]::OpenRead($payload)
try {
 if($z.Entries.Count -ne $lock.entries -or $z.Entries.Count -ne $m.targets.Count){throw 'Unexpected entry count'}
 foreach($t in $m.targets){
  $name=if($t.stock){$t.path+'.delta'}else{$t.path}
  $entry=@($z.Entries|Where-Object {$_.FullName -ceq $name})
  if($entry.Count -ne 1){throw "Missing or duplicate entry: $name"}
  $f=$entry[0].Open()
  try{
   if($t.stock){
    $reader=[IO.BinaryReader]::new($f,[Text.Encoding]::UTF8,$true)
    try{if([Text.Encoding]::ASCII.GetString($reader.ReadBytes(4)) -cne 'Y3D1' -or $reader.ReadUInt64() -ne [uint64]$t.size){throw "Delta header mismatch: $name"}}finally{$reader.Dispose()}
   }else{
    $sha=[Security.Cryptography.SHA256]::Create()
    try{$h=[Convert]::ToHexString($sha.ComputeHash($f))}finally{$sha.Dispose()}
    if($entry[0].Length -ne $t.size -or $h -ne $t.translated){throw "File hash mismatch: $name"}
   }
  }finally{$f.Dispose()}
 }
}finally{$z.Dispose()}
New-Item -ItemType Directory -Path $dest|Out-Null
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$common=@('/nologo','/target:winexe','/platform:anycpu','/optimize+','/codepage:65001','/r:System.dll','/r:System.Core.dll','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:System.Web.Extensions.dll',('/resource:'+(Join-Path $src 'manifest.json')+',manifest.json'),('/resource:'+(Join-Path $src 'manifest-1.1.json')+',manifest-1.1.json'),('/resource:'+(Join-Path $src 'manifest-1.2-original.json')+',manifest-1.2-original.json'),('/resource:'+(Join-Path $src 'Theme-Art\kiryu.jpg')+',kiryu.jpg'),('/resource:'+(Join-Path $src 'Theme-Art\kamurocho.jpg')+',kamurocho.jpg'),('/resource:'+(Join-Path $src 'Theme-Art\GameRU.ico')+',GameRU.ico'),('/win32icon:'+(Join-Path $src 'Theme-Art\GameRU.ico')))
$un=Join-Path $dest 'Yakuza3_RU_Uninstall.exe'
$setup=Join-Path $dest 'Yakuza3_RU_Setup_1.2_Local.exe'
& $csc @common '/define:UNINSTALLER' ('/out:'+$un) (Join-Path $src 'Installer.cs') (Join-Path $src 'Transactions.cs')
if($LASTEXITCODE -ne 0){throw 'Uninstaller compile failed'}
& $csc @common ('/resource:'+$un+',uninstaller.exe') ('/resource:'+$payload+',payload.zip') ('/out:'+$setup) (Join-Path $src 'Installer.cs') (Join-Path $src 'Transactions.cs')
if($LASTEXITCODE -ne 0){throw 'Installer compile failed'}
Get-FileHash -LiteralPath $setup,$un | Format-List Algorithm,Hash,Path
Get-Item -LiteralPath $setup,$un | Format-List Name,Length
