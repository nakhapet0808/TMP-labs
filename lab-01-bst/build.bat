@echo off
where cl >nul 2>nul
if errorlevel 1 (
  set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
  if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" (
    for /f "usebackq tokens=*" %%I in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do call "%%I\VC\Auxiliary\Build\vcvars64.bat"
  )
)
where cl >nul 2>nul || (echo Run in x64 Native Tools Command Prompt for VS & exit /b 1)
cd /d "%~dp0"
cl /nologo /utf-8 /EHsc /std:c++17 /W3 main.cpp /Fe:program.exe
