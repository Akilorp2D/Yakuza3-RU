# Сборка установщика 1.3

Требуется Windows, PowerShell 7, Python 3.13 и компилятор C# из .NET Framework 4.x. Нужна отдельная копия исходных файлов английской Steam-версии; оригиналы игры в репозиторий не включены.

## Из проверенного опубликованного пакета

Получите точный EXE 1.3 и сверьте контрольную сумму на странице релиза. Из него можно извлечь встроенные архивы без запуска установщика. В PowerShell 7 из каталога репозитория:

~~~powershell
$setup = (Resolve-Path '<путь к Yakuza3_RU_Setup_1.3.exe>').Path
$work = '<отдельная рабочая папка>'
New-Item -ItemType Directory -Path $work -Force | Out-Null
$assembly = [Reflection.Assembly]::LoadFile($setup)
foreach ($name in @('payload.zip', 'polivanov-overlay.zip')) {
    $stream = $assembly.GetManifestResourceStream($name)
    if ($null -eq $stream) { throw "Ресурс не найден: $name" }
    $file = [IO.File]::Open((Join-Path $work $name), [IO.FileMode]::CreateNew)
    try { $stream.CopyTo($file) } finally { $file.Dispose(); $stream.Dispose() }
}
pwsh -File Installer/Build.ps1 -Payload (Join-Path $work 'payload.zip') -PolivanovManifest Installer/manifest-polivanov.json -PolivanovOverlay (Join-Path $work 'polivanov-overlay.zip') -Stock '<чистая копия исходных ресурсов>' -Out (Join-Path $work 'Build')
~~~

Сборщик сверяет точные размер и SHA-256 обоих архивов и альтернативного манифеста по lock-файлам. Перед компиляцией все патчи обеих редакций воспроизводятся относительно проверенных оригиналов. Итоговый EXE содержит оба варианта, общие данные не дублируются.

## Подготовка альтернативной редакции

Методика, входные файлы и воспроизводимый скрипт приведены в [Localization/Names-Revision/Polivanov/BUILD.md](Localization/Names-Revision/Polivanov/BUILD.md).

Обе редакции подготовлены из предварительных ручных архивов 1.3 с дальнейшей проверкой имён и графики; см. [Expanded-Audit](Localization/Names-Revision/Expanded-Audit/README.md). Для создания компактной основной части с нуля применяются [Tools/block_delta.py](Tools/block_delta.py) и [Tools/repack_payload.py](Tools/repack_payload.py). Оригинальные и целевые ресурсы сверяются по Installer/manifest.json. Локально пересобранные архивы могут отличаться по метаданным и SHA-256; не заменяйте lock-файлы опубликованной сборки без отдельной проверки.

## Проверка

[Инструкция к проверкам двух редакций](Installer/DUAL-EDITION-BUILD.md). Запускайте проверки только на отдельной копии игры. Проверка структуры ресурсов, установка, смена редакции и откат не заменяют визуальной проверки в игре.

Установщик не подписан. Функциональные тесты на копии не заменяют независимый аудит безопасности. Исходная сборка 1.2 прошла повторную независимую проверку исправлений установщика; в корректировке проверены отключение файлового вывода и целевой сценарий обслуживания; это не подтверждает полную безопасность и не заменяет проверку других конфигураций.


Примечание к R23: манифесты и lock-файлы директории Installer соответствуют точным опубликованным ресурсам. Для сборки именно финального установщика извлеките архивы из EXE релиза 1.3 по инструкции выше. Сохранённые инструменты этапов локализации не являются полной автономной сборкой всех итоговых игровых ресурсов.
