# Сборка установщика 1.2

Требуется Windows, PowerShell 7 и компилятор C# из .NET Framework 4.x. Для самостоятельной подготовки ресурсов также нужны Python 3.11+ (для этапа караоке проверен 3.13) и инструменты, указанные в Runtime/Karaoke/README.md.

- Installer — установщик, деинсталлятор, оформление, тесты, манифест и контрольная сумма пакета.
- Tools — создание разностных патчей и вспомогательные утилиты.
- Runtime — исходники адаптации игры, включая Runtime/Karaoke.
- Localization — таблицы перевода, исходники графики и рецепты подготовки ресурсов.
- screenshots — демонстрация перевода.

## Сборка из проверенного пакета

Получите точный EXE 1.2 и убедитесь, что его SHA-256 совпадает с опубликованной контрольной суммой файла. Из него можно извлечь только встроенный архив без запуска установщика. В PowerShell 7 из каталога репозитория:

~~~powershell
$setup = (Resolve-Path '<путь к Yakuza3_RU_Setup_1.2.exe>').Path
$work = '<отдельная рабочая папка>'
New-Item -ItemType Directory -Path $work -Force | Out-Null
if ((Get-FileHash -LiteralPath $setup).Hash -ne 'aba98d7fc81d3d52194d3bd8cffcbe15b1102616506a603b72c412db4465b6bb') {
    throw 'Неверная контрольная сумма установщика'
}
$payload = Join-Path $work 'payload.zip'
$assembly = [Reflection.Assembly]::LoadFile($setup)
$stream = $assembly.GetManifestResourceStream('payload.zip')
$file = [IO.File]::Open($payload, [IO.FileMode]::CreateNew)
try { $stream.CopyTo($file) } finally { $file.Dispose(); $stream.Dispose() }
pwsh -File Installer/Build.ps1 -Payload $payload -Out (Join-Path $work 'Build')
~~~

Сборщик проверяет SHA-256 архива по Installer/payload-lock.json. Точная сборка включает 19 разностных патчей и 3 добавляемых файла. Внутренний номер сборки — 1.2; схема резервной копии сохранена; новый журнал формата 4 отдельно фиксирует манифест исполнителя, прежние подтверждённые журналы формата 3 распознаются для восстановления. Имя локального результата Yakuza3_RU_Setup_1.2_Local.exe отличается от распространяемого имени, но переименование не меняет байты. Повторная компиляция может изменить SHA-256 из-за метаданных компиляции.

## Подготовка пакета с нуля

Требуются оригинальные ресурсы своей английской Steam-версии (19 файлов) и 22 утверждённых файла перевода из ручного архива 1.2. Копии оригинальных игровых файлов не включены в исходники.

~~~text
python Tools/block_delta.py --stock <originals> --candidate <release-files> --manifest Installer/manifest.json --baseline-zip <manual-1.2.zip> --out <new-trial>
python Tools/repack_payload.py Installer/manifest.json <new-trial>/Yakuza3_RU_Compact_Prototype.zip <payload.zip>
~~~

Первый шаг проверяет каждый исходный и целевой SHA-256 и восстанавливает все дисковые файлы из патчей для независимой сверки. Повторно созданный ZIP может отличаться от точного опубликованного пакета (например, метаданными архива). Только после проверки всех 22 восстановленных файлов сформируйте локальный payload-lock.json с размером, SHA-256 нового архива и количеством entries=22:

~~~powershell
$payload = (Resolve-Path '<путь к новому payload.zip>').Path
@{
    size = (Get-Item -LiteralPath $payload).Length
    sha256 = (Get-FileHash -LiteralPath $payload -Algorithm SHA256).Hash.ToLowerInvariant()
    entries = 22
} | ConvertTo-Json | Set-Content Installer/payload-lock.json -Encoding UTF8
pwsh -File Installer/Build.ps1 -Payload $payload -Out '<отдельная новая папка>'
~~~

Это альтернативная локальная сборка, не точная копия опубликованного файла. Не заменяйте контрольную сумму утверждённого релиза. Для воспроизведения новых ресурсов караоке из базы 1.1 см. Runtime/Karaoke/README.md; остальные файлы берутся из утверждённого ручного архива 1.1. Полное восстановление всего перевода с нуля только из исходников не подтверждено.

Установщик не подписан. Функциональные тесты на копии не заменяют независимый аудит безопасности. Исходная сборка 1.2 прошла повторную независимую проверку исправлений установщика; в корректировке проверены отключение файлового вывода и целевой сценарий обслуживания; это не подтверждает полную безопасность и не заменяет проверку других конфигураций.
