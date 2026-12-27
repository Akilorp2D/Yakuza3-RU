[CmdletBinding()]
param(
  [ValidateSet('install','test','restore')][string]$Mode = 'test',
  [ValidateSet('both','hud','name')][string]$Feature = 'both',
  [string]$GameDir = 'E:\SteamLibrary\steamapps\common\Yakuza 3'
)
$ErrorActionPreference = 'Stop'
if ($Mode -in @('install','restore') -and (Get-Process -Name 'Yakuza3' -ErrorAction SilentlyContinue)) { throw 'Закрой игру перед установкой/откатом.' }
$py = Get-Command py -ErrorAction SilentlyContinue
$pyArgs = @("-3.14","-X","utf8","-B")
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue; $pyArgs = @("-X","utf8","-B") }
if (-not $py) { throw 'Python 3 не найден.' }
if ($Mode -eq 'install') {
  # Independent QA of the compiled Win64 call patcher and actual ANSI-to-Unicode queue.
  $manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'Manifest.json') -Raw | ConvertFrom-Json -AsHashtable
  $checks = @('qa/YuiRuntime_Hook_QA.exe')
  if ($Feature -in @('both','name')) { $checks += 'qa/YuiRuntime_Unicode_QA.exe' }
  foreach ($rel in $checks) {
    $path=Join-Path $PSScriptRoot $rel
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $manifest.files[$rel]) { throw 'Контрольная сумма теста не совпала.' }
    & $path
    if ($LASTEXITCODE -ne 0) { throw "Проверка Windows не пройдена: $rel, код $LASTEXITCODE. Игра не изменена." }
  }
}
& $py.Source @pyArgs (Join-Path $PSScriptRoot 'Runtime-Install.py') --game $GameDir --mode $Mode --feature $Feature
if ($LASTEXITCODE -ne 0) { throw "Операция остановлена: код $LASTEXITCODE" }
