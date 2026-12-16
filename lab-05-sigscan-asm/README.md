# Сканер на ассемблере (NASM, Linux)

**[Скачать полный проект — project.zip](project.zip)** · [Индекс исходного кода](SOURCE_CODE.md)

Архив содержит полное дерево исходных файлов, конфигураций, тестов и отчётов. Для запуска распакуйте архив в отдельную папку, затем следуйте инструкции.
**Выполнил:** Нахапетов Никита Евгеньевич

**Вариант 1 по умолчанию.** Содержит базовую часть, count_sig и чтение больших файлов по блокам. Формула варианта: (номер в списке группы % 8) + 1.

[Отчёт](Отчёт.html) · [Протоколы](results.txt) · [Все восемь вариантов](variants.txt) · [GDB](debug.txt) · [Снимок сборки](build-run.png) · [Снимок отладки](gdb.png).

## Запуск в Ubuntu / WSL2 / CLion
Нужны gcc, cmake, nasm, gdb и bash.
```sh
cd sigscan
cmake -S . -B build -DVARIANT=1 -DCMAKE_BUILD_TYPE=Debug
cmake --build build
ctest --test-dir build --output-on-failure
sh make_testdata.sh 1
./build/sigscan testdata
gdb -x debug.gdb ./build/sigscan
```
При смене варианта замените обе цифры 1 на номер своего варианта. Сохранённые скриншоты и отчёт относятся к варианту 1. NASM/GDB на машине повторной проверки не установлены.
