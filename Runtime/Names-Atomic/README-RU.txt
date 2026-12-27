Yakuza 3 Remastered — кандидат безопасного физического ввода имён RC5-Atomic
Статус: STATIC PASS; NATIVE MOCK PASS; WINDOWS PE MAP NOT TESTED; GAME RUNTIME NOT TESTED.
Не устанавливать без отдельного Windows PE_MAP и изолированного игрового теста.

База DLL RC5 SHA256 aeb5e1b9cb7c5532b697fbec0194674985c638ce1f3f8d2f91ad94b2ea48ea5a.
EXE SHA256 8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b
(проверяется исходной initialize перед вызовом новой функции).
Исправление касается физической клавиатуры только пяти штатных имён хостес и имени игрока в дартс.
Steam virtual keyboard Unicode: HOLD; оригинальные Steam callbacks не изменены.
Ограничение штатных editable полей: 12 байт с NUL, до 5 русских букв, либо смешанный ввод общим максимумом 11 байт.
Нативное игровое сохранение/отмена вызываются исходным popup/editor; код меняет только рабочий in-memory editor buffer,
никакой записи сохранения на диск, регистрации, режима игры или обнуления прогресса.
Звук клавиши для вручную обработанного символа нет, нативные действия/подтверждение сохраняются.
При переполнении FIFO избыток символов игнорируется с логом; пользовательский ввод ограниченного имени обычно <64 символов.

Причина старого отказа: штатная ledger-таблица DLL ограничена 32 записями, до Name занято 26; старому Name нужно 7.
Старый callsite PeekMessageA 0x4CF4F3 имел длину 6 байт; E8+NOP и откат оригинала на ходу могли оставить возврат в середину инструкции.
Новый код не меняет ни одной выполняемой инструкции игры. Публикует три выровненных pointer swap:
EXE IAT 0xC2AA00/0xC2AA08 (PeekMessageA/DispatchMessageA) и common popup vtable 0xC53858 -> 0x232800.
Оригинальные указатели сохраняются; точные User32 exports, сигнатуры native call-sites и vtable target проверяются до публикации.
При отказе защиты страниц или несовпадении preflight нет изменений; при частичной CAS/restore ошибке уже опубликованные
обертки остаются отключенными и выполняют сохранённый оригинал; никакого освобождения in-flight кода.
Enabled только после всех CAS и восстановления защиты страниц. Старый общий ledger не используется.
Точный native return site фильтр 0x4CF4F9/0x4CF513, PM_REMOVE, window HWND/thread owner, producer/consumer ownership,
SPSC FIFO generation. Popup update на своем потоке проверяет mode 0x14, cap12, native top action DA,
состояние editor=1, без Steam overlay, и exact destination (hostess current selected или darts).
Scope fallback: при несовпадении передача штатному оригиналу; код не подменяет непроверенные поля.
На момент build каждый существующий DLL section body сохранён кроме единственного 5-byte static перенаправления входа Name.
Windows unwind metadata рассчитаны по каноническим машинным prologue/epilogue, section RVAs/SizeOfImage/RAW boundaries проверены.

Сборка Linux: положить точную RC5 DLL как dinput8.before.dll; python build.py; gcc -O2 -pthread qa_native.c -o qa_native; ./qa_native.
Проверка реальной игры, когда будет отдельное разрешение: сначала отдельный Windows LoadLibraryExW(... DONT_RESOLVE_DLL_REFERENCES)
и проверка SHA, затем изолированный профиль без подмены сохранений пользователя, минимальный запуск title,
проверка лога Name atomic: physical keyboard scopes ready, хостес и дартс с новым незарегистрированным именем, Latin/Cyrillic/Ё,
Backspace, Escape, Confirm, повторная загрузка копии, отключение Name, отсутствие изменений прочих UI/прогресса.
