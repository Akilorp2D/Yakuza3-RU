[CmdletBinding()]
param([ValidateSet('Check','Install','Test','Restore')][string]$Mode='Check', [string]$Game='C:\Games\Yakuza 3', [string]$Backup='C:\Yakuza3-Work\Release-RC6-Backup')
$ErrorActionPreference='Stop'
& py -3.14 -X utf8 -B (Join-Path $PSScriptRoot 'update.py') --mode $Mode.ToLowerInvariant() --game $Game --backup $Backup
exit $LASTEXITCODE
