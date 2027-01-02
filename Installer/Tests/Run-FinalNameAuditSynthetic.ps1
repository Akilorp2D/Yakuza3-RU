[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$LegacyInstallerSource,[Parameter(Mandatory=$true)][string]$R3InstallerSource,[Parameter(Mandatory=$true)][string]$PackagingFixture,[Parameter(Mandatory=$true)][string]$Out)
$ErrorActionPreference='Stop'
$p=Split-Path -Parent $PSScriptRoot;$q=[IO.Path]::GetFullPath($Out);$d=[IO.Path]::GetFullPath($PackagingFixture)
if(Test-Path -LiteralPath $q){throw 'New QA folder required'}
python -B -X utf8 (Join-Path $PSScriptRoot 'make-final-name-audit-synthetic.py') --installer $p --legacy-installer $LegacyInstallerSource --r3-installer $R3InstallerSource --fixture $d --out $q
if ($LASTEXITCODE -ne 0){throw 'fixture source generation failed'}
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$common=@('/nologo','/target:winexe','/platform:anycpu','/optimize+','/codepage:65001','/r:System.dll','/r:System.Core.dll','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:System.Web.Extensions.dll',("/resource:$p\manifest-1.1.json,manifest-1.1.json"),("/resource:$p\manifest-1.2-original.json,manifest-1.2-original.json"),("/resource:$p\Theme-Art\kiryu.jpg,kiryu.jpg"),("/resource:$p\Theme-Art\kamurocho.jpg,kamurocho.jpg"),("/resource:$p\Theme-Art\GameRU.ico,GameRU.ico"))
$legacy=$common+@("/resource:$d\legacy.json,manifest.json")
$r3=$common+@("/resource:$d\prior-rec.json,manifest.json","/resource:$d\legacy.json,manifest-1.2-nolog.json","/resource:$d\prior-pol.json,manifest-polivanov.json")
$final=$common+@("/resource:$d\r4\manifest.json,manifest.json","/resource:$d\legacy.json,manifest-1.2-nolog.json","/resource:$d\r4\manifest-polivanov.json,manifest-polivanov.json","/resource:$d\prior-rec.json,manifest-1.3-r3-recommended.json","/resource:$d\prior-pol.json,manifest-1.3-r3-polivanov.json","/resource:$d\prior-rec.json,manifest-1.3-r4-recommended.json","/resource:$d\prior-pol.json,manifest-1.3-r4-polivanov.json")
& $csc @legacy '/define:UNINSTALLER' ("/out:$q\legacy-uninstall.exe") "$q\Legacy-Installer.cs" "$q\Legacy-Transactions.cs"
if ($LASTEXITCODE -ne 0){throw 'legacy uninstaller compile'}
& $csc @legacy ("/resource:$q\legacy-uninstall.exe,uninstaller.exe") ("/resource:$d\prior-payload.zip,payload.zip") ("/out:$q\legacy-setup.exe") "$q\Legacy-Installer.cs" "$q\Legacy-Transactions.cs"
if ($LASTEXITCODE -ne 0){throw 'legacy installer compile'}
& $csc @r3 '/define:UNINSTALLER' ("/out:$q\r3-uninstall.exe") "$q\R3-Installer.cs" "$q\R3-Transactions.cs"
if ($LASTEXITCODE -ne 0){throw 'R3 uninstaller compile'}
& $csc @r3 ("/resource:$q\r3-uninstall.exe,uninstaller.exe") ("/resource:$d\prior-payload.zip,payload.zip") ("/resource:$d\prior-overlay.zip,polivanov-overlay.zip") ("/out:$q\r3-setup.exe") "$q\R3-Installer.cs" "$q\R3-Transactions.cs"
if ($LASTEXITCODE -ne 0){throw 'R3 installer compile'}
& $csc @final '/define:UNINSTALLER' ("/out:$q\final-uninstall.exe") "$q\Final-Installer.cs" "$q\Final-Transactions.cs"
if ($LASTEXITCODE -ne 0){throw 'final uninstaller compile'}
& $csc @final ("/resource:$q\final-uninstall.exe,uninstaller.exe") ("/resource:$d\r4\payload.zip,payload.zip") ("/resource:$d\r4\polivanov-overlay.zip,polivanov-overlay.zip") ("/out:$q\final-setup.exe") "$q\Final-Installer.cs" "$q\Final-Transactions.cs"
if ($LASTEXITCODE -ne 0){throw 'final installer compile'}
foreach($test in 'DualEditionTest','DualRecoveryTest','DualRevisionMigrationTest'){
 & $csc /nologo /target:exe /platform:anycpu /codepage:65001 /r:System.dll /r:System.Core.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll ("/out:$q\$test.exe") "$PSScriptRoot\$test.cs"
 if($LASTEXITCODE -ne 0){throw "$test compile"}
}
& "$q\DualEditionTest.exe" "$q\final-setup.exe" "$q\final-uninstall.exe" "$q\legacy-setup.exe" "$d\r4\manifest.json" "$d\r4\manifest-polivanov.json" "$d\stock" $q
if ($LASTEXITCODE -ne 0){throw '1.2 migration test failed'}
& "$q\DualRecoveryTest.exe" "$q\final-setup.exe" "$q\final-uninstall.exe" "$d\r4\manifest.json" "$d\r4\manifest-polivanov.json" "$d\stock" "$q\RecoveryGame"
if ($LASTEXITCODE -ne 0){throw 'same-revision recovery test failed'}
& "$q\DualRevisionMigrationTest.exe" "$q\final-setup.exe" "$q\final-uninstall.exe" "$q\r3-setup.exe" "$d\r4\manifest.json" "$d\r4\manifest-polivanov.json" "$d\prior-rec.json" "$d\prior-pol.json" "$d\stock" $q
if ($LASTEXITCODE -ne 0){throw 'R3 migration/recovery test failed'}
