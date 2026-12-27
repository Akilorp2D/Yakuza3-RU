[CmdletBinding()]
param(
 [ValidateSet('install','restore','test','status')][string]$Mode='status',
 [string]$Game='E:\SteamLibrary\steamapps\common\Yakuza 3',
 [string]$Work='E:\SteamLibrary\Yui-Yakuza3-Test\Proofread-Side183-Backup'
)
$ErrorActionPreference='Stop'
& py -3.14 -X utf8 -B (Join-Path $PSScriptRoot 'switch.py') $Mode --game $Game --work $Work
if($LASTEXITCODE -ne 0){throw "Side story editorial patch stopped: $LASTEXITCODE"}
