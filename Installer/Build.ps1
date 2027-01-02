[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Payload,
 [Parameter(Mandatory=$true)][string]$PolivanovManifest,
 [Parameter(Mandatory=$true)][string]$PolivanovOverlay,
 [Parameter(Mandatory=$true)][string]$Stock,
 [Parameter(Mandatory=$true)][string]$Out)
$ErrorActionPreference='Stop'
$src=$PSScriptRoot;$payload=[IO.Path]::GetFullPath($Payload);$dest=[IO.Path]::GetFullPath($Out)
$altManifest=[IO.Path]::GetFullPath($PolivanovManifest);$overlay=[IO.Path]::GetFullPath($PolivanovOverlay);$stockRoot=[IO.Path]::GetFullPath($Stock)
if(!(Test-Path -LiteralPath $altManifest -PathType Leaf) -or !(Test-Path -LiteralPath $overlay -PathType Leaf)){throw 'Alternate manifest and overlay are required'}
if(!(Test-Path -LiteralPath $stockRoot -PathType Container)){throw 'Verified stock fixture is required'}
$history=@{'manifest-1.3-r22-recommended.json'='fa2ded6156fea1dfb9f7efbc634c9831f2305c222ee4a98358c47cd868aaba03';'manifest-1.3-r22-polivanov.json'='b8bc5c4100a8facd8011e622dcb9efe082db967231ac86bd2814034d13afc54b';'manifest-1.3-r21-recommended.json'='9373e9a00c4ff1df30ec9c5820792d6260027d4ac1babe6305b8090263a52f3c';'manifest-1.3-r21-polivanov.json'='74a53b402561c3f29a8b3f6d46392bb163126ad1d282a4e1d10d47d6d692eeef';'manifest-1.3-r4-recommended.json'='5866b3b0fb484adac866b5b2b8c1f73e636497833fda2083fe25e21d0a2ff304';'manifest-1.3-r4-polivanov.json'='9514d148a7f7963b5f3d33f90a7cca13c170ccbd380442817b887eeebf1d2134';'manifest-1.2-nolog.json'='5a97dd0e7215cd0ffcedd592d848029fc37014081d24b7ec231423d455afd21b';'manifest-1.3-r3-recommended.json'='0a8013064ee77d3827062c25bd8b54507b8061602af136b36c3b03f0d8e60764';'manifest-1.3-r3-polivanov.json'='db08803e432d7f520796cc3a4327e96925b6cc39d3b581dae70a44723666b9e1'}
foreach($entry in $history.GetEnumerator()){if((Get-FileHash -LiteralPath (Join-Path $src $entry.Key) -Algorithm SHA256).Hash -ne $entry.Value){throw "Historical manifest identity mismatch: $($entry.Key)"}}
$altLock=Get-Content -LiteralPath (Join-Path $src 'polivanov-payload-lock.json') -Raw|ConvertFrom-Json
if((Get-Item -LiteralPath $altManifest).Length -ne $altLock.manifest_bytes -or (Get-FileHash -LiteralPath $altManifest -Algorithm SHA256).Hash -ne $altLock.manifest_sha256){throw 'Alternate manifest identity mismatch; no output written'}
if((Get-Item -LiteralPath $overlay).Length -ne $altLock.overlay_bytes -or (Get-FileHash -LiteralPath $overlay -Algorithm SHA256).Hash -ne $altLock.overlay_sha256){throw 'Alternate overlay identity mismatch; no output written'}
if($dest.StartsWith($stockRoot+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase) -or $dest -eq $stockRoot){throw 'Output cannot be in stock fixture'}
if(Test-Path -LiteralPath $dest){throw 'Output directory must not exist'}
$lock=Get-Content -LiteralPath "$src\payload-lock.json" -Raw|ConvertFrom-Json
$m=Get-Content -LiteralPath "$src\manifest.json" -Raw|ConvertFrom-Json
if((Get-Item -LiteralPath "$src\manifest.json").Length -ne $lock.manifest_bytes -or (Get-FileHash -LiteralPath "$src\manifest.json" -Algorithm SHA256).Hash -ne $lock.manifest_sha256){throw 'Recommended manifest identity mismatch; no output written'}
if(!(Test-Path -LiteralPath $payload -PathType Leaf)){throw 'Verified payload is required'}
if((Get-Item -LiteralPath $payload).Length -ne $lock.size -or (Get-FileHash -LiteralPath $payload -Algorithm SHA256).Hash -ne $lock.sha256){throw 'Payload hash/size mismatch; no output written'}
python -B -X utf8 (Join-Path $src 'verify-editions.py') --base (Join-Path $src 'manifest.json') --legacy (Join-Path $src 'manifest-1.2-nolog.json') --alternate $altManifest --payload $payload --overlay $overlay --stock $stockRoot
if($LASTEXITCODE -ne 0){throw 'Edition validation failed; no output written'}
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
$common=@('/nologo','/target:winexe','/platform:anycpu','/optimize+','/codepage:65001','/r:System.dll','/r:System.Core.dll','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:System.Web.Extensions.dll',('/resource:'+(Join-Path $src 'manifest.json')+',manifest.json'),('/resource:'+(Join-Path $src 'manifest-1.1.json')+',manifest-1.1.json'),('/resource:'+(Join-Path $src 'manifest-1.2-original.json')+',manifest-1.2-original.json'),('/resource:'+(Join-Path $src 'manifest-1.2-nolog.json')+',manifest-1.2-nolog.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r3-recommended.json')+',manifest-1.3-r3-recommended.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r3-polivanov.json')+',manifest-1.3-r3-polivanov.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r4-recommended.json')+',manifest-1.3-r4-recommended.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r4-polivanov.json')+',manifest-1.3-r4-polivanov.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r21-recommended.json')+',manifest-1.3-r21-recommended.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r21-polivanov.json')+',manifest-1.3-r21-polivanov.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r22-recommended.json')+',manifest-1.3-r22-recommended.json'),('/resource:'+(Join-Path $src 'manifest-1.3-r22-polivanov.json')+',manifest-1.3-r22-polivanov.json'),('/resource:'+$altManifest+',manifest-polivanov.json'),('/resource:'+(Join-Path $src 'Theme-Art\kiryu.jpg')+',kiryu.jpg'),('/resource:'+(Join-Path $src 'Theme-Art\kamurocho.jpg')+',kamurocho.jpg'),('/resource:'+(Join-Path $src 'Theme-Art\GameRU.ico')+',GameRU.ico'),('/win32icon:'+(Join-Path $src 'Theme-Art\GameRU.ico')))
$un=Join-Path $dest 'Yakuza3_RU_Uninstall.exe'
$setup=Join-Path $dest 'Yakuza3_RU_Setup_1.3.exe'
& $csc @common '/define:UNINSTALLER' ('/out:'+$un) (Join-Path $src 'Installer.cs') (Join-Path $src 'Transactions.cs')
if($LASTEXITCODE -ne 0){throw 'Uninstaller compile failed'}
& $csc @common ('/resource:'+$un+',uninstaller.exe') ('/resource:'+$payload+',payload.zip') ('/resource:'+$overlay+',polivanov-overlay.zip') ('/out:'+$setup) (Join-Path $src 'Installer.cs') (Join-Path $src 'Transactions.cs')
if($LASTEXITCODE -ne 0){throw 'Installer compile failed'}
Get-FileHash -LiteralPath $setup,$un | Format-List Algorithm,Hash,Path
Get-Item -LiteralPath $setup,$un | Format-List Name,Length
