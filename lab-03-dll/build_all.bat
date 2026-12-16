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

