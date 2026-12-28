[CmdletBinding()]
param(
 [ValidateSet('install','restore','test','status')][string]$Mode='status',
 [string]$Game='C:\Games\Yakuza 3',
 [string]$Work='C:\Yakuza3-Work\Proofread-Side183-Backup'
)
$ErrorActionPreference='Stop'
& py -3.14 -X utf8 -B (Join-Path $PSScriptRoot 'switch.py') $Mode --game $Game --work $Work
if($LASTEXITCODE -ne 0){throw "Side story editorial patch stopped: $LASTEXITCODE"}
