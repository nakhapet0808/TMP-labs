@echo off
rem ============================================================
rem  Сборка работы 08 «Основы языка ассемблера x86-64» (вариант 1)
rem  Требуется: NASM 2.16.x и MinGW-w64 gcc (проверено на WinLibs GCC 16.2.0).
rem  Положите nasm.exe и g++ в PATH или поправьте пути ниже.
rem ============================================================
setlocal
cd /d "%~dp0"

where nasm >nul 2>nul || (echo [ОШИБКА] nasm не найден в PATH & exit /b 1)
where g++  >nul 2>nul || (echo [ОШИБКА] g++ не найден в PATH & exit /b 1)

if not exist build mkdir build

rem --- общий заголовочный файл проверок ---
set COMMON=src\common

rem --- Задание 1: дизассемблирование C-компилятором (без ассемблера) ---
g++ -std=c++17 -O0 -g src\t1_disasm\main.cpp -o build\t1_disasm.exe || exit /b 1

rem --- Задание 2 ---
nasm -f win64 -I %COMMON% src\t2_first\t2.asm -o build\t2.obj || exit /b 1
g++ -std=c++17 -O0 -g -I %COMMON% src\t2_first\main.cpp build\t2.obj -o build\t2_first.exe || exit /b 1

rem --- Задание 3 ---
nasm -f win64 -I %COMMON% src\t3_branch\t3.asm     -o build\t3.obj     || exit /b 1
nasm -f win64 -I %COMMON% src\t3_branch\t3_var.asm -o build\t3_var.obj || exit /b 1
g++ -std=c++17 -O0 -g -I %COMMON% src\t3_branch\main.cpp build\t3.obj build\t3_var.obj -o build\t3_branch.exe || exit /b 1

rem --- Задание 4 ---
nasm -f win64 -I %COMMON% src\t4_memory\t4.asm     -o build\t4.obj     || exit /b 1
nasm -f win64 -I %COMMON% src\t4_memory\t4_var.asm -o build\t4_var.obj || exit /b 1
g++ -std=c++17 -O0 -g -I %COMMON% src\t4_memory\main.cpp build\t4.obj build\t4_var.obj -o build\t4_memory.exe || exit /b 1

rem --- Задание 5 ---
nasm -f win64 -I %COMMON% src\t5_stack\t5.asm       -o build\t5.obj       || exit /b 1
nasm -f win64 -I %COMMON% src\t5_stack\t5_var.asm   -o build\t5_var.obj   || exit /b 1
nasm -f win64 -I %COMMON% src\t5_stack\fact_rec.asm -o build\fact_rec.obj || exit /b 1
g++ -std=c++17 -O0 -g -I %COMMON% src\t5_stack\main.cpp build\t5.obj build\t5_var.obj build\fact_rec.obj -o build\t5_stack.exe || exit /b 1

echo.
echo === Запуск всех тестов ===
for %%T in (t1_disasm t2_first t3_branch t4_memory t5_stack) do (
    echo ---- %%T ----
    build\%%T.exe
    if errorlevel 1 (echo [ПРОВАЛ] %%T & exit /b 1)
)
echo.
echo Все тесты пройдены: all OK
endlocal