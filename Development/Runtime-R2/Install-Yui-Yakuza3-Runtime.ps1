[CmdletBinding()]
param(
 [ValidateSet('install','test','restore')][string]$Mode = 'test',
 [string]$GameDir = 'E:\SteamLibrary\steamapps\common\Yakuza 3'
)
$ErrorActionPreference = 'Stop'
if (Get-Process -Name 'Yakuza3' -ErrorAction SilentlyContinue) { throw 'Закрой игру перед установкой/проверкой/откатом.' }
$py = Get-Command py -ErrorAction SilentlyContinue
$pyArgs = @('-3.14','-X','utf8','-B')
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue; $pyArgs = @('-X','utf8','-B') }
if (-not $py) { throw 'Python 3 не найден.' }
if ($Mode -eq 'install') {
 $manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'Manifest.json') -Raw | ConvertFrom-Json -AsHashtable
 foreach ($rel in @('qa/YuiRuntime_Hook_QA.exe','qa/YuiRuntime_Unicode_QA.exe','qa/YuiRuntime_Buttons_QA.exe')) {
  $path = Join-Path $PSScriptRoot $rel
  if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $manifest.files[$rel]) { throw 'Контрольная сумма теста не совпала.' }
  & $path
  if ($LASTEXITCODE -ne 0) { throw "Проверка Windows не пройдена: $rel, код $LASTEXITCODE. Игра не изменена." }
 }
}
& $py.Source @pyArgs (Join-Path $PSScriptRoot 'Runtime-Install.py') --game $GameDir --mode $Mode --backup (Join-Path $PSScriptRoot 'Backup')
if ($LASTEXITCODE -ne 0) { throw "Операция остановлена: код $LASTEXITCODE" }
