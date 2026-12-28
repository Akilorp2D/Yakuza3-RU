# Сборка установщика 1.1

Для разработчиков: Windows, PowerShell 7, компилятор C# из .NET Framework 4.x. Для самостоятельного формирования разностных патчей также нужен Python 3.11 или новее.

- Installer — актуальные исходники установщика, деинсталлятора, оформление, тесты, манифест и контрольная сумма пакета.
- Tools — создание компактного пакета и статический анализ PE.
- Runtime — исходники исправлений во время игры. См. Runtime/BUILD.md.
- Localization — таблицы перевода, исходники графики и рецепты подготовки ресурсов.
- screenshots — демонстрация перевода.

## Сборка из проверенного пакета

Скачайте EXE версии 1.1 со страницы релиза и проверьте его SHA-256 по списку контрольных сумм. Из него можно извлечь точный встроенный пакет без запуска установщика. В PowerShell 7 из каталога репозитория:

~~~powershell
$setup = (Resolve-Path '<путь к Yakuza3_RU_Setup_1.1.exe>').Path
$work = '<отдельная рабочая папка>'
New-Item -ItemType Directory -Path $work -Force | Out-Null
if ((Get-FileHash -LiteralPath $setup).Hash -ne '228a6656ed5c4e0c0e50294cbbc940d0884a1b024627367d3e1ce5fcf39fd777') {
    throw 'Неверная контрольная сумма установщика'
}
$payload = Join-Path $work 'payload.zip'
$assembly = [Reflection.Assembly]::LoadFile($setup)
$stream = $assembly.GetManifestResourceStream('payload.zip')
$file = [IO.File]::Open($payload, [IO.FileMode]::CreateNew)
try { $stream.CopyTo($file) } finally { $file.Dispose(); $stream.Dispose() }
pwsh -File Installer/Build.ps1 -Payload $payload -Out (Join-Path $work 'Build')
~~~

Сборщик проверяет точный SHA-256 пакета из Installer/payload-lock.json. Встроенный манифест и код совпадают с опубликованной проверенной сборкой. Имя выходного EXE и внутренняя версия формата резервной копии сохранены для совместимости; готовый EXE релиза переименован в Yakuza3_RU_Setup_1.1.exe без изменения содержимого. Повторная компиляция может изменить SHA-256 из-за метаданных компиляции.

## Подготовка пакета с нуля

Требуются 19 точных оригинальных ресурсов английской Steam-версии и 21 утверждённый файл перевода (ручной архив 1.1). Полные оригинальные игровые файлы не включены в репозиторий. Из корня репозитория:

~~~text
python Tools/block_delta.py --stock <originals> --candidate <release-files> --manifest Installer/manifest.json --baseline-zip <manual.zip> --out <new-trial>
python Tools/repack_payload.py Installer/manifest.json <new-trial>/Yakuza3_RU_Compact_Prototype.zip <payload.zip>
pwsh -File Installer/Build.ps1 -Payload <payload.zip> -Out <new-output>
~~~

Манифест задаёт проверяемые размеры и хеши. Runtime и часть исторических рецептов перевода требуют первоначальных точных входных файлов; полное воспроизведение всего русификатора с нуля не подтверждено. Тесты установки и удаления выполняйте на отдельной копии игры.

Установщик не подписан. Функциональные проверки не заменяют независимый аудит безопасности; финальная сборка ожидает независимой проверки.