[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$OldZip,[Parameter(Mandatory=$true)][string]$OldManifest,[Parameter(Mandatory=$true)][string]$OutZip,[Parameter(Mandatory=$true)][string]$OutManifest)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$m=Get-Content -LiteralPath $OldManifest -Raw|ConvertFrom-Json
$z=[IO.Compression.ZipFile]::OpenRead([IO.Path]::GetFullPath($OldZip))
function HashBytes([byte[]]$bytes){$sha=[Security.Cryptography.SHA256]::Create();try{[Convert]::ToHexString($sha.ComputeHash($bytes)).ToLowerInvariant()}finally{$sha.Dispose()}}
function ReadEntry($e){$m=[IO.MemoryStream]::new();$s=$e.Open();try{$s.CopyTo($m);return ,$m.ToArray()}finally{$s.Dispose();$m.Dispose()}}
function PatchLiteral([byte[]]$b,[int]$offset,[string]$old,[string]$new,[Text.Encoding]$enc){
  [byte[]]$a=$enc.GetBytes($old);[byte[]]$v=$enc.GetBytes($new)
  if($v.Length -gt $a.Length){throw 'Replacement too long'}
  for($i=0;$i -lt $a.Length;$i++){if($b[$offset+$i] -ne $a[$i]){throw "Literal mismatch at $offset"}}
  $nullLen=$enc.GetByteCount([string][char]0)
  for($i=0;$i -lt $nullLen;$i++){if($b[$offset+$a.Length+$i] -ne 0){throw 'Expected terminated literal'}}
  [Array]::Clear($b,$offset,$a.Length);[Array]::Copy($v,0,$b,$offset,$v.Length)
}
try{
 $dll=$m.targets|Where-Object path -eq 'dinput8.dll';$ini=$m.targets|Where-Object path -eq 'YuiRuntime.ini'
 [byte[]]$d=ReadEntry ($z.GetEntry('dinput8.dll'));[byte[]]$c=ReadEntry ($z.GetEntry('YuiRuntime.ini'))
 if((HashBytes $d) -ne $dll.translated -or (HashBytes $c) -ne $ini.translated){throw 'Unexpected runtime source hashes'}
 PatchLiteral $d 18156 'YuiRuntime.log' 'Yakuza3RU.log' ([Text.Encoding]::Unicode)
 PatchLiteral $d 18186 'YuiRuntime.ini' 'Yakuza3RU.ini' ([Text.Encoding]::Unicode)
 PatchLiteral $d 18216 'YuiRuntime R7-4: initialize' 'Yakuza3RU: initialize' ([Text.Encoding]::ASCII)
 [byte[]]$newIni=[Text.Encoding]::UTF8.GetBytes(([Text.Encoding]::UTF8.GetString($c)).Replace('Yui Runtime R2 (managed)','Yakuza 3 RU (managed)'))
 $dll.translated=HashBytes $d;$dll.size=$d.Length;$ini.path='Yakuza3RU.ini';$ini.translated=HashBytes $newIni;$ini.size=$newIni.Length
 $out=[IO.Compression.ZipFile]::Open([IO.Path]::GetFullPath($OutZip),[IO.Compression.ZipArchiveMode]::Create)
 try{foreach($t in $m.targets){$new=$out.CreateEntry($t.path,[IO.Compression.CompressionLevel]::Optimal);$to=$new.Open();try{if($t.path -eq 'dinput8.dll'){$to.Write($d,0,$d.Length)}elseif($t.path -eq 'Yakuza3RU.ini'){$to.Write($newIni,0,$newIni.Length)}else{$from=$z.GetEntry($t.path).Open();try{$from.CopyTo($to)}finally{$from.Dispose()}}}finally{$to.Dispose()}}}finally{$out.Dispose()}
 $m|ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $OutManifest -Encoding utf8
}finally{$z.Dispose()}