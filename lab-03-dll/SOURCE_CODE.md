# Исходный код
Полный проект с исходными путями и тестами — в [project.zip](project.zip).

## build_all.bat

```batch
@echo off
where cl >nul 2>nul
if errorlevel 1 (
  set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
  if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" (
    for /f "usebackq tokens=*" %%I in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do call "%%I\VC\Auxiliary\Build\vcvars64.bat"
  )
)
where cl >nul 2>nul || (echo Run in x64 Native Tools Command Prompt for VS & exit /b 1)

cd /d "%~dp0task1_2_MathLib"
cl /nologo /utf-8 /EHsc /LD /DMATHLIB_EXPORTS MathLib.cpp || exit /b 1
cl /nologo /utf-8 /EHsc main_menu.cpp MathLib.lib /Fe:menu_client.exe || exit /b 1

cd /d "%~dp0task3_ArrayLib"
cl /nologo /utf-8 /EHsc /LD /DARRAYLIB_EXPORTS ArrayLib.cpp || exit /b 1
cl /nologo /utf-8 /EHsc client_array.cpp ArrayLib.lib /Fe:array_client.exe || exit /b 1

cd /d "%~dp0task4_Geometry"
cl /nologo /utf-8 /EHsc /LD Geometry.cpp || exit /b 1
cl /nologo /utf-8 /EHsc client_geometry.cpp /Fe:geometry_client.exe || exit /b 1

cd /d "%~dp0task5_Statistics"
cl /nologo /utf-8 /EHsc /LD Statistics.cpp || exit /b 1
cl /nologo /utf-8 /EHsc client_stats.cpp /Fe:stats_client.exe || exit /b 1

echo BUILD OK
```

## task1_2_MathLib/MathLib.cpp

```cpp
#include <climits>
// MathLib.dll - задачи 1 и 2 из практикума
#include "MathLib.h"
#include <iostream>

static int checked(long long n) {
    if (n < INT_MIN || n > INT_MAX) {
        std::cerr << "Ошибка: переполнение int\n";
        return 0;
    }
    return static_cast<int>(n);
}

extern "C" {
    MATHLIB_API int add(int a, int b) {
        return checked((long long)a + b);
    }

    MATHLIB_API int subtract(int a, int b) {
        return checked((long long)a - b);
    }

    MATHLIB_API int multiply(int a, int b) {
        return checked((long long)a * b);
    }

    MATHLIB_API double divide(double a, double b) {
        // проверка деления на ноль: выводим сообщение об ошибке и возвращаем 0
        if (b == 0) {
            std::cerr << "Ошибка: деление на ноль\n";
            return 0;
        }
        return a / b;
    }

    // дополнительное требование задачи 2: остаток от деления
    MATHLIB_API int int_remainder(int a, int b) {
        if (b == 0) {
            std::cerr << "Ошибка: деление на ноль\n";
            return 0;
        }
        return b == -1 ? 0 : a % b;
    }
}
```

## task1_2_MathLib/MathLib.h

```cpp
#pragma once

#ifdef MATHLIB_EXPORTS
#define MATHLIB_API __declspec(dllexport)
#else
#define MATHLIB_API __declspec(dllimport)
#endif

extern "C" {
    MATHLIB_API int add(int a, int b);
    MATHLIB_API int subtract(int a, int b);
    MATHLIB_API int multiply(int a, int b);
    MATHLIB_API double divide(double a, double b);
    // дополнительное требование: остаток от деления двух целых чисел
    MATHLIB_API int int_remainder(int a, int b);
}
```

## task1_2_MathLib/main_menu.cpp

```cpp
#include <windows.h>
// Клиентское приложение с меню для MathLib.dll (задачи 1-2)
#include <iostream>
#include "MathLib.h"

using namespace std;

int main() {
    SetConsoleOutputCP(CP_UTF8);
    int choice;
    while (true) {
        cout << "1 - Сложение\n";
        cout << "2 - Вычитание\n";
        cout << "3 - Умножение\n";
        cout << "4 - Деление\n";
        cout << "5 - Остаток от деления\n";
        cout << "0 - Выход\n";
        cout << "Выбор: ";
        if (!(cin >> choice)) break;
        if (choice == 0) break;

        if (choice < 1 || choice > 5) { cerr << "Неверный пункт меню\n"; continue; }
        int a, b;
        cout << "Первое число: ";
        if (!(cin >> a)) { cerr << "Ошибка ввода\n"; return 1; }
        cout << "Второе число: ";
        if (!(cin >> b)) { cerr << "Ошибка ввода\n"; return 1; }
        if ((choice == 4 || choice == 5) && b == 0) {
            cerr << "Ошибка: деление на ноль\n";
            continue;
        }

        switch (choice) {
            case 1:
                cout << "Результат: " << add(a, b) << endl;
                break;
            case 2:
                cout << "Результат: " << subtract(a, b) << endl;
                break;
            case 3:
                cout << "Результат: " << multiply(a, b) << endl;
                break;
            case 4:
                cout << "Результат: " << divide(a, b) << endl;
                break;
            case 5:
                cout << "Результат: " << int_remainder(a, b) << endl;
                break;
            default:
                cout << "Неверный пункт меню\n";
                break;
        }
    }
    return 0;
}
```

## task3_ArrayLib/ArrayLib.cpp

```cpp
#include <climits>
// ArrayLib.dll - задача 3 из практикума (передача массива в DLL)
#include "ArrayLib.h"

extern "C" {
    // все функции проверяют указатель и размер, исходный массив не меняют
    ARRAYLIB_API int array_sum(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        long long sum = 0;
        for (int i = 0; i < size; i++) {
            sum += data[i];
        }
        return sum < INT_MIN || sum > INT_MAX ? 0 : (int)sum;
    }

    ARRAYLIB_API int array_min(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        int min = data[0];
        for (int i = 1; i < size; i++) {
            if (data[i] < min) min = data[i];
        }
        return min;
    }

    ARRAYLIB_API int array_max(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        int max = data[0];
        for (int i = 1; i < size; i++) {
            if (data[i] > max) max = data[i];
        }
        return max;
    }

    ARRAYLIB_API double array_average(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        // вещественное деление: суммируем в long long чтобы не переполнить int
        long long sum = 0;
        for (int i = 0; i < size; i++) {
            sum += data[i];
        }
        return (double)sum / size;
    }

    // дополнительное требование: сколько элементов массива больше value
    ARRAYLIB_API int count_greater(const int* data, int size, int value) {
        if (data == nullptr || size <= 0) return 0;
        int count = 0;
        for (int i = 0; i < size; i++) {
            if (data[i] > value) count++;
        }
        return count;
    }
}
```

## task3_ArrayLib/ArrayLib.h

```cpp
#pragma once

#ifdef ARRAYLIB_EXPORTS
#define ARRAYLIB_API __declspec(dllexport)
#else
#define ARRAYLIB_API __declspec(dllimport)
#endif

extern "C" {
    ARRAYLIB_API int array_sum(const int* data, int size);
    ARRAYLIB_API int array_min(const int* data, int size);
    ARRAYLIB_API int array_max(const int* data, int size);
    ARRAYLIB_API double array_average(const int* data, int size);
    // дополнительное требование: количество элементов больше заданного числа
    ARRAYLIB_API int count_greater(const int* data, int size, int value);
}
```

## task3_ArrayLib/client_array.cpp

```cpp
#include <windows.h>
// Клиент для ArrayLib.dll - проверяет все контрольные наборы данных из задания
#include <iostream>
#include "ArrayLib.h"

using namespace std;

int main() {
    SetConsoleOutputCP(CP_UTF8);
    // контрольные наборы данных из задания
    int arrays[4][5] = {
        { 4, -2, 7, 10, 1 },
        { 5, 0, 0, 0, 0 },      // набор {5} дополнен нулями для одинакового размера
        { -4, -8, -1, 0, 0 },   // набор {-4,-8,-1} дополнен нулями
        { 0, 0, 0, 0, 0 }
    };
    int sizes[4] = { 5, 1, 3, 3 };

    cout << "Массив\tСумма\tМинимум\tМаксимум\tСреднее\tКол-во > 0\n";
    for (int t = 0; t < 4; t++) {
        int size = sizes[t];
        cout << "{";
        for (int i = 0; i < size; i++) {
            cout << arrays[t][i];
            if (i + 1 < size) cout << ",";
        }
        cout << "}\t"
             << array_sum(arrays[t], size) << "\t"
             << array_min(arrays[t], size) << "\t"
             << array_max(arrays[t], size) << "\t"
             << array_average(arrays[t], size) << "\t"
             << count_greater(arrays[t], size, 0) << "\n";
    }

    // проверка nullptr и size <= 0
    cout << "Проверка nullptr: sum=" << array_sum(nullptr, 5) << endl;
    cout << "Проверка size=0: sum=" << array_sum(arrays[0], 0) << endl;
    return 0;
}
```

## task4_Geometry/Geometry.cpp

```cpp
// Geometry.dll - задача 4 из практикума
// Экспортируемые функции вызываются динамически через LoadLibraryA/GetProcAddress,
// поэтому клиентский файл не подключает .lib библиотеку.
#include <cmath>

extern "C" {
    __declspec(dllexport) double rectangle_area(double width, double height) {
        return width * height;
    }

    // дополнительная функция: площадь круга
    __declspec(dllexport) double circle_area(double radius) {
        const double PI = 3.14159265358979323846;
        return PI * radius * radius;
    }
}
```

## task4_Geometry/client_geometry.cpp

```cpp
// Клиент для Geometry.dll - динамическая загрузка без .lib (задача 4)
#include <windows.h>
#include <iostream>

using namespace std;

typedef double (*RectFunc)(double, double);
typedef double (*CircleFunc)(double);

int main() {
    SetConsoleOutputCP(CP_UTF8);
    HMODULE lib = LoadLibraryA("Geometry.dll");
    if (lib == nullptr) {
        cerr << "Ошибка: не удалось загрузить Geometry.dll\n";
        return 1;
    }

    RectFunc rectangle_area = (RectFunc)GetProcAddress(lib, "rectangle_area");
    CircleFunc circle_area = (CircleFunc)GetProcAddress(lib, "circle_area");
    if (rectangle_area == nullptr || circle_area == nullptr) {
        cerr << "Ошибка: не найдена одна из функций в Geometry.dll\n";
        FreeLibrary(lib);
        return 1;
    }

    int choice;
    while (true) {
        cout << "1 - Площадь прямоугольника\n";
        cout << "2 - Площадь круга\n";
        cout << "0 - Выход\n";
        cout << "Выбор: ";
        if (!(cin >> choice)) break;
        if (choice == 0) break;

        if (choice == 1) {
            double width, height;
            cout << "Введите ширину: ";
            cin >> width;
            cout << "Введите высоту: ";
            cin >> height;
            if (cin.fail()) {
                cerr << "Ошибка: введены не числа\n";
                FreeLibrary(lib);
                return 1;
            }
            if (width < 0 || height < 0) {
                cerr << "Ошибка: размеры должны быть неотрицательными\n";
                continue;
            }
            cout << "Площадь прямоугольника: " << rectangle_area(width, height) << endl;
        } else if (choice == 2) {
            double radius;
            cout << "Введите радиус: ";
            cin >> radius;
            if (cin.fail()) {
                cerr << "Ошибка: введены не числа\n";
                FreeLibrary(lib);
                return 1;
            }
            if (radius < 0) {
                cerr << "Ошибка: радиус должен быть неотрицательным\n";
                continue;
            }
            cout << "Площадь круга: " << circle_area(radius) << endl;
        } else {
            cout << "Неверный пункт меню\n";
        }
    }

    FreeLibrary(lib);
    return 0;
}
```

## task5_Statistics/Statistics.cpp

```cpp
#include <climits>
// Statistics.dll - задача 5 из практикума (статистика по массиву)
extern "C" {
    __declspec(dllexport) int stats_sum(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        long long sum = 0;
        for (int i = 0; i < size; i++) {
            sum += data[i];
        }
        return sum < INT_MIN || sum > INT_MAX ? 0 : (int)sum;
    }

    __declspec(dllexport) double stats_average(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        long long sum = 0;
        for (int i = 0; i < size; i++) {
            sum += data[i];
        }
        return (double)sum / size;
    }

    __declspec(dllexport) int stats_count_positive(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        int count = 0;
        for (int i = 0; i < size; i++) {
            if (data[i] > 0) count++;
        }
        return count;
    }

    __declspec(dllexport) int stats_count_negative(const int* data, int size) {
        if (data == nullptr || size <= 0) return 0;
        int count = 0;
        for (int i = 0; i < size; i++) {
            if (data[i] < 0) count++;
        }
        return count;
    }

    __declspec(dllexport) const char* stats_version() {
        return "Statistics DLL version 1.0";
    }
}
```

## task5_Statistics/client_stats.cpp

```cpp
// Клиент для Statistics.dll - динамическая загрузка всех функций (задача 5)
#include <windows.h>
#include <iostream>

using namespace std;

typedef int (*SumFunc)(const int*, int);
typedef double (*AvgFunc)(const int*, int);
typedef int (*CountFunc)(const int*, int);
typedef const char* (*VersionFunc)();

int main() {
    SetConsoleOutputCP(CP_UTF8);
    HMODULE lib = LoadLibraryA("Statistics.dll");
    if (lib == nullptr) {
        cerr << "Ошибка: не удалось загрузить Statistics.dll\n";
        return 1;
    }

    SumFunc stats_sum = (SumFunc)GetProcAddress(lib, "stats_sum");
    AvgFunc stats_average = (AvgFunc)GetProcAddress(lib, "stats_average");
    CountFunc stats_count_positive = (CountFunc)GetProcAddress(lib, "stats_count_positive");
    CountFunc stats_count_negative = (CountFunc)GetProcAddress(lib, "stats_count_negative");
    VersionFunc stats_version = (VersionFunc)GetProcAddress(lib, "stats_version");

    if (!stats_sum || !stats_average || !stats_count_positive || !stats_count_negative || !stats_version) {
        cerr << "Ошибка: не все функции найдены в Statistics.dll\n";
        FreeLibrary(lib);
        return 1;
    }

    int data[] = { 12, -4, 0, 7, -9, 15, 3, -1, 8, 0 };
    int size = sizeof(data) / sizeof(data[0]);

    cout << "Массив: ";
    for (int i = 0; i < size; i++) {
        cout << data[i];
        if (i + 1 < size) cout << ", ";
    }
    cout << endl;

    cout << "Сумма: " << stats_sum(data, size) << endl;
    cout << "Среднее: " << stats_average(data, size) << endl;
    cout << "Количество положительных: " << stats_count_positive(data, size) << endl;
    cout << "Количество отрицательных: " << stats_count_negative(data, size) << endl;
    cout << "Версия: " << stats_version() << endl;

    FreeLibrary(lib);
    return 0;
}
```

## verify.py

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import shutil, os
os.chdir(Path(__file__).parent)
def test(n, data='', rc=0, items=(),missing=False):
    exe=next(Path('.').glob('task'+str(n)+'*/*.exe')).resolve()
    with TemporaryDirectory() as temp:
        if missing: exe=Path(shutil.copy(exe,temp))
        p=run([exe],cwd=exe.parent,input=data,capture_output=True,encoding='utf8',timeout=8)
        out=p.stdout+p.stderr
        assert p.returncode==rc and all(v in out for v in items),out
        print('PASS',exe.name,'input=',repr(data),'code=',rc)
        print(out.strip())
test(1,'1 7 5 2 7 5 3 7 5 4 7 2 5 7 5 4 7 0 5 7 0 0',0,['Результат: '+v+'\n' for v in ('12','2','35','3.5')]+['деление на ноль'])
test(1,'1 x',1,['Ошибка ввода'])
test(1,'5 -2147483648 -1 0',0,['Результат: 0'])
test(3,items=['{4,-2,7,10,1}\t20\t-2\t10\t4\t4','{5}\t5\t5\t5\t5\t1','{-4,-8,-1}\t-13\t-8\t-1\t-4.33333\t0','{0,0,0}\t0\t0\t0\t0\t0','nullptr: sum=0','size=0: sum=0'])
test(4,'1 3 4 2 2 1 -1 2 2 -1 0',0,['прямоугольника: 12','круга: 12.5664','размеры','радиус должен'])
test(4,'2 x',1,['не числа'])
test(5,items=['Сумма: 31','Среднее: 3.1','положительных: 5','отрицательных: 3','Statistics DLL version 1.0'])
for i in [4,5]: test(i,rc=1,items=['не удалось загрузить'],missing=True)
print('9/9 PASS')
```

## verify_algorithms_linux.py

```python
"""Portable checks of the exported calculations (not Windows DLL loading)."""
import ctypes as c
from pathlib import Path
import math
import os
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parent
def run():
    with tempfile.TemporaryDirectory() as d:
        libs={}
        for name,folder in [('MathLib','task1_2_MathLib'),('ArrayLib','task3_ArrayLib'),('Geometry','task4_Geometry'),('Statistics','task5_Statistics')]:
            lib=Path(d)/('lib'+name+'.so')
            subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Wpedantic','-shared','-fPIC','-D__declspec(x)=',str(ROOT/folder/(name+'.cpp')),'-o',str(lib)],check=True)
            libs[name]=c.CDLL(str(lib))
        n=0
        def call(lib,fn,restype,argtypes,args,want):
            nonlocal n
            f=getattr(libs[lib],fn);f.restype=restype;f.argtypes=argtypes
            got=f(*args)
            assert math.isclose(got,want,rel_tol=1e-12) if isinstance(want,float) else got==want,(fn,got,want)
            n+=1;print("PASS",lib,fn,got)
        for f,w in [('add',12),('subtract',2),('multiply',35),('int_remainder',2)]:
            call('MathLib',f,c.c_int,[c.c_int,c.c_int],[7,5],w)
        call('MathLib','divide',c.c_double,[c.c_double,c.c_double],[7,2],3.5)
        call('MathLib','divide',c.c_double,[c.c_double,c.c_double],[7,0],0.0)
        call('MathLib','int_remainder',c.c_int,[c.c_int,c.c_int],[-2147483648,-1],0)
        a=(c.c_int*5)(4,-2,7,10,1)
        p=c.POINTER(c.c_int)
        for f,w in [('array_sum',20),('array_min',-2),('array_max',10)]:
            call('ArrayLib',f,c.c_int,[p,c.c_int],[a,5],w)
        call('ArrayLib','array_average',c.c_double,[p,c.c_int],[a,5],4.0)
        call('ArrayLib','count_greater',c.c_int,[p,c.c_int,c.c_int],[a,5,0],4)
        call('ArrayLib','array_sum',c.c_int,[p,c.c_int],[None,5],0)
        call('Geometry','rectangle_area',c.c_double,[c.c_double,c.c_double],[3,4],12.0)
        call('Geometry','circle_area',c.c_double,[c.c_double],[2],4*math.pi)
        a=(c.c_int*10)(12,-4,0,7,-9,15,3,-1,8,0)
        for f,w in [('stats_sum',31),('stats_count_positive',5),('stats_count_negative',3)]:
            call('Statistics',f,c.c_int,[p,c.c_int],[a,10],w)
        call('Statistics','stats_average',c.c_double,[p,c.c_int],[a,10],3.1)
        call('Statistics','stats_version',c.c_char_p,[],[],b'Statistics DLL version 1.0')
        print(f"{n}/{n} exported calculation checks PASS; Windows loading not tested")
if __name__=='__main__':run()
```
