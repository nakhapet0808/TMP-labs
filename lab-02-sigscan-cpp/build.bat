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
