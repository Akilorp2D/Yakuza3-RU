[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$LegacyInstallerSource,[Parameter(Mandatory=$true)][string]$R3InstallerSource,[Parameter(Mandatory=$true)][string]$Out)
$ErrorActionPreference='Stop'
$q=[IO.Path]::GetFullPath($Out);$fixture=$q+'-PackageFixture'
if((Test-Path -LiteralPath $q) -or (Test-Path -LiteralPath $fixture)){throw 'New QA output folders required'}
python -B -X utf8 (Join-Path $PSScriptRoot 'Test-PackageEditions.py') --out $fixture
if($LASTEXITCODE -ne 0){throw 'packaging synthetic fixture failed'}
& (Join-Path $PSScriptRoot 'Run-FinalNameAuditSynthetic.ps1') -LegacyInstallerSource $LegacyInstallerSource -R3InstallerSource $R3InstallerSource -PackagingFixture $fixture -Out $q
