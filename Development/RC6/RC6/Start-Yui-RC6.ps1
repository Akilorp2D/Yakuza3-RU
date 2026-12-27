[CmdletBinding()]
param([ValidateSet('Check','Install','Test','Restore')][string]$Mode='Check', [string]$Game='E:\SteamLibrary\steamapps\common\Yakuza 3', [string]$Backup='E:\SteamLibrary\Yui-Yakuza3-Test\Release-RC6-Backup')
$ErrorActionPreference='Stop'
& py -3.14 -X utf8 -B (Join-Path $PSScriptRoot 'update.py') --mode $Mode.ToLowerInvariant() --game $Game --backup $Backup
exit $LASTEXITCODE
