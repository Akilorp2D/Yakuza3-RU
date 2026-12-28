[CmdletBinding()]
param(
 [Parameter(Mandatory)][string]$Baseline,
 [Parameter(Mandatory)][string]$StockEnglish,
 [Parameter(Mandatory)][string]$Output,
 [string]$Font=(Join-Path $env:WINDIR 'Fonts\arialbd.ttf'),
 [string]$Llvm='C:\Program Files\LLVM\bin'
)
$ErrorActionPreference='Stop'
$Root=$PSScriptRoot
$Baseline=[IO.Path]::GetFullPath($Baseline); $StockEnglish=[IO.Path]::GetFullPath($StockEnglish); $Output=[IO.Path]::GetFullPath($Output)
if(Test-Path -LiteralPath $Output){throw 'Use a new empty output directory, never the game directory.'}
New-Item -ItemType Directory -Path $Output | Out-Null
$env:PYTHONDONTWRITEBYTECODE='1'
function Invoke-Checked([string]$Exe,[string[]]$Arguments){ & $Exe @Arguments; if($LASTEXITCODE -ne 0){throw "Build failed: $Exe"} }
$py=(Get-Command python -ErrorAction Stop).Source
$assets=Join-Path $Root 'Assets';$rt=Join-Path $Root 'Runtime';$ru=Join-Path $Baseline 'data\minigame\karaoke_en_e.par'
Invoke-Checked $py @((Join-Path $assets 'build_hybrid_en.py'),'--stock-en',$StockEnglish,'--base-ru',$ru,'--out',$Output)
Invoke-Checked $py @((Join-Path $assets 'build_lyrics.py'),'--base-ru',$ru,'--font',$Font,'--out',$Output)
Invoke-Checked $py @((Join-Path $assets 'apply_text_deltas.py'),'--baseline',$Baseline,'--out',$Output)
Invoke-Checked (Join-Path $Llvm 'clang.exe') @('-target','x86_64-linux-gnu','-c',(Join-Path $rt 'karaoke.s'),'-o',(Join-Path $rt 'karaoke.o'))
Invoke-Checked (Join-Path $Llvm 'ld.lld.exe') @('-T',(Join-Path $rt 'link.ld'),'-o',(Join-Path $rt 'karaoke.elf'),(Join-Path $rt 'karaoke.o'))
Invoke-Checked (Join-Path $Llvm 'llvm-objcopy.exe') @('-O','binary','--only-section=.rx',(Join-Path $rt 'karaoke.elf'),(Join-Path $rt 'karaoke.bin'))
Invoke-Checked $py @((Join-Path $rt 'build_dll.py'),'--baseline-dll',(Join-Path $Baseline 'dinput8.dll'),'--out',$Output,'--llvm',$Llvm)
Invoke-Checked $py @((Join-Path $rt 'qa_native.py'),'--payload',$Output)
$preLog=Join-Path $Output 'dinput8-before-no-log.dll'
Move-Item -LiteralPath (Join-Path $Output 'dinput8.dll') -Destination $preLog
Invoke-Checked $py @((Join-Path $rt 'disable_logging.py'),'--input',$preLog,'--output',(Join-Path $Output 'dinput8.dll'))
Remove-Item -LiteralPath $preLog
$manifest=Get-Content -LiteralPath (Join-Path $Root 'QA\final-resource-sha256.json') -Raw | ConvertFrom-Json -AsHashtable
foreach($rel in $manifest.Keys){if((Get-FileHash -LiteralPath (Join-Path $Output $rel) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $manifest[$rel]){throw "Hash mismatch $rel"}}
Write-Host 'PASS: all five exact release resources reproduced.' -ForegroundColor Green
