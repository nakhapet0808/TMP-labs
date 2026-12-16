# DLL на C++

**[Скачать полный проект — project.zip](project.zip)** · [Индекс исходного кода](SOURCE_CODE.md)

Архив содержит полное дерево исходных файлов, конфигураций, тестов и отчётов. Для запуска распакуйте архив в отдельную папку, затем следуйте инструкции.
**Выполнил:** Нахапетов Никита Евгеньевич

Реализованы пять задач: арифметика (MathLib), массивы (ArrayLib), явная загрузка Geometry и Statistics.

[Отчёт](Отчёт.html) · [Исходный протокол Windows 9/9](results.txt) · [Дополнительная проверка вычислений Linux 20/20](recheck-linux.txt).

## Сборка и запуск (Windows)
Установите Visual Studio 2022 Build Tools (Desktop development with C++), откройте x64 Native Tools Command Prompt.
```bat
build_all.bat
python -X utf8 verify.py
cd task1_2_MathLib
menu_client.exe
```

Для остальных клиентов переходите в соответствующую папку. DLL должна находиться рядом с исполняемым файлом; бинарные файлы создаются сборкой. Отдельная проверка алгоритмов Linux: `python3 verify_algorithms_linux.py`. Она не проверяет WinAPI.
