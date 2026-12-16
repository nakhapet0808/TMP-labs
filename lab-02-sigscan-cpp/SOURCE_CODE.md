# Исходный код
Полный проект с исходными путями и тестами — в [project.zip](project.zip).

## build.bat

```batch
@echo off
cd /d "%~dp0"
setlocal enabledelayedexpansion
rem === сборка sigscan через MSVC cl.exe (cmake не требуется) ===
rem файл в cp866 - консольная OEM-кодировка этой системы, chcp не нужен

set "SRC=src\search.cpp src\scanner.cpp src\main.cpp"
set "MINIZ=third_party\miniz\miniz.c third_party\miniz\miniz_tdef.c third_party\miniz\miniz_tinfl.c third_party\miniz\miniz_zip.c"

rem --- если cl.exe не в PATH, ищем vcvarsall.bat (vswhere -> каталоги VS) ---
set "VCVARS="
where cl >nul 2>nul || set "NEED_VCVARS=1"
if defined NEED_VCVARS (
    set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
    if exist "!VSWHERE!" (
        for /f "usebackq delims=" %%i in (`"!VSWHERE!" -latest -products * -property installationPath`) do set "VSROOT=%%i"
    )
)
if defined VSROOT if exist "!VSROOT!\VC\Auxiliary\Build\vcvarsall.bat" set "VCVARS=!VSROOT!\VC\Auxiliary\Build\vcvarsall.bat"
if not defined VCVARS (
    for /d %%E in ("%ProgramFiles(x86)%\Microsoft Visual Studio\*\*") do if exist "%%~fE\VC\Auxiliary\Build\vcvarsall.bat" set "VCVARS=%%~fE\VC\Auxiliary\Build\vcvarsall.bat"
)
if defined VCVARS (
    echo [*] vcvars: !VCVARS!
    call "!VCVARS!" x64 >nul 2>nul
)

where cl >nul 2>nul
if errorlevel 1 (
    echo [!] cl.exe not found - запустите из Developer Command Prompt
    exit /b 1
)

if not exist build mkdir build
echo [*] compiling ...
cl /nologo /std:c++17 /EHsc /O2 /W3 /utf-8 /D_CRT_SECURE_NO_WARNINGS /Ithird_party\miniz ^
   /Fobuild\ /Febuild\sigscan.exe ^
   %SRC% %MINIZ% ^
   /link /SUBSYSTEM:CONSOLE
if errorlevel 1 (
    echo BUILD FAILED
    exit /b 1
)
echo BUILD OK -^> build\sigscan.exe
```

## src/main.cpp

```cpp
// sigscan — поиск сигнатуры в файлах, каталогах и ZIP-архивах (включая вложенные).
// На Windows входная точка wmain: пути приходят от ОС широкими строками
// (без потерь, независимо от ACP), а все выводимые строки — UTF-8.
#include "scanner.hpp"

#include "pathutil.hpp"

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <string>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

namespace {

void printUsage(const std::string& prog) {
    std::cout <<
        "sigscan - поиск сигнатуры в файлах и ZIP-архивах (включая вложенные).\n"
        "\n"
        "Использование:\n"
        "  " << prog << " <path> [options]\n"
        "\n"
        "Аргументы:\n"
        "  <path>          файл, каталог или ZIP-архив для сканирования.\n"
        "\n"
        "Опции:\n"
        "  --sig <s>       сигнатура (по умолчанию: TMP{VIRUS}); также --sig=<s>.\n"
        "  --depth <n>     максимальное число уровней архивов (по умолчанию: 3); также --depth=<n>.\n"
        "  --report <f>    записать результаты в CSV-файл f; также --report=<f>.\n"
        "  --list          список файлов и размеров (для ZIP также сжатый размер).\n"
        "  -h, --help      эта справка.\n"
        "\n"
        "Коды возврата:\n"
        "  0 - сигнатура не найдена; 1 - найдена; 2 - ошибка (аргументы/путь).\n"
        "\n"
        "Формат строк результата (консоль и отчёт): <path>;<offset1> <offset2> ...\n";
}

bool parseInt(const std::string& s, int& out) {
    try {
        size_t pos = 0;
        int v = std::stoi(s, &pos);
        if (pos != s.size()) return false;
        out = v;
        return true;
    } catch (...) {
        return false;
    }
}

// Общая реализация. args — UTF-8 строки на Windows / байты на POSIX;
// wargs — исходные широкие аргументы (на POSIX пусто). Индексы совпадают с argv.
int run(const std::vector<std::string>& args, const std::vector<std::wstring>& wargs) {
    std::string sig = "TMP{VIRUS}";
    int depth = 3;
    bool list = false;
    bool help = false;
    bool tooMany = false;
    std::filesystem::path target;      // путь сканирования (пуст = не задан)
    std::filesystem::path reportPath;  // CSV-отчёт (пуст = не писать)

    const std::string prog = args.empty() ? "sigscan" : args[0];

    // Путь из аргумента i: на Windows берём исходную широкую строку (без потерь),
    // на POSIX — байты. narrowPos — сдвиг внутри аргумента для формы --opt=VALUE.
    auto pathAt = [&](size_t i, size_t narrowPos) -> std::filesystem::path {
#ifdef _WIN32
        if (!wargs.empty()) return std::filesystem::path(wargs[i].substr(narrowPos));
#endif
        return std::filesystem::path(args[i].substr(narrowPos));
    };

    for (size_t i = 1; i < args.size(); ++i) {
        const std::string& a = args[i];
        if (a == "--list") list = true;
        else if (a == "-h" || a == "--help") {
            help = true;
        } else if (a == "--sig") {
            if (++i >= args.size()) { std::cerr << "error: option --sig requires a value\n"; return 2; }
            sig = args[i];
        } else if (a.rfind("--sig=", 0) == 0) {
            sig = a.substr(6);
        } else if (a == "--depth") {
            if (++i >= args.size()) { std::cerr << "error: option --depth requires a value\n"; return 2; }
            if (!parseInt(args[i], depth)) { std::cerr << "error: --depth requires an integer\n"; return 2; }
        } else if (a.rfind("--depth=", 0) == 0) {
            if (!parseInt(a.substr(8), depth)) { std::cerr << "error: --depth requires an integer\n"; return 2; }
        } else if (a == "--report") {
            if (++i >= args.size()) { std::cerr << "error: option --report requires a value\n"; return 2; }
            reportPath = pathAt(i, 0);
        } else if (a.rfind("--report=", 0) == 0) {
            reportPath = pathAt(i, 9);
        } else if (!a.empty() && a[0] == '-') {
            std::cerr << "error: unknown option: " << a << "\n";
            printUsage(prog);
            return 2;
        } else if (target.empty()) {
            target = pathAt(i, 0);
        } else {
            tooMany = true;
        }
    }

    if (help) { printUsage(prog); return 0; }
    if (tooMany || target.empty()) {
        if (tooMany) std::cerr << "error: too many arguments\n";
        else std::cerr << "error: no path specified\n";
        printUsage(prog);
        return 2;
    }
    if (sig.empty()) {
        std::cerr << "error: empty signature\n";
        return 2;
    }

    if (depth < 1 || depth > 64) { std::cerr << "error: depth must be 1..64\n"; return 2; }
    if (!reportPath.empty()) {
        std::error_code ec;
        if (std::filesystem::equivalent(target, reportPath, ec)) {
            std::cerr << "error: report would overwrite input\n"; return 2;
        }
    }
    sigscan::Scanner scanner(65536, list);
    auto t0 = std::chrono::steady_clock::now();
    std::vector<sigscan::Hit> hits;
    try {
        hits = scanner.scanPath(target, sig, depth);
    } catch (const std::exception& e) {
        std::cerr << "error: " << e.what() << "\n";
        return 2;
    }
    if (list) return scanner.errors() ? 2 : 0;
    auto t1 = std::chrono::steady_clock::now();
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(t1 - t0).count();

    // строки результата: <path>;<offsets через пробел> (формат по ТЗ)
    std::vector<std::string> lines;
    std::size_t totalHits = 0;
    for (const auto& h : hits) {
        std::string offs;
        for (std::size_t k = 0; k < h.offsets.size(); ++k) {
            if (k) offs += ' ';
            offs += std::to_string(h.offsets[k]);
        }
        lines.push_back(h.path + ";" + offs);
        totalHits += h.offsets.size();
    }
    for (const auto& l : lines) std::cout << l << "\n";

    // статистика
    std::cout << "--- scan statistics ---\n"
              << "files checked: " << scanner.filesChecked() << "\n"
              << "infected files: " << hits.size() << "\n"
              << "total hits: " << totalHits << "\n"
              << "errors: " << scanner.errors() << "\n"
              << "scan time: " << ms << " ms\n";

    // CSV-отчёт (те же строки, что и в консоли; UTF-8 без BOM)
    if (!reportPath.empty()) {
        std::FILE* f = sigscan::fopenWB(reportPath);
        if (!f) {
            std::cerr << "error: cannot write report: " << sigscan::displayPath(reportPath) << "\n";
            return 2;
        } else {
            for (const auto& l : lines) {
                std::fwrite(l.data(), 1, l.size(), f);
                std::putc('\n', f);
            }
            bool bad = std::ferror(f) != 0;
            if (std::fclose(f) != 0 || bad) {
                std::cerr << "error: failed writing report: " << sigscan::displayPath(reportPath) << "\n";
                return 2;
            }
        }
    }

    // Коды возврата по ТЗ: 1 — найдено; 2 — ошибка (в т.ч. повреждённый архив);
    // 0 — сигнатура не найдена и ошибок не было.
    if (!hits.empty()) return 1;
    return scanner.errors() > 0 ? 2 : 0;
}

} // namespace

#ifdef _WIN32
int wmain(int argc, wchar_t** argvw) {
    SetConsoleOutputCP(CP_UTF8);
    std::vector<std::string> args;
    std::vector<std::wstring> wargs;
    args.reserve((size_t)argc);
    wargs.reserve((size_t)argc);
    for (int i = 0; i < argc; ++i) {
        wargs.emplace_back(argvw[i]);
        args.push_back(sigscan::toUtf8(wargs.back()));
    }
    return run(args, wargs);
}
#else
int main(int argc, char** argv) {
    std::vector<std::string> args;
    std::vector<std::wstring> noW;
    for (int i = 0; i < argc; ++i) args.emplace_back(argv[i]);
    return run(args, noW);
}
#endif
```

## src/pathutil.hpp

```cpp
#pragma once
// Хелперы путей: на Windows пути передаются широкими строками (без потерь,
// независимо от системной кодовой страницы ACP), а все выводимые строки
// (консоль, CSV-отчёт, путь для miniz) — в UTF-8. На POSIX всё уже байты.
#include <cstdio>
#include <filesystem>
#include <string>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>

namespace sigscan {

// UTF-8 из широкой строки (lossless; не зависит от ACP системы).
inline std::string toUtf8(const std::wstring& s) {
    if (s.empty()) return {};
    int n = WideCharToMultiByte(CP_UTF8, 0, s.c_str(), (int)s.size(), nullptr, 0, nullptr, nullptr);
    std::string out((size_t)n, '\0');
    WideCharToMultiByte(CP_UTF8, 0, s.c_str(), (int)s.size(), out.data(), n, nullptr, nullptr);
    return out;
}

// Путь как UTF-8 строка: для вывода в консоль/отчёт и для передачи в miniz,
// который узкие пути трактует как UTF-8 (mz_utf8z_to_widechar -> _wfopen_s).
inline std::string displayPath(const std::filesystem::path& p) { return toUtf8(p.wstring()); }

// Относительный путь с разделителями '/' в виде UTF-8 (метки записей архива).
inline std::string genericDisplay(const std::filesystem::path& p) {
    std::wstring w = p.wstring();
    for (auto& c : w) if (c == L'\\') c = L'/';
    return toUtf8(w);
}

// Двоичное открытие по широкому пути — lossless для любого имени файла.
inline std::FILE* fopenRB(const std::filesystem::path& p) {
    std::FILE* f = nullptr;
    const std::wstring w = p.wstring();
    if (_wfopen_s(&f, w.c_str(), L"rb") != 0) return nullptr;
    return f;
}

inline std::FILE* fopenWB(const std::filesystem::path& p) {
    std::FILE* f = nullptr;
    const std::wstring w = p.wstring();
    if (_wfopen_s(&f, w.c_str(), L"wb") != 0) return nullptr;
    return f;
}

} // namespace sigscan
#else
namespace sigscan {

inline std::string toUtf8(const std::string& s) { return s; }
inline std::string displayPath(const std::filesystem::path& p) { return p.string(); }
inline std::string genericDisplay(const std::filesystem::path& p) { return p.generic_string(); }
inline std::FILE* fopenRB(const std::filesystem::path& p) { return std::fopen(p.string().c_str(), "rb"); }
inline std::FILE* fopenWB(const std::filesystem::path& p) { return std::fopen(p.string().c_str(), "wb"); }

} // namespace sigscan
#endif
```

## src/scanner.cpp

```cpp
#include "scanner.hpp"

#include "pathutil.hpp"
#include "search.hpp"

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <iostream>
#include <stdexcept>

// miniz 3.x — модульные заголовки (все с extern "C" внутри)
#include "miniz.h"

namespace sigscan {
namespace {

constexpr std::uint64_t kMaxUncompPerEntry = 256ull << 20; // защита от zip-bomb: 256 МиБ на запись
constexpr std::size_t kNameBuf = 1024;

bool looksLikeZip(const char* data, std::size_t size) {
    return size >= 4 &&
           (unsigned char)data[0] == 0x50 && (unsigned char)data[1] == 0x4B &&
           (unsigned char)data[2] == 0x03 && (unsigned char)data[3] == 0x04;
}

} // namespace

Scanner::Scanner(std::size_t blockSize, bool list) : m_list(list), m_blockSize(blockSize ? blockSize : 65536) {}

std::vector<Hit> Scanner::scanPath(const std::filesystem::path& path, const std::string& sig, int maxDepth) {
    namespace fs = std::filesystem;
    if (maxDepth < 1) maxDepth = 1; // верхний архив всегда открывается

    std::error_code ec;
    if (!fs::exists(path, ec)) throw std::runtime_error("path not found: " + displayPath(path));

    std::vector<Hit> hits;
    if (fs::is_directory(path, ec)) {
        // каталог: обходим все обычные файлы, метки — относительные пути через '/'
        std::vector<fs::path> files;
        fs::recursive_directory_iterator it(path, fs::directory_options::skip_permission_denied, ec);
        fs::recursive_directory_iterator end;
        for (; it != end && !ec; it.increment(ec)) {
            std::error_code tec;
            if (it->is_regular_file(tec) && !tec) files.push_back(it->path());
        }
        std::sort(files.begin(), files.end()); // детерминированный порядок
        for (const auto& f : files) {
            std::string rel = genericDisplay(fs::relative(f, path));
            if (m_list) {
                std::error_code err;
                auto bytes = fs::file_size(f, err);
                if (err) { ++m_errors; continue; }
                ++m_filesChecked;
                m_total += bytes;
                std::cout << rel << "\t" << bytes << "\n";
            } else scanOneFile(rel, f, sig, maxDepth, hits);
        }
    } else if (fs::is_regular_file(path, ec)) {
        // один файл: если это ZIP — метки записей без префикса архива,
        // иначе метка = путь как задан
        scanOneFile("", path, sig, maxDepth, hits);
    } else {
        throw std::runtime_error("path is neither a file nor a directory: " + displayPath(path));
    }
    if (m_list) std::cout << "Files: " << m_filesChecked << ", bytes: " << m_total << "\n";
    return hits;
}

void Scanner::scanOneFile(const std::string& label, const std::filesystem::path& diskPath,
                          const std::string& sig, int maxDepth, std::vector<Hit>& hits) {
    // читаем первые 4 байта, чтобы распознать ZIP (PK\x03\x04)
    std::FILE* f = fopenRB(diskPath);
    if (!f) {
        std::cerr << "error: cannot open file: " << displayPath(diskPath) << "\n";
        ++m_errors;
        return;
    }
    unsigned char head[4] = {0, 0, 0, 0};
    std::size_t got = std::fread(head, 1, 4, f);
    std::fclose(f);

    if (got == 4 && looksLikeZip((const char*)head, 4)) {
        // архив на диске: префикс меток — label (для каталога) или "" (одиночный файл).
        // miniz трактует узкий путь как UTF-8, поэтому передаём именно UTF-8 байты.
        const std::string u8path = displayPath(diskPath);
        mz_zip_archive zip;
        std::memset(&zip, 0, sizeof(zip));
        if (!mz_zip_reader_init_file(&zip, u8path.c_str(), 0)) {
            std::cerr << "error: cannot open archive: " << displayPath(diskPath) << "\n";
            ++m_errors;
            return;
        }
        processEntries(zip, label.empty() ? displayPath(diskPath.filename()) : label, sig, /*level=*/1, maxDepth, hits);
        mz_zip_reader_end(&zip);
    } else {
        // обычный файл: блочный поиск с перекрытием m-1 байт
        try {
            if (m_list) {
                m_total = std::filesystem::file_size(diskPath);
                std::cout << displayPath(diskPath) << "\t" << m_total << "\n";
                ++m_filesChecked;
                return;
            }
            auto offs = findAllInFile(diskPath, sig, m_blockSize);
            ++m_filesChecked;
            if (!offs.empty()) hits.push_back(Hit{label.empty() ? displayPath(diskPath) : label, offs});
        } catch (const std::exception& e) {
            std::cerr << "error: cannot scan file: " << displayPath(diskPath) << " (" << e.what() << ")\n";
            ++m_errors;
        }
    }
}

void Scanner::processEntries(mz_zip_archive& zip, const std::string& prefix, const std::string& sig,
                             int level, int maxDepth, std::vector<Hit>& hits) {
    mz_uint n = mz_zip_reader_get_num_files(&zip);
    for (mz_uint i = 0; i < n; ++i) {
        if (mz_zip_reader_is_file_a_directory(&zip, i)) continue; // каталоги не сканируем

        char nameBuf[kNameBuf];
        mz_zip_reader_get_filename(&zip, i, nameBuf, (mz_uint)kNameBuf);
        // miniz терминализует буфер нулём при успехе; длина из возврата может
        // включать терминатор — берём строку как C-строку, тогда '\x00' не попадёт.
        std::string entryName(nameBuf);
        if (entryName.empty()) entryName = "entry_" + std::to_string(i);
        // метка записи: без префикса для верхнего уровня, через '!' для вложенных
        std::string label = prefix.empty() ? entryName : prefix + "!" + entryName;

        if (mz_zip_reader_is_file_encrypted(&zip, i)) {
            std::cerr << "warning: encrypted file skipped: " << label << "\n";
            ++m_errors;
            continue;
        }

        mz_zip_archive_file_stat st;
        std::memset(&st, 0, sizeof(st));
        if (!mz_zip_reader_file_stat(&zip, i, &st)) {
            std::cerr << "error: cannot stat entry: " << label << "\n";
            ++m_errors;
            continue;
        }

        // защита от zip-bomb: проверяем заявленный размер ДО распаковки
        if (m_list) {
            std::cout << label << "\t" << st.m_uncomp_size << "\t" << st.m_comp_size << "\n";
            m_total += st.m_uncomp_size;
            ++m_filesChecked;
            continue;
        }
        if ((std::uint64_t)st.m_uncomp_size > kMaxUncompPerEntry) {
            std::cerr << "warning: zip-bomb protection, entry skipped: " << label
                      << " (uncompressed size " << st.m_uncomp_size << ")\n";
            ++m_errors;
            continue;
        }

        // распаковка в собственный буфер (miniz ничего не выделяет под архив)
        std::vector<char> data((std::size_t)st.m_uncomp_size);
        if (!data.empty()) {
            if (!mz_zip_reader_extract_to_mem_no_alloc(&zip, i, data.data(), data.size(), 0, NULL, 0)) {
                std::cerr << "error: cannot extract entry: " << label << "\n";
                ++m_errors;
                continue;
            }
        }

        ++m_filesChecked;
        auto offs = findAll(std::string_view(data.data(), data.size()), std::string_view(sig));
        if (!offs.empty()) hits.push_back(Hit{label, offs});

        // вложенный архив: открываем, пока не достигли предела глубины
        if (level < maxDepth && looksLikeZip(data.data(), data.size())) {
            mz_zip_archive inner;
            std::memset(&inner, 0, sizeof(inner));
            // init_mem НЕ копирует буфер — data должен жить до end(); держим его в этой области
            if (!mz_zip_reader_init_mem(&inner, data.data(), data.size(), 0)) {
                std::cerr << "error: cannot open nested archive: " << label << "\n";
                ++m_errors;
                continue;
            }
            processEntries(inner, label, sig, level + 1, maxDepth, hits);
            mz_zip_reader_end(&inner);
        }
    }
}

} // namespace sigscan
```

## src/scanner.hpp

```cpp
#pragma once

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <string>
#include <vector>

#include "miniz.h"  // амальгамный заголовок miniz: типы + reader-API

namespace sigscan {

// Найденное «заражённое» имя: метка файла/записи архива + смещения сигнатуры.
struct Hit {
    std::string path;                  // имя записи или цепочка через '!' для вложенных архивов (UTF-8)
    std::vector<std::size_t> offsets;  // смещения всех вхождений сигнатуры внутри файла
};

class Scanner {
public:
    explicit Scanner(std::size_t blockSize = 65536, bool list = false);

    // Сканирует файл, каталог (рекурсивно) или ZIP-архив.
    // Путь — std::filesystem::path (на Windows wide-строка, без потерь).
    // maxDepth — максимальное число уровней архивов, которые открываются
    // (верхний архив — уровень 1; вложенный открывается, если level < maxDepth).
    // Бросает std::runtime_error, если верхний путь недоступен.
    std::vector<Hit> scanPath(const std::filesystem::path& path, const std::string& sig, int maxDepth);

    std::size_t filesChecked() const { return m_filesChecked; }
    std::size_t errors() const { return m_errors; }

private:
    void scanOneFile(const std::string& label, const std::filesystem::path& diskPath,
                     const std::string& sig, int maxDepth, std::vector<Hit>& hits);
    void processEntries(mz_zip_archive& zip, const std::string& prefix, const std::string& sig,
                        int level, int maxDepth, std::vector<Hit>& hits);

    bool m_list;
    std::uintmax_t m_total = 0;
    std::size_t m_blockSize;
    std::size_t m_filesChecked = 0;
    std::size_t m_errors = 0;
};

} // namespace sigscan
```

## src/search.cpp

```cpp
#include "search.hpp"

#include "pathutil.hpp"

#include <algorithm>
#include <cstdio>
#include <cstdint>
#include <functional>  // std::boyer_moore_horspool_searcher в MSVC объявлен здесь
#include <stdexcept>
#include <vector>

namespace sigscan {

std::vector<std::size_t> findAll(std::string_view haystack, std::string_view needle) {
    std::vector<std::size_t> offsets;
    if (needle.empty() || haystack.size() < needle.size()) return offsets;

    // Бойер–Мура–Хорспул: таблица пропусков строится один раз, поиск идёт
    // с конца образца, за один шаг может сдвинуться на целую длину сигнатуры.
    std::boyer_moore_horspool_searcher searcher(needle.begin(), needle.end());

    auto it = haystack.begin();
    const auto end = haystack.end();
    while (it != end) {
        auto found = std::search(it, end, searcher);
        if (found == end) break;
        offsets.push_back(static_cast<std::size_t>(found - haystack.begin()));
        it = found + 1; // продолжаем со следующего байта: ищем и перекрывающиеся вхождения
    }
    return offsets;
}

std::vector<std::size_t> findAllInFile(const std::filesystem::path& path, std::string_view sig,
                                        std::size_t blockSize) {
    if (blockSize == 0) blockSize = 65536;
    const std::size_t m = sig.size();
    std::vector<std::size_t> offsets;
    if (m == 0) return offsets;

    // Открытие по широкому пути (_wfopen_s): lossless для любого имени файла.
    std::FILE* in = fopenRB(path);
    if (!in) throw std::runtime_error("не удалось открыть файл: " + displayPath(path));

    const std::size_t overlap = m - 1; // сколько байт переносим между блоками
    std::vector<char> carry;            // последние `overlap` байт предыдущего блока
    std::vector<char> chunk(blockSize);
    std::size_t filePos = 0;            // абсолютное смещение следующего читаемого байта

    while (true) {
        const std::size_t got = std::fread(chunk.data(), 1, blockSize, in);
        if (got == 0) {
            const bool bad = std::ferror(in) != 0;
            std::fclose(in);
            if (bad) throw std::runtime_error("не удалось прочитать файл: " + displayPath(path));
            break;
        }
        const std::size_t n = got;

        // Окно = хвост предыдущего блока + новый блок. Абсолютное смещение
        // первого байта окна: filePos - carry.size(). Перекрытие m-1 гарантирует,
        // что каждое вхождение найдено ровно один раз (ни дублей, ни пропусков).
        const std::size_t windowBase = filePos - carry.size();
        std::vector<char> window;
        window.reserve(carry.size() + n);
        window.insert(window.end(), carry.begin(), carry.end());
        window.insert(window.end(), chunk.begin(),
                     chunk.begin() + static_cast<std::ptrdiff_t>(n));

        for (std::size_t o : findAll(std::string_view(window.data(), window.size()), sig))
            offsets.push_back(windowBase + o);

        filePos += n;
        const std::size_t keep = overlap < window.size() ? overlap : window.size();
        carry.assign(window.end() - static_cast<std::ptrdiff_t>(keep), window.end());
    }
    return offsets;
}

} // namespace sigscan
```

## src/search.hpp

```cpp
#pragma once

#include <cstddef>
#include <filesystem>
#include <string_view>
#include <vector>

namespace sigscan {

/// Ищет все вхождения needle в haystack (алгоритм Бойера–Мура–Хорспула).
/// Возвращает смещения по возрастанию; пустая сигнатура даёт пустой вектор.
std::vector<std::size_t> findAll(std::string_view haystack, std::string_view needle);

/// Ищет сигнатуру в файле на диске, читая его блоками с перекрытием m-1 байт,
/// чтобы находить вхождения, пересекающие границу блока (big/dump_large.bin).
/// Путь — std::filesystem::path: на Windows открывается по широкому имени.
/// Бросает std::runtime_error, если файл не открывается или читается с ошибкой.
std::vector<std::size_t> findAllInFile(const std::filesystem::path& path, std::string_view sig,
                                        std::size_t blockSize = 65536);

} // namespace sigscan
```

## verify.py

```python
from pathlib import Path
import os,subprocess,io,zipfile,tempfile,sys
os.chdir(Path(__file__).parent)
exe=Path(sys.argv[1] if len(sys.argv)>1 else 'build/sigscan.exe').resolve()
archive=Path('samples_v01.zip')
sig=b'TMP{VIRUS}'
want={}
def positions(s,needle):
    i=s.find(needle)
    while i>=0:
        yield i
        i=s.find(needle,i+1)
def inspect_zip(data,prefix=''):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():
            content=z.read(name)
            if content.startswith(b'PK\x03\x04'): inspect_zip(content,prefix+name+'!')
            else:
                found=list(positions(content,sig))
                if found: want[prefix+name]=found
def parse(lines):
    pairs=[l.split(';') for l in lines if ';' in l]
    result={name.removeprefix(archive.name+'!'):list(map(int,nums.split())) for name,nums in pairs}
    assert len(result)==len(pairs)
    return result
def test(rc,*args):
    p=subprocess.run([exe,*args],capture_output=True,encoding='utf8',timeout=15)
    assert p.returncode==rc,(args,p.returncode,p.stdout,p.stderr)
    print('PASS',*args,'rc=',rc)
    return p.stdout.splitlines()
raw=archive.read_bytes()
print('Raw ZIP offsets (metadata included):',list(positions(raw,sig)))
inspect_zip(raw)
reference={a:list(map(int,c.split())) for a,b,c in (l.split('\t') for l in Path('_etalon/sig_table1.txt').read_text('utf-8-sig').splitlines() if l.strip())}
assert want==reference
print('Independent zipfile + bytes.find:',len(want),'files,',sum(map(len,want.values())),'matches')
lines=test(1,archive)
assert parse(lines)==want
print('\n'.join(lines))
assert parse(test(1,'unpacked'))==want
assert parse(test(1,archive,'--depth','1'))=={n:v for n,v in want.items() if '!' not in n}
assert not parse(test(0,'unpacked/empty/empty.dat'))
test(2,'nothing.zip')
assert 'Использование:' in test(2)
assert parse(test(1,'unpacked','--sig','TMP{V1RUS}'))=={'docs/report.txt':[2252]}
assert parse(test(1,archive,'--report','report_test.csv'))==want
assert parse(Path('report_test.csv').read_text('utf8').splitlines())==want
for target in [archive,'unpacked']:
    assert 'Files: 31, bytes: 3509713' in test(0,target,'--list')
test(2,archive,'--depth','-1')
test(2,archive,'--report','no_such_dir/result.csv')
with tempfile.TemporaryDirectory() as t:
    f=Path(t)/'данные.bin'
    f.write_bytes(b'x'*65534+b'aaaaa')
    assert list(parse(test(1,f,'--sig','aaa')).values())==[[65534,65535,65536]]
    test(2,f,'--report',f)
    assert f.stat().st_size==65539
    f.write_bytes(b'PK\x03\x04bad')
    test(2,f)
    with zipfile.ZipFile(f,'w') as z: z.writestr('abc.txt',sig)
    assert list(parse(test(1,f)).values())==[[0]]
print('T1-T8 and extra checks PASS')
```
