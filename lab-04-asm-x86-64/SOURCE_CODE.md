# Исходный код
Полный проект с исходными путями и тестами — в [project.zip](project.zip).

## build.bat

```batch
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
```

## src/common/abi.inc

```asm
; abi.inc - макросы для регистров аргументов.
; ARG1..ARG4 - имена регистров, в которых передаются первые четыре
; целочисленных аргумента функции. В Windows x64 это RCX, RDX, R8, R9,
; а в Linux (System V ABI) - RDI, RSI, RDX, RCX. Чтобы один и тот же
; код собирался под обе системы, используем макросы NASM, а не жёсткие имена.

%ifndef ABI_INC_GUARD
%define ABI_INC_GUARD

%ifidn __OUTPUT_FORMAT__,win64
    ; --- Windows x64 (MinGW / MSVC) ---
    %define ARG1 rcx
    %define ARG2 rdx
    %define ARG3 r8
    %define ARG4 r9
    %define ARG1d ecx
    %define ARG2d edx
    %define ARG3d r8d
    %define ARG4d r9d
    %define ARG1b cl
    %define ARG2b dl
    %define ARG3b r8b
    %define ARG4b r9b
%else
    ; --- Linux / macOS (System V ABI) ---
    %define ARG1 rdi
    %define ARG2 rsi
    %define ARG3 rdx
    %define ARG4 rcx
    %define ARG1d edi
    %define ARG2d esi
    %define ARG3d edx
    %define ARG4d ecx
    %define ARG1b dil
    %define ARG2b sil
    %define ARG3b dl
    %define ARG4b cl
%endif

; Теневая область (shadow space / home space) в Windows x64:
; вызывающая функция обязана зарезервировать 32 байта перед call,
; чтобы вызываемая могла сбросить туда свои регистры-аргументы.
%ifndef SHADOW
%define SHADOW 32
%endif

%endif ; ABI_INC_GUARD
```

## src/common/check.hpp

```cpp
// check.hpp - макрос CHECK_EQ для автоматической проверки результатов.
// Каждая проверка печатает строку "[ OK ]" или "[FAIL]", в конце программы
// печатается итог вида "17 of 17 checks passed - all OK".
#pragma once

#include <cstdio>
#include <cstdint>
#include <sstream>
#include <string>

static int g_checks_total = 0;    // всего проверок
static int g_checks_failed = 0;   // провалено

// Напечатать значение любого целого типа (для сообщений о провале).
// uint8_t/char печатаем как число, иначе ostringstream выведет символ.
template <class T>
static std::string chk_str(const T& v) {
    std::ostringstream s;
    if constexpr (std::is_same<T, uint8_t>::value || std::is_same<T, char>::value)
        s << (int)v;
    else
        s << v;
    return s.str();
}

#define CHECK_EQ(expr, expected)                                        \
    do {                                                                   \
        ++g_checks_total;                                                    \
        auto _got = (expr);                                                     \
        auto _exp = (expected);                                                   \
        if (_got == _exp) {                                                         \
            std::printf("[ OK ] %s\n", #expr);                            \
        } else {                                                                   \
            ++g_checks_failed;                                                       \
            std::printf("[FAIL] %s: получено %s, ожидалось %s\n", #expr,  \
                        chk_str(_got).c_str(), chk_str(_exp).c_str());    \
        }                                                                      \
    } while (0)

#define CHECK_SUMMARY()                                                          \
    do {                                                                           \
        std::printf("%d of %d checks passed - %s\n",                                 \
                      g_checks_total - g_checks_failed, g_checks_total,              \
                      g_checks_failed ? "SOME FAILED" : "all OK");                  \
        return g_checks_failed ? 1 : 0;                                              \
    } while (0)
```

## src/t1_disasm/main.cpp

```cpp
// Задание 1. Читаем машинный код, который построил компилятор.
#include <cstdio>
#include <cstdint>

int add(int a, int b) {
    return a + b;
}

int64_t mul_add(int64_t a, int64_t b, int64_t c) {
    return a * b + c;
}

int max_of(int a, int b) {
    if (a > b)
        return a;
    return b;
}

int sum_to(int n) {
    int s = 0;
    for (int i = 1; i <= n; ++i)
        s += i;
    return s;
}

int main() {
    int32_t x = 0x11223344; // посмотрим порядок байтов в памяти
    int32_t m = -1;          // и дополнительный код
    uint8_t u = 200;
    int8_t v = (int8_t)u;    // те же биты - другое значение

    int r1 = add(2, 3);
    int64_t r2 = mul_add(6, 7, 100);
    int r3 = max_of(-5, 4);
    int r4 = sum_to(10);

    std::printf("x=%d m=%d u=%u v=%d\n", x, m, u, v);
    std::printf("add=%d mul_add=%lld max_of=%d sum_to=%d\n",
                r1, (long long)r2, r3, r4);
    return 0;
}
```

## src/t2_first/main.cpp

```cpp
// Тесты к заданию 2 (вариант 1). Не изменяйте этот файл - он проверяет,
// что функции из t2.asm работают правильно на граничных значениях.
#include <cstdio>
#include <cstdint>
#include <climits>
#include "../common/check.hpp"

extern "C" {
    int64_t sum3(int64_t a, int64_t b, int64_t c); // готовая функция из методички (раздел 4.1)
    int64_t mul10(int64_t x);   // 10*x без команд умножения
    uint64_t low32(uint64_t x); // младшие 32 бита, старшие - нули
    int64_t sext32(int32_t x);  // знаковое расширение 32 -> 64 бита
    int64_t poly(int64_t x);    // A*x^2 + B*x + C; вариант 1: A=3, B=-5, C=7
}

int main() {
    // --- sum3: готовая пример из методички - проверки уже проходят ---
    CHECK_EQ(sum3(1, 2, 3), (int64_t)6);
    CHECK_EQ(sum3(-5, 5, 0), (int64_t)0);
    CHECK_EQ(sum3(LLONG_MAX, 0, 0), LLONG_MAX);
    // переполнение складывается по модулю 2^64: LLONG_MAX+1 = 2^63 как uint64:
    CHECK_EQ((uint64_t)sum3(LLONG_MAX, 1, 0), (uint64_t)9223372036854775808ULL);

    // --- mul10 ---
    CHECK_EQ(mul10(0), (int64_t)0);
    CHECK_EQ(mul10(1), (int64_t)10);
    CHECK_EQ(mul10(-1), (int64_t)-10);
    CHECK_EQ(mul10(7), (int64_t)70);
    CHECK_EQ(mul10(-123456), (int64_t)-1234560);
    CHECK_EQ(mul10(LLONG_MAX / 10), LLONG_MAX - (LLONG_MAX % 10)); // без переполнения
    CHECK_EQ(mul10(922337203685477580), (int64_t)(922337203685477580LL * 10)); // переполнение по модулю 2^64

    // --- low32 ---
    CHECK_EQ(low32(0), (uint64_t)0);
    CHECK_EQ(low32(0x123456789ABCDEF0ULL), 0x9ABCDEF0ULL);
    CHECK_EQ(low32(0xFFFFFFFFFFFFFFFFULL), 0xFFFFFFFFULL);
    CHECK_EQ(low32(0x100000000ULL), (uint64_t)0);
    CHECK_EQ(low32(42), (uint64_t)42);

    // --- sext32 ---
    CHECK_EQ(sext32(0), (int64_t)0);
    CHECK_EQ(sext32(-1), (int64_t)-1);
    CHECK_EQ(sext32(INT32_MIN), (int64_t)INT32_MIN);
    CHECK_EQ(sext32(INT32_MAX), (int64_t)INT32_MAX);
    CHECK_EQ(sext32(12345), (int64_t)12345);

    // --- poly, вариант 1: A=3, B=-5, C=7 => 3x^2 - 5x + 7 ---
    CHECK_EQ(poly(0), (int64_t)7);
    CHECK_EQ(poly(1), (int64_t)5);
    CHECK_EQ(poly(-1), (int64_t)15);
    CHECK_EQ(poly(2), (int64_t)9);
    CHECK_EQ(poly(-2), (int64_t)29);
    CHECK_EQ(poly(10), (int64_t)257);
    CHECK_EQ(poly(1000), (int64_t)(3 * 1000 * 1000 - 5 * 1000 + 7));
    CHECK_EQ(poly(-100000), (int64_t)(3LL * 100000 * 100000 + 500000 + 7));

    CHECK_SUMMARY();
}
```

## src/t2_first/t2.asm

```asm
; t2.asm - задание 2. Первые функции на ассемблере (вариант 1).
;
; Соглашение о вызовах Windows x64: первые четыре целочисленных аргумента
; передаются в RCX, RDX, R8, R9, результат возвращается в RAX.
; Макросы ARG1..ARG4 из abi.inc подставляют нужные имена регистров,
; поэтому файл собирается и под Windows (win64), и под Linux (elf64).

%include "abi.inc"

section .text
global sum3
global mul10
global low32
global sext32
global poly

; ---------------------------------------------------------------
; int64_t sum3(int64_t a, int64_t b, int64_t c) - ГОТОВАЯ функция
; из методички (раздел 4.1). Разбираем её как первый пример:
; аргументы лежат в RCX, RDX, R8 (Windows x64), результат в RAX.
; ---------------------------------------------------------------
sum3:
    mov  rax, ARG1          ; rax = a (кладём первый аргумент в аккумулятор)
    add  rax, ARG2          ; rax += b
    add  rax, ARG3          ; rax += c
    ret                     ; вернуться; результат - в RAX

; ---------------------------------------------------------------
; int64_t mul10(int64_t x) - вернуть 10*x, НЕ используя команд умножения.
; Идея из методички: 10x = 2 * (5x), а 5x = x + 4x.
; Команда lea вычисляет адресное выражение [база + индекс*масштаб]
; без обращения к памяти - компиляторы используют её для быстрого умножения.
; ---------------------------------------------------------------
mul10:
    mov  rax, ARG1          ; rax = x (кладём аргумент в аккумулятор)
    lea  rax, [rax + rax*4] ; rax = x + 4*x = 5*x (lea считает без памяти!)
    shl  rax, 1             ; rax = 5*x * 2 = 10*x (сдвиг влево на 1 = умножить на 2)
    ret                     ; результат функции лежит в RAX

; ---------------------------------------------------------------
; uint64_t low32(uint64_t x) - вернуть младшие 32 бита x, старшие - нули.
; Решается одной командой: запись в 32-битную часть регистра (EAX)
; автоматически обнуляет старшие 32 бита RAX (правило из п. 4.6 методички).
; ---------------------------------------------------------------
low32:
    mov  eax, ARG1d         ; запись в ecx/edi обнулила старшую половину rax,
    ret                     ; теперь в rax лежат именно младшие 32 бита аргумента

; ---------------------------------------------------------------
; int64_t sext32(int32_t x) - расширить x со знаком до 64 бит.
; Тоже одна команда: movsxd знаково расширяет 32 бита в 64 (дополняет
; старшие биты копией знакового бита числа).
; ---------------------------------------------------------------
sext32:
    movsxd rax, ARG1d       ; rax = знакорасширенное значение x из 32 в 64 бита
    ret

; ---------------------------------------------------------------
; int64_t poly(int64_t x) - многочлен A*x^2 + B*x + C (вариант 1).
; По таблице 3 для варианта 1: A = 3, B = -5, C = 7.
; Директива equ - аналог constexpr из C++.
; ---------------------------------------------------------------
POLY_A equ 3
POLY_B equ -5
POLY_C equ 7

poly:
    mov  rax, ARG1          ; rax = x
    imul rax, rax           ; rax = x * x
    imul rax, POLY_A        ; rax = A * x^2 = 3*x^2
    mov  r10, ARG1          ; промежуточное значение в R10 (как советует методичка)
    imul r10, POLY_B        ; r10 = B * x = -5*x
    add  rax, r10           ; rax = A*x^2 + B*x
    add  rax, POLY_C        ; rax = A*x^2 + B*x + C
    ret
```

## src/t3_branch/main.cpp

```cpp
// Тесты к заданию 3 (вариант 1). Проверяют max3, gcd, checked_add
// и индивидуальную функцию t3_var (n! с переполнением в 0).
#include <cstdio>
#include <cstdint>
#include <climits>
#include "../common/check.hpp"

extern "C" {
    int64_t my_abs(int64_t x); // готовая функция из методички (раздел 5.6)
    int64_t max3(int64_t a, int64_t b, int64_t c);
    uint64_t gcd(uint64_t a, uint64_t b);
    int checked_add(int64_t a, int64_t b, int64_t* out);
    uint64_t t3_var(uint64_t n); // вариант 1: n!, при переполнении - 0
}

int main() {
    // --- my_abs: готовая пример из методички ---
    CHECK_EQ(my_abs(0), (int64_t)0);
    CHECK_EQ(my_abs(-7), (int64_t)7);
    CHECK_EQ(my_abs(7), (int64_t)7);
    // ВНИМАНИЕ: my_abs(LLONG_MIN) возвращает LLONG_MIN (отрицательное число)!
    // |-2^63| не помещается в int64_t: максимум 2^63-1, а модуль 2^63 -
    // это само число. neg над LLONG_MIN даёт тот же LLONG_MIN (переполнение
    // по модулю 2^64). Это не ошибка кода, а свойство арифметики int64_t.
    CHECK_EQ(my_abs(LLONG_MIN), LLONG_MIN);

    // --- max3: наибольшее из трёх со знаком ---
    CHECK_EQ(max3(1, 2, 3), (int64_t)3);
    CHECK_EQ(max3(3, 2, 1), (int64_t)3);
    CHECK_EQ(max3(-5, -2, -9), (int64_t)-2);
    CHECK_EQ(max3(LLONG_MIN, LLONG_MAX, 0), LLONG_MAX);
    CHECK_EQ(max3(7, 7, 7), (int64_t)7);
    CHECK_EQ(max3(-1, -2, -3), (int64_t)-1);

    // --- gcd: алгоритм Евклида ---
    CHECK_EQ(gcd(12, 18), (uint64_t)6);
    CHECK_EQ(gcd(18, 12), (uint64_t)6);
    CHECK_EQ(gcd(17, 5), (uint64_t)1);
    CHECK_EQ(gcd(0, 5), (uint64_t)5);
    CHECK_EQ(gcd(5, 0), (uint64_t)5);
    CHECK_EQ(gcd(0, 0), (uint64_t)0);
    // gcd(2^31, 3*2^30) = 2^30 * gcd(2,3) = 2^30 = 1073741824:
    CHECK_EQ(gcd(2ULL * 1024 * 1024 * 1024, 3ULL * 1024 * 1024 * 1024), (uint64_t)(1ULL * 1024 * 1024 * 1024));
    CHECK_EQ(gcd(28851538798701151ULL, 2147483647ULL), (uint64_t)1);

    // --- checked_add: переполнение через флаг OF ---
    {
        int64_t out = -12345; //sentinel: не должен измениться при переполнении
        CHECK_EQ(checked_add(2, 3, &out), 1);
        CHECK_EQ(out, (int64_t)5);

        out = -12345;
        CHECK_EQ(checked_add(LLONG_MAX, 1, &out), 0); // переполнение!
        CHECK_EQ(out, (int64_t)-12345);               // *out не тронут

        out = -12345;
        CHECK_EQ(checked_add(LLONG_MIN, -1, &out), 0); // нижнее переполнение
        CHECK_EQ(out, (int64_t)-12345);

        out = -12345;
        CHECK_EQ(checked_add(LLONG_MAX, LLONG_MAX, &out), 0);
        CHECK_EQ(out, (int64_t)-12345);

        out = -12345;
        CHECK_EQ(checked_add(LLONG_MIN, LLONG_MIN, &out), 0);
        CHECK_EQ(out, (int64_t)-12345);

        out = -12345;
        CHECK_EQ(checked_add(LLONG_MAX, -1, &out), 1); // граница: влезает
        CHECK_EQ(out, LLONG_MAX - 1);
    }

    // --- t3_var (вариант 1): n! с контролем переполнения ---
    CHECK_EQ(t3_var(0), (uint64_t)1);   // 0! = 1
    CHECK_EQ(t3_var(1), (uint64_t)1);   // 1! = 1
    CHECK_EQ(t3_var(2), (uint64_t)2);
    CHECK_EQ(t3_var(5), (uint64_t)120);
    CHECK_EQ(t3_var(10), (uint64_t)3628800);
    CHECK_EQ(t3_var(20), 2432902008176640000ULL); // 20! - ещё влезает в uint64
    CHECK_EQ(t3_var(21), (uint64_t)0);             // 21! уже не влезает -> 0
    CHECK_EQ(t3_var(25), (uint64_t)0);
    CHECK_EQ(t3_var(100), (uint64_t)0);

    CHECK_SUMMARY();
}
```

## src/t3_branch/t3.asm

```asm
; t3.asm - задание 3. Флаги, ветвления и циклы (вариант 1).
; Функции: max3 (без условных переходов, через cmp+cmov),
; gcd (алгоритм Евклида через div), checked_add (переполнение через флаг OF).

%include "abi.inc"

section .text
global my_abs
global max3
global gcd
global checked_add

; ---------------------------------------------------------------
; int64_t my_abs(int64_t x) - ГОТОВАЯ функция из методички (раздел 5.6).
; Разбираем её, чтобы увидеть работу флагов: test ставит SF = знак x,
; jns переходит, если число неотрицательное (знаковое сравнение!).
; ---------------------------------------------------------------
my_abs:
    mov  rax, ARG1          ; rax = x
    test rax, rax           ; SF = знак x (test вычисляет x & x и ставит флаги)
    jns  .done              ; x >= 0 - ничего не делаем
    neg  rax                ; x < 0 - меняем знак
.done:
    ret

; ---------------------------------------------------------------
; int64_t max3(int64_t a, int64_t b, int64_t c) - наибольшее из трёх
; чисел со знаком. По условию НЕЛЬЗЯ использовать условные переходы,
; только cmp и cmovcc (условная пересылка).
; cmovl переносит значение, если предыдущая команда cmp установила
; флаги "меньше" (знаковое сравнение - числа со знаком!).
; ---------------------------------------------------------------
max3:
    mov  rax, ARG1          ; rax = a - пока это наш максимум
    cmp  rax, ARG2          ; сравниваем a и b (вычисляет a-b, ставит флаги)
    cmovl rax, ARG2         ; если a < b (знаковое), то берём b в максимум
    cmp  rax, ARG3          ; сравниваем текущий максимум с c
    cmovl rax, ARG3         ; если он меньше c - берём c
    ret                     ; максимум уже лежит в RAX

; ---------------------------------------------------------------
; uint64_t gcd(uint64_t a, uint64_t b) - наибольший общий делитель,
; алгоритм Евклида: пока b != 0: (a, b) <- (b, a mod b); ответ - a.
; ВАЖНО: команда div использует пару RDX:RAX как делимое и портит RDX,
; а в Windows RDX - это второй аргумент (ARG2). Поэтому сначала
; копируем оба аргумента в безопасные регистры R10/R11.
; ---------------------------------------------------------------
gcd:
    mov  r10, ARG1          ; r10 = a (копия, div её не трогает)
    mov  r11, ARG2          ; r11 = b (копия - спасли от порчи через RDX)
.loop:
    test r11, r11           ; проверяем: b == 0? (test ставит ZF)
    jz   .done              ; да - цикл окончен, ответ уже в r10 (= a)
    xor  edx, edx           ; ПЕРЕД div обязательно обнулить RDX (иначе #DE!)
    mov  rax, r10           ; делимое = a
    div  r11                ; rax = a / b, rdx = остаток a mod b
    mov  r10, r11           ; новое a = старый b
    mov  r11, rdx           ; новое b = старый остаток
    jmp  .loop              ; повторить, пока b != 0
.done:
    mov  rax, r10           ; результат функции - в RAX
    ret

; ---------------------------------------------------------------
; int checked_add(int64_t a, int64_t b, int64_t* out)
; если a+b помещается в int64_t - записать сумму в *out и вернуть 1;
; иначе вернуть 0, НЕ изменяя *out. Аналог __builtin_add_overflow.
; Переполнение чисел со знаком отслеживает флаг OF (команда jo).
; ---------------------------------------------------------------
checked_add:
    mov  rax, ARG1          ; rax = a
    add  rax, ARG2          ; rax += b; add сам ставит флаги, в т.ч. OF
    jo   .overflow           ; если знаковое переполнение (OF=1) - уходим
    mov  [ARG3], rax        ; всё честно: записали сумму по адресу out
    mov  eax, 1             ; вернуть 1 (запись в eax обнулила старшие биты)
    ret
.overflow:
    xor  eax, eax           ; вернуть 0; *out не трогаем - переполнение!
    ret
```

## src/t3_branch/t3_var.asm

```asm
; t3_var.asm - индивидуальная функция задания 3, ВАРИАНТ 1.
;
; Алгоритм (псевдокод):
;   result = 1            ; 0! = 1! = 1
;   i = 2
;   пока i <= n:
;       result = result * i      ; однооперандная mul: RDX:RAX = RAX * i
;       если CF = 1 (произведение не влезло в 64 бита) -> вернуть 0
;       i = i + 1
;   вернуть result
;
; Распределение по регистрам:
;   RAX - текущее значение факториала (результат)
;   R10 - счётчик i (от 2 до n)
;   ARG1 - само n (uint64_t, сравнение БЕЗзнаковое!)

%include "abi.inc"

section .text
global t3_var

t3_var:
    mov  rax, 1            ; результат = 1 (подходит и для n=0, и для n=1)
    mov  r10, 2            ; i = 2; если n < 2 - умножать вообще нечего
.loop:
    cmp  r10, ARG1         ; сравнить i с n. Числа БЕЗзнаковые (uint64_t),
    ja   .done             ; поэтому переход беззнаковый: ja, а не jg!
    mul  r10               ; RDX:RAX = RAX * i; CF=OF=1 если результат
                           ; не поместился в 64 бита (т.е. RDX != 0)
    jc   .overflow          ; переполнение - сразу возвращаем 0
    inc  r10               ; i = i + 1
    jmp  .loop
.done:
    ret                    ; результат уже в RAX
.overflow:
    xor  eax, eax          ; n! не помещается в 64 бита -> вернуть 0
    ret
```

## src/t4_memory/main.cpp

```cpp
// Тесты к заданию 4 (вариант 1). Проверяют my_strlen, xor_buf, to_hex
// и индивидуальную функцию count_byte.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include "../common/check.hpp"

extern "C" {
    int64_t arr_sum(const int32_t* a, size_t n); // готовая функция из методички (раздел 6.5)
    size_t my_strlen(const char* s);
    void xor_buf(uint8_t* buf, size_t n, uint8_t key);
    void to_hex(const uint8_t* src, size_t n, char* dst);
    size_t count_byte(const uint8_t* p, size_t n, uint8_t b); // вариант 1
}

int main() {
    // --- arr_sum: готовая пример из методички. Сумма накапливается в 64 битах,
    // поэтому переполнение int32_t её не ломает (см. раздел 6.5). ---
    {
        int32_t a[6] = {999999997, 3, 999999997, 3, 999999997, 3};
        CHECK_EQ(arr_sum(a, 6), (int64_t)3000000000); // > INT32_MAX!
    }
    {
        int32_t a[3] = {1, 2, 3};
        CHECK_EQ(arr_sum(a, 3), (int64_t)6);
        CHECK_EQ(arr_sum(a, 0), (int64_t)0); // n = 0 - сумма пуста
    }

    // --- my_strlen ---
    CHECK_EQ(my_strlen(""), (size_t)0);
    CHECK_EQ(my_strlen("a"), (size_t)1);
    CHECK_EQ(my_strlen("Hello, world!"), (size_t)13);
    {
        char buf[64];
        std::strcpy(buf, "The quick brown fox");
        CHECK_EQ(my_strlen(buf), (size_t)19);
    }

    // --- xor_buf: ровно n байтов, ни одним больше ---
    {
        uint8_t data[] = {0x00, 0xFF, 0x41, 0x7F, 0x80, 0xFE, 0x12, 0x34};
        uint8_t buf[10];
        std::memset(buf, 0xCC, sizeof(buf)); // заполнили мусором
        buf[0] = 0xAA;                       // байт-страж ПЕРЕД данными
        std::memcpy(buf + 1, data, sizeof(data)); // данные лежат в buf[1..8]
        buf[9] = 0xBB;                         // байт-страж ПОСЛЕ (не входит в n)

        xor_buf(buf + 1, 5, 0x5A);  // зашифровать только первые 5 байтов
        CHECK_EQ(buf[0], (uint8_t)0xAA);          // страж перед цел
        CHECK_EQ(buf[9], (uint8_t)0xBB);          // страж после цел
        CHECK_EQ(buf[6], (uint8_t)0xFE);          // 6-й байт данных не тронут
        CHECK_EQ(buf[7], (uint8_t)0x12);          // 7-й байт данных не тронут
        CHECK_EQ(buf[8], (uint8_t)0x34);          // 8-й байт данных не тронут
        CHECK_EQ(buf[1] ^ 0x5A, (uint8_t)0x00);   // расшифровка обратно
        CHECK_EQ(buf[2] ^ 0x5A, (uint8_t)0xFF);
        CHECK_EQ(buf[3] ^ 0x5A, (uint8_t)0x41);
        CHECK_EQ(buf[4] ^ 0x5A, (uint8_t)0x7F);
        CHECK_EQ(buf[5] ^ 0x5A, (uint8_t)0x80);

        xor_buf(buf + 1, 0, 0xFF); // n = 0 - ничего не должно измениться
        CHECK_EQ(buf[1], (uint8_t)(0x00 ^ 0x5A));

        uint8_t all[4] = {1, 2, 3, 4};
        xor_buf(all, 4, 0xFF);     // key = 0xFF - инверсия всех битов
        CHECK_EQ((int)all[0], 0xFE);
        CHECK_EQ((int)all[3], (uint8_t)0xFB);
    }

    // --- to_hex: по две строчные цифры на байт + завершающий ноль ---
    {
        char dst[64];
        std::memset(dst, 0x7F, sizeof(dst)); // заполнили мусором

        uint8_t src1[] = {0x00, 0x0F, 0xA5, 0xFF};
        to_hex(src1, 4, dst);
        CHECK_EQ(std::strcmp(dst, "000fa5ff"), 0);
        CHECK_EQ((uint8_t)(dst[8]), (uint8_t)0); // завершающий ноль

        uint8_t src2[] = {0x12, 0x34};
        to_hex(src2, 2, dst);
        CHECK_EQ(std::strcmp(dst, "1234"), 0);

        to_hex(src2, 0, dst); // n = 0 -> пустая строка (только ноль)
        CHECK_EQ(std::strcmp(dst, ""), 0);

        uint8_t src3[16];
        for (int i = 0; i < 16; ++i) src3[i] = (uint8_t)(i * 17);
        to_hex(src3, 16, dst);
        CHECK_EQ(std::strcmp(dst, "00112233445566778899aabbccddeeff"), 0);
    }

    // --- count_byte (вариант 1) ---
    {
        uint8_t data[] = {1, 2, 1, 3, 1, 4, 1, 0};
        CHECK_EQ(count_byte(data, 8, 1), (size_t)4);
        CHECK_EQ(count_byte(data, 8, 2), (size_t)1);
        CHECK_EQ(count_byte(data, 8, 9), (size_t)0);   // такого байта нет
        CHECK_EQ(count_byte(data, 0, 1), (size_t)0);   // n = 0
        CHECK_EQ(count_byte(data, 3, 1), (size_t)2);   // ровно первые 3
        CHECK_EQ(count_byte(data, 8, 0), (size_t)1);
        uint8_t same[5] = {7, 7, 7, 7, 7};
        CHECK_EQ(count_byte(same, 5, 7), (size_t)5);   // все равны
    }

    CHECK_SUMMARY();
}
```

## src/t4_memory/t4.asm

```asm
; t4.asm - задание 4. Работа с памятью: массивы, строки, таблицы (вариант 1).
; Функции: my_strlen, xor_buf, to_hex. Индивидуальная count_byte - в t4_var.asm.

%include "abi.inc"

section .rodata
; Таблица шестнадцатеричных цифр для to_hex (строчные, как требует задание).
hex_digits db "0123456789abcdef"

section .text
global arr_sum
global my_strlen
global xor_buf
global to_hex

; ---------------------------------------------------------------
; int64_t arr_sum(const int32_t* a, size_t n) - ГОТОВАЯ функция
; из методички (раздел 6.5). Сумма накапливается в 64-битном RAX,
; элементы расширяются со знаком командой movsxd. Если складывать
; в EAX, тест arr_sum(a, 6) не пройдёт: сумма не помещается в int32_t.
; ---------------------------------------------------------------
arr_sum:
    xor  eax, eax           ; сумма = 0 (xor - способ обнулить регистр)
    xor  r10d, r10d         ; i = 0
.loop:
    cmp  r10, ARG2          ; i >= n? (n это size_t - сравнение БЕЗзнаковое)
    jae  .done              ; да - сумма накоплена
    movsxd r11, dword [ARG1 + r10*4] ; a[i] со знаком -> 64 бита
    add  rax, r11           ; сумма += a[i] (в 64 битах!)
    inc  r10                ; следующий индекс
    jmp  .loop
.done:
    ret                     ; результат в RAX

; ---------------------------------------------------------------
; size_t my_strlen(const char* s) - длина строки без завершающего нуля.
; Приём из методички: двигаем указатель до нулевого байта, длина равна
; разности указателей (концовка минус начало).
; ---------------------------------------------------------------
my_strlen:
    mov  r10, ARG1          ; r10 = текущий указатель (идём по строке)
.loop:
    cmp  byte [r10], 0      ; посмотрели байт: это уже '\0'?
    je   .done              ; да - остановились
    inc  r10                ; нет - сдвинулись к следующему байту
    jmp  .loop
.done:
    mov  rax, r10           ; длина = конец - начало
    sub  rax, ARG1          ; вычли исходный указатель (он не испорчен)
    ret

; ---------------------------------------------------------------
; void xor_buf(uint8_t* buf, size_t n, uint8_t key)
; заменить каждый из n байтов buf[i] на buf[i] ^ key. При n=0 - ничего.
; Команда xor работает прямо с памятью: xor byte [адрес], регистр.
; ---------------------------------------------------------------
xor_buf:
    movzx eax, ARG3b         ; al = key (копия аргумента в безопасный регистр)
    xor   r10, r10           ; i = 0 (xor - принятый способ обнулить регистр)
.loop:
    cmp   r10, ARG2          ; сравнить i с n. n это size_t - сравнение
    jae   .done              ; БЕЗзнаковое, поэтому jae, а не jge!
    xor   byte [ARG1 + r10], al  ; buf[i] ^= key прямо в памяти
    inc   r10                ; следующий байт
    jmp   .loop
.done:
    ret                      ; void - ничего не возвращаем

; ---------------------------------------------------------------
; void to_hex(const uint8_t* src, size_t n, char* dst)
; записать в dst hex-представление n байтов (по две строчные цифры
; на байт) и завершающий ноль. Используется таблица hex_digits.
; Осторожно (п. 6.7 методички): в Windows ARG1=RCX, а в Linux ARG3=RDX -
; сначала копируем все аргументы в свои регистры, потом работаем.
; ---------------------------------------------------------------
to_hex:
    ; --- копия аргументов в безопасные регистры ---
    mov  r10, ARG1          ; r10 = src (указатель чтения)
    mov  r11, ARG2          ; r11 = n (сколько байтов осталось)
    mov  r9,  ARG3          ; r9  = dst (указатель записи)
    lea  r8, [rel hex_digits] ; r8 = адрес таблицы цифр ( RIP-относительно )
.loop:
    test r11, r11           ; все байты обработаны?
    jz   .done              ; да - пишем завершающий ноль и выходим
    movzx eax, byte [r10]   ; al = очередной байт источника (0..255)
    mov   ecx, eax          ; сохранили копию байта в ecx
    shr   eax, 4            ; старшая тетрада: b >> 4
    movzx edx, byte [r8 + rax] ; dl = hex_digits[старшая тетрада]
    mov   [r9], dl          ; записали старшую цифру в dst
    and   ecx, 0x0F         ; младшая тетрада: b & 0x0F
    movzx eax, byte [r8 + rcx] ; al = hex_digits[младшая тетрада]
    mov   [r9 + 1], al      ; записали младшую цифру в dst
    add   r9, 2             ; сдвинули указатель записи на 2 символа
    inc   r10               ; сдвинули указатель чтения на 1 байт
    dec   r11               ; остался на один байт меньше
    jmp   .loop
.done:
    mov   byte [r9], 0      ; завершающий ноль (обязателен, даже при n=0!)
    ret
```

## src/t4_memory/t4_var.asm

```asm
; t4_var.asm - индивидуальная функция задания 4, ВАРИАНТ 1.
;
; Прототип: size_t count_byte(const uint8_t* p, size_t n, uint8_t b)
; Что делает: количество байтов, равных b, среди первых n.
;
; Алгоритм (псевдокод):
;   count = 0
;   i = 0
;   пока i < n:            ; сравнение беззнаковое (size_t)!
;       если p[i] == b: count = count + 1
;       i = i + 1
;   вернуть count
;
; Распределение по регистрам:
;   R10 - указатель чтения (идёт по массиву)
;   R11 - счётчик оставшихся байтов n
;   ECX - значение b (с которым сравниваем)
;   EAX/RAX - накопленный ответ (count)

%include "abi.inc"

section .text
global count_byte

count_byte:
    mov  r10, ARG1          ; r10 = p (указатель на массив)
    mov  r11, ARG2          ; r11 = n (сколько байтов осталось просмотреть)
    movzx ecx, ARG3b        ; cl = b (искомый байт; movzx обнулил старшие биты)
    xor  eax, eax           ; count = 0
.loop:
    test r11, r11           ; просмотрели все n байтов?
    jz   .done              ; да - ответ уже в RAX
    cmp  cl, byte [r10]     ; текущий байт равен b? (cl это 8 бит, размер ясен)
    je   .found             ; равен - увеличиваем счётчик
.next:
    inc  r10                ; не равен - просто идём дальше
    dec  r11
    jmp  .loop
.found:
    inc  rax                ; count = count + 1
    jmp  .next
.done:
    ret                     ; size_t результат в RAX
```

## src/t5_stack/dbg_main.cpp

```cpp
// dbg_main.cpp - харнесс для исследования стека fact_rec (задание 5, п.7.7(1)).
// Печатает реальные адреса RSP/RBP каждого уровня рекурсии и дамп памяти
// на третьем уровне (n == 3) - аналог команд x/16gx $rsp и bt из GDB.
#include <cstdio>
#include <cstdint>

extern "C" void dbg_level(uint64_t n, uint64_t rsp_val, uint64_t rbp_val);
extern "C" uint64_t fact_rec_dbg(uint64_t n);

// Вызывается из fact_rec_dbg.asm на КАЖДОМ уровне рекурсии.
extern "C" void dbg_level(uint64_t n, uint64_t rsp_val, uint64_t rbp_val) {
    std::printf("[dbg] уровень: n=%llu  rsp(после пролога)=%#llx  rbp=%#llx\n",
                (unsigned long long)n,
                (unsigned long long)rsp_val,
                (unsigned long long)rbp_val);

    if (n == 3) {
        // Аналог "x/16gx $rsp": дамп 12 ячеек (по 8 байт) вокруг кадра уровня n==3.
        // rsp_val - низ кадра (после sub rsp). Выше по адресу:
        //   [rsp+40] = сохранённый RBX (= n этого уровня)
        //   [rsp+48] = сохранённый RBP
        //   [rsp+56] = адрес возврата (в код fact_rec или в main)
        const uint64_t* p = (const uint64_t*)rsp_val;
        std::printf("      дамп памяти вокруг rsp уровня n==3 (адрес -> значение):\n");
        for (int i = 0; i < 16; ++i) {
            const uint64_t* cell = p + i;
            std::printf("        [%#llx] = %#llx\n",
                        (unsigned long long)cell,
                        (unsigned long long)*cell);
        }
    }
}

int main() {
    std::printf("=== Исследование стека: fact_rec(5) ===\n");
    uint64_t r = fact_rec_dbg(5);
    std::printf("итог: fact_rec(5) = %llu\n", (unsigned long long)r);

    // Контроль: на уровнях рекурсии RBX хранит n текущего уровня,
    // а в кадре каждого уровня лежит сохранённое значение RBX предыдущего.
    std::printf("=== Исследование стека: fact_rec(3) ===\n");
    r = fact_rec_dbg(3);
    std::printf("итог: fact_rec(3) = %llu\n", (unsigned long long)r);
    return 0;
}
```

## src/t5_stack/fact_rec.asm

```asm
; fact_rec.asm - ГОТОВАЯ рекурсивная функция из методички (раздел 7.3).
; Изучаем на ней работу стека: каждый уровень рекурсии хранит своё n в RBX,
; а предыдущее значение RBX - в своём кадре (push rbx в прологе).
; Если убрать сохранение RBX, после возврата из вложенного вызова RBX будет
; содержать n-1 вместо n, и результат окажется неверным.

%include "abi.inc"

section .text
global fact_rec

; uint64_t fact_rec(uint64_t n)
fact_rec:
    push rbp              ; пролог: сохраняем RBP вызывающей стороны
    mov  rbp, rsp         ; RBP - указатель на кадр текущего уровня
    push rbx              ; RBX - callee-saved, обязаны сохранить
    sub  rsp, 8 + SHADOW  ; локальные место + теневая область для call:
                           ; 8+8+8+40 = 64 байта - кратно 16 (выровнено)

    mov  rbx, ARG1        ; n переживёт рекурсивный вызов в RBX
    mov  eax, 1           ; результат по умолчанию = 1 (для n <= 1)
    cmp  rbx, 1
    jbe  .done            ; n <= 1 -> 0! = 1! = 1, рекурсия не нужна
    lea  ARG1, [rbx - 1] ; первый аргумент для вызова: n-1
                          ; (lea вычисляет адресное выражение без памяти)
    call fact_rec          ; rax = (n-1)! - рекурсивный вызов!
    imul rax, rbx         ; rax = n * (n-1)! = n!
.done:
    mov  rbx, [rbp - 8]   ; восстанавливаем RBX этого уровня
    mov  rsp, rbp          ; эпилог: возвращаем RSP как было
    pop  rbp
    ret
```

## src/t5_stack/fact_rec_dbg.asm

```asm
; fact_rec_dbg.asm - ОТЛАДОЧНАЯ копия fact_rec.asm для исследования стека.
; Отличается от оригинала ровно одной вставкой: после "mov rbx, ARG1"
; вызывается C++-хелпер dbg_level(n, rsp, rbp), который печатает реальные
; адреса каждого уровня рекурсии. Раскладка кадра НЕ изменена:
; push rbp / mov rbp,rsp / push rbx / sub rsp, 8+SHADOW - как в оригинале.

%include "abi.inc"

extern dbg_level            ; void dbg_level(uint64_t n, uint64_t rsp, uint64_t rbp)

section .text
global fact_rec_dbg

; uint64_t fact_rec_dbg(uint64_t n)
fact_rec_dbg:
    push rbp              ; пролог (идентичен оригиналу)
    mov  rbp, rsp
    push rbx
    sub  rsp, 8 + SHADOW

    mov  rbx, ARG1        ; n переживёт рекурсивный вызов в RBX

; --- ОТЛАДОЧНАЯ ВСТАВКА (её нет в оригинале) ---
    mov  rcx, rbx         ; arg1 = n этого уровня
    mov  rdx, rsp         ; arg2 = RSP после пролога (низ кадра)
    mov  r8,   rbp        ; arg3 = RBP (= входной RSP - 8)
    call dbg_level         ; печать реальных адресов уровня
; --- КОНЕЦ ВСТАВКИ ---

    mov  eax, 1           ; результат по умолчанию = 1 (для n <= 1)
    cmp  rbx, 1
    jbe  .done            ; n <= 1 -> 0! = 1! = 1, рекурсия не нужна
    lea  ARG1, [rbx - 1] ; первый аргумент для вызова: n-1
    call fact_rec_dbg      ; rax = (n-1)! - рекурсивный вызов!
    imul rax, rbx         ; rax = n * (n-1)! = n!
.done:
    mov  rbx, [rbp - 8]   ; восстанавливаем RBX этого уровня
    mov  rsp, rbp          ; эпилог: возвращаем RSP как было
    pop  rbp
    ret
```

## src/t5_stack/main.cpp

```cpp
// Тесты к заданию 5 (итоговое, вариант 1). Проверяют:
//   fact_rec       - готовая рекурсивная функция из методички (стек);
//   apply_sum      - вызов функции C++ по указателю из ассемблера;
//   hash_v         - хеш-функция варианта 1 (djb2: h=5381, h=h*33+c);
//   check_integrity- контроль целостности + callback on_tamper.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include "../common/check.hpp"

extern "C" {
    uint64_t fact_rec(uint64_t n); // готовая функция из методички (раздел 7.3)
    int64_t apply_sum(const int32_t* a, size_t n, int64_t (*f)(int32_t));
    uint32_t hash_v(const uint8_t* p, size_t n);   // вариант 1: djb2
    int check_integrity(const uint8_t* p, size_t n, uint32_t expected);
}

// Callback, который вызывается из ассемблера при обнаружении подмены данных.
// extern "C" - чтобы имя осталось простым (без _Z-кодирования) и компоновщик
// нашёл его по ссылке extern on_tamper из t5.asm.
static uint32_t g_tamper_actual = 0;    // какой хеш получил on_tamper
static uint32_t g_tamper_expected = 0;  // какое эталонное значение получил
static int g_tamper_calls = 0;           // сколько раз вызывали

extern "C" void on_tamper(uint32_t actual, uint32_t expected) {
    g_tamper_actual = actual;
    g_tamper_expected = expected;
    ++g_tamper_calls;
}

// Функции, которые передаём в apply_sum по указателю:
static int64_t sq(int32_t x) { return (int64_t)x * x; }        // квадрат
static int64_t twice(int32_t x) { return (int64_t)x * 2; }      // удвоение

int main() {
    std::setvbuf(stdout, nullptr, _IONBF, 0); // без буферизации: видно, на какой проверке упадём
    // --- fact_rec: рекурсия и кадры стека ---
    CHECK_EQ(fact_rec(0), (uint64_t)1);   // 0! = 1
    CHECK_EQ(fact_rec(1), (uint64_t)1);   // 1! = 1
    CHECK_EQ(fact_rec(5), (uint64_t)120);
    CHECK_EQ(fact_rec(20), (uint64_t)2432902008176640000ULL); // 20! - ещё влезает
    // 21! уже не помещается в uint64_t: умножение imul переполняется по
    // модулю 2^64, результат заворачивается на 14197454024290336768.
    CHECK_EQ(fact_rec(21), (uint64_t)14197454024290336768ULL);

    // --- apply_sum: вызов C++ функции из ассемблера по указателю ---
    {
        int32_t a[5] = {1, -2, 3, -4, 5};
        CHECK_EQ(apply_sum(a, 5, &sq), (int64_t)55);      // 1+4+9+16+25
        CHECK_EQ(apply_sum(a, 5, &twice), (int64_t)6);    // 2*(1-2+3-4+5)
        CHECK_EQ(apply_sum(a, 0, &sq), (int64_t)0);       // n = 0 - пустая сумма
        CHECK_EQ(apply_sum(a, 1, &sq), (int64_t)1);       // ровно один элемент

        // Массив из 100 элементов a[i] = i*1000: сумма квадратов = 328350000000.
        // Она не помещается в int32_t, но легко помещается в int64_t -
        // именно поэтому apply_sum возвращает int64_t и накапливает в RAX/R14.
        int32_t big[100];
        for (int i = 0; i < 100; ++i) big[i] = i * 1000;
        CHECK_EQ(apply_sum(big, 100, &sq), (int64_t)328350000000LL);
    }

    // --- hash_v: djb2 варианта 1. Эталонные значения посчитаны
    // независимой реализацией на Python: h=5381; h=(h*33+c) mod 2^32 ---
    {
        CHECK_EQ(hash_v((const uint8_t*)"", 0), (uint32_t)5381);          // пустой буфер
        CHECK_EQ(hash_v((const uint8_t*)"a", 1), (uint32_t)177670);       // один байт
        CHECK_EQ(hash_v((const uint8_t*)"\x00", 1), (uint32_t)177573);    // нулевой байт!
        CHECK_EQ(hash_v((const uint8_t*)"Hello, world!", 13), (uint32_t)3783759534u);

        uint8_t all[256];
        for (int i = 0; i < 256; ++i) all[i] = (uint8_t)i;
        CHECK_EQ(hash_v(all, 256), (uint32_t)2589693061u);                // все байты 0..255

        // Изменение ОДНОГО байта должно менять хеш:
        uint8_t buf[16];
        std::memcpy(buf, "payment 100 RUB", 16); // 15 символов + NUL-терминатор
        // Хешируем ровно строку (15 байт) - как если бы считали strlen:
        uint32_t h1 = hash_v(buf, 15);
        CHECK_EQ(h1, (uint32_t)2975188989u);
        buf[8] = '9';                       // подмена '1' -> '9': "payment 900 RUB"
        uint32_t h2 = hash_v(buf, 15);
        CHECK_EQ(h2, (uint32_t)422030853u);
        CHECK_EQ(h1 == h2, 0);               // хеши различаются - контроль работает
    }

    // --- check_integrity: контроль целостности платёжного поручения ---
    {
        uint8_t pay[16];
        std::memcpy(pay, "payment 100 RUB", 16); // 15 символов + NUL
        uint32_t expected = hash_v(pay, 15); // эталон: 2975188989 (проверено Python)

        g_tamper_calls = 0;
        CHECK_EQ(check_integrity(pay, 15, expected), 1);   // данные целы -> 1
        CHECK_EQ(g_tamper_calls, 0);                       // on_tamper не вызывался

        pay[8] = '9';                                       // подмена: "900 RUB"
        g_tamper_calls = 0;
        CHECK_EQ(check_integrity(pay, 15, expected), 0);      // подмена найдена -> 0
        CHECK_EQ(g_tamper_calls, 1);                          // callback вызван ровно раз
        CHECK_EQ(g_tamper_actual, (uint32_t)422030853u);       // полученный хеш
        CHECK_EQ(g_tamper_expected, (uint32_t)2975188989u);    // эталон

        // Пустой буфер: хеш = начальное значение 5381.
        CHECK_EQ(check_integrity(pay, 0, expected), 0);         // n=0 -> хеш 5381 != expected
        g_tamper_calls = 0;
        CHECK_EQ(check_integrity((const uint8_t*)"", 0, 5381), 1); // эталон верный -> 1
        CHECK_EQ(g_tamper_calls, 0);

        // Неправильный эталон для целых данных тоже должен ловиться:
        g_tamper_calls = 0;
        CHECK_EQ(check_integrity((const uint8_t*)"abc", 3, 5382), 0);
        CHECK_EQ(g_tamper_calls, 1);
    }

    CHECK_SUMMARY();
}
```

## src/t5_stack/t5.asm

```asm
; t5.asm - задание 5 (итоговое). Стек, вызовы функций и контроль целостности.
; Функции: apply_sum (вызывает функцию C++ по указателю) и check_integrity
; (сравнивает хеш с эталоном, при подмене вызывает on_tamper).
; Хеш-функция hash_v варианта 1 лежит в t5_var.asm.

%include "abi.inc"

section .text
global apply_sum
global check_integrity

extern hash_v        ; наша хеш-функция из t5_var.asm (другой файл)
extern on_tamper     ; функция на стороне C++ (обнаружена подмена данных)

; ---------------------------------------------------------------
; int64_t apply_sum(const int32_t* a, size_t n, int64_t (*f)(int32_t))
; вычислить сумму f(a[0]) + f(a[1]) + ... + f(a[n-1]).
; Вызов по указателю: call r13. Аргумент a[i] передаём в ARG1d.
;
; Правила из п. 7.2 методички:
;   1) сохраняем callee-saved регистры (RBX, R12-R15), которые используем;
;   2) перед call выравниваем RSP так, чтобы он был кратен 16;
;   3) резервируем теневую область SHADOW=32 байта (для Windows).
;
; Распределение по регистрам:
;   RBX = a (указатель на массив), R12 = n, R13 = f (указатель функции),
;   R14 = накопленная сумма, R15 = индекс i.
; ---------------------------------------------------------------
apply_sum:
    push rbx               ; сохраняем значения вызывающей стороны
    push r12
    push r13
    push r14
    push r15
                           ; на момент входа RSP = 8 (mod 16); после пяти
                           ; push: 8 + 40 = 48 -> RSP уже кратен 16,
                           ; но добавим ещё теневую область для call f:
    sub  rsp, SHADOW       ; 32 байта "теневых" под будущие вызовы (Windows)

    mov  rbx, ARG1         ; RBX = a
    mov  r12, ARG2         ; R12 = n
    mov  r13, ARG3         ; R13 = указатель на функцию f
    xor  r14, r14          ; сумма = 0 (xor - способ обнулить регистр; int64_t)
    xor  r15, r15          ; R15 = i = 0
.loop:
    cmp  r15, r12          ; i >= n? (size_t - сравнение беззнаковое)
    jae  .done             ; да - сумма накоплена
    ; --- готовим аргумент и вызываем f(a[i]) ---
    movsxd ARG1, dword [rbx + r15*4]
                           ; ARG1 = a[i]: читаем int32 из массива по адресу
                           ; rbx + i*4 и знаково расширяем до 64 бит
                           ; (movsxd требует 64-битный приёмник - поэтому
                           ; берём имя ARG1, а не ARG1d)
    call r13               ; rax = f(a[i]); вызов по указателю!
    add  r14, rax          ; сумма += результат функции
    inc  r15               ; следующий индекс
    jmp  .loop
.done:
    mov  rax, r14          ; результат (int64_t) - в RAX

    ; --- эпилог: восстановить всё как было ---
    add  rsp, SHADOW        ; освободить теневую область
    pop  r15               ; восстанавливаем в обратном порядке!
    pop  r14
    pop  r13
    pop  r12
    pop  rbx
    ret

; ---------------------------------------------------------------
; int check_integrity(const uint8_t* p, size_t n, uint32_t expected)
; вызвать hash_v(p, n); если результат равен expected - вернуть 1;
; иначе вызвать on_tamper(полученный, expected) и вернуть 0.
;
; Аргументы p и n для hash_v уже лежат в ARG1 и ARG2 - можно сразу call.
; А вот expected (ARG3) нужно сохранить ДО вызова: после call все
; volatile-регистры содержат мусор. Храним его в RBX (callee-saved).
; ---------------------------------------------------------------
check_integrity:
    push rbx               ; сохраняем RBX вызывающей стороны...
                           ; на момент входа RSP = 8 (mod 16), после одного
                           ; push RSP кратен 16 - уже годно для call.
                           ; Теневую область не резервируем: hash_v и on_tamper
                           ; сами создадут свои кадры; но по правилам Windows
                           ; вызывающая обязана дать 32 байта shadow - добавим:
    sub  rsp, SHADOW       ; теневая область по правилам Windows x64
                           ; (32 байта; кратно 16 - выравнивание не ломается)

    mov  ebx, ARG3d        ; RBX = expected. Запись в 32-битную часть ecx
                           ; автоматически обнулила старшие 32 бита rbx.
                           ; Сохранили ДО вызова hash_v - иначе потеряли бы!
                           ; ARG1=p и ARG2=n уже на своих местах - вызываем:
    call hash_v            ; rax = hash_v(p, n)
                           ; сравниваем с эталоном из RBX:
    cmp  eax, ebx          ; сравнить полученный хеш с эталоном (оба uint32_t)
    je   .ok               ; хеш совпал - данные не подменены

    ; --- подмена обнаружена: сообщаем функции C++ on_tamper ---
    ; первый аргумент on_tamper - полученный хеш (он в RAX),
    ; второй - эталон (он в RBX). Перекладываем в ARG1 и ARG2:
    mov  ARG1, rax         ; ARG1 = полученный (в Windows это rcx, в Linux rdi)
    mov  ARG2, rbx         ; ARG2 = expected     (в Windows это rdx, в Linux rsi)
    call on_tamper         ; вызываем уведомление о подмене
    xor  eax, eax          ; вернуть 0 (после call в RAX мусор!)
    add  rsp, SHADOW        ; эпилог: восстановить всё как было
    pop  rbx
    ret

.ok:
    mov  eax, 1            ; вернуть 1
    add  rsp, SHADOW
    pop  rbx
    ret
```

## src/t5_stack/t5_var.asm

```asm
; t5_var.asm - индивидуальная хеш-функция задания 5, ВАРИАНТ 1.
;
; Алгоритм djb2 (по таблице 6):
;   h = 5381
;   для каждого байта c: h = h * 33 + c   (всё над uint32_t)
; Умножение на 33 заменяем сдвигом и сложением: 33*h = 32*h + h,
; то есть h*33 = (h << 5) + h. Все вычисления в 32-битных регистрах -
; переполнение по модулю 2^32 здесь часть алгоритма и его не боимся.
;
; Распределение по регистрам:
;   ECX - накопленный хеш h (32 бита)
;   EDX - временная копия старого h для умножения на 33
;   EAX - очередной байт c и результат в конце
;   R10 - указатель чтения по буферу p
;   R11 - счётчик оставшихся байтов n (полных 64 бита, это size_t!)

%include "abi.inc"

section .text
global hash_v

hash_v:
    mov  r10, ARG1          ; r10 = p (указатель на данные) - СОХРАНЯЕМ СНАЧАЛА!
    mov  r11, ARG2          ; r11 = n (size_t - счётчик байтов, 64 бита)
    mov  ecx, 5381          ; h = 5381 (начальное значение djb2).
                            ; Важно: указатель уже спрятан в R10, поэтому
                            ; затирать ECX (=ARG1 по win64) теперь безопасно.
.loop:
    test r11, r11           ; пока не обработали все байты...
    jz   .done
    movzx eax, byte [r10]   ; c = очередной байт (без знака, 0..255)
                           ; h = h * 33 + c = (h << 5) + h + c
    mov  edx, ecx           ; сохранили старое h в edx
    shl  ecx, 5             ; ecx = h * 32
    add  ecx, edx           ; ecx = h * 33
    add  ecx, eax           ; h = h * 33 + c (переполнение по модулю 2^32 - это норма)
    inc  r10                ; следующий байт
    dec  r11                ; осталось на один меньше
    jmp  .loop
.done:
    mov  eax, ecx           ; результат (uint32_t) возвращаем в RAX
    ret
```
