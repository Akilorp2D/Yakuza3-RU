# Yui Yakuza 3 Remastered RU 1.0 — исходники установщика и runtime
Это исходники установщика, ранее собранного runtime R7 и его точного расширения RC3. Это не полный архив исторических исходников всего перевода: оригинальные ресурсы игры, переведённые бинарные архивы и исходные тексты всех глав здесь не вложены. Для воспроизведения точного релиза нужны свои законно полученные файлы игры и ранее собранный RC2 установщик. Никаких пользовательских сохранений, личных данных или отчётов с идентификаторами аккаунтов в этом архиве нет.

## Сборка RC3 DLL
В родительскую папку rc3-footer поместить исходные Yakuza3.exe и RC2 dinput8.dll (SHA-256 зафиксированы в rc3-footer/build.py). В папке rc3-footer выполнить в Linux:
    gcc -c -O2 -mabi=ms -ffreestanding -fno-stack-protector -fno-asynchronous-unwind-tables -fno-exceptions -fno-ident -mno-red-zone -fno-jump-tables -fno-shrink-wrap -fno-shrink-wrap-separate -fpie footer.c -o footer.o
    as --64 bridge.s -o bridge.o
    ld -T link.ld -o footer.elf bridge.o footer.o
    python3 build.py
    gcc -O2 test_footer.c -o test_footer -lm && ./test_footer
Полученный dinput8.after.dll должен иметь SHA-256 aeb5e1b9cb7c5532b697fbec0194674985c638ce1f3f8d2f91ad94b2ea48ea5a. Игра в тесте использовала именно этот DLL.

## Сборка установщика
Скопировать dinput8.after.dll в корень исходников как rc3-footer.dll. Создать old и dist, поместить точный Yakuza3_Yui_RU_Setup_RC2.exe в old. Выполнить python3 rebuild_rc3.py. В dist будут новый payload и manifest. Сборка Go 1.23.6 (Windows AMD64, CGO=0, GO111MODULE=off, -trimpath, -ldflags с main.manifestSHA и main.payloadSHA). Дописать payload и маркер YUI3RUPAYLOAD-V1 плюс uint64 little-endian длины загрузчика. SHA-256 релизного установщика и payload даны в отчёте релиза.

## Результат
Целевой дефект нижней строки инвентаря RC3 проверен на Windows: 5 кадров инвентаря, 2 кадра паузы, 25 файлов отчёта, 82 файла игры по SHA-256 до и после совпали. Все исходные сохранения восстановлены. Проверка полного прохождения всех сценариев, мини-игр и всех вариантов интерфейса не заявляется.
