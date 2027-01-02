[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$Setup13,
 [Parameter(Mandatory=$true)][string]$Uninstaller13,
 [Parameter(Mandatory=$true)][string]$Setup12,
 [Parameter(Mandatory=$true)][string]$Stock,
 [Parameter(Mandatory=$true)][string]$Out
)
$ErrorActionPreference='Stop'
$p=Split-Path -Parent $PSScriptRoot;$q=[IO.Path]::GetFullPath($Out)
if(Test-Path -LiteralPath $q){throw 'New QA folder required'}
$stockRoot=[IO.Path]::GetFullPath($Stock)
if($q.StartsWith($stockRoot+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase) -or $q -eq $stockRoot){throw 'QA output cannot be in stock folder'}
New-Item -ItemType Directory -Path $q | Out-Null
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $csc /nologo /target:exe /platform:anycpu /codepage:65001 /r:System.dll /r:System.Core.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll ("/out:$q\DualEditionTest.exe") "$PSScriptRoot\DualEditionTest.cs"
if ($LASTEXITCODE -ne 0){throw 'dual test compile'}
& "$q\DualEditionTest.exe" ([IO.Path]::GetFullPath($Setup13)) ([IO.Path]::GetFullPath($Uninstaller13)) ([IO.Path]::GetFullPath($Setup12)) "$p\manifest.json" "$p\manifest-polivanov.json" $stockRoot $q
if ($LASTEXITCODE -ne 0){throw 'full-size dual edition test failed'}
