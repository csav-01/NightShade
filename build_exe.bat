@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "NIGHTSIGHT_BUILD_PY=.venv\Scripts\python.exe"

if exist "%NIGHTSIGHT_BUILD_PY%" (
    "%NIGHTSIGHT_BUILD_PY%" -c "import sys" >nul 2>&1
    if not errorlevel 1 goto environment_ready
)

if exist ".venv\" (
    echo Moving an unusable Python environment out of the way...
    ren ".venv" ".venv-stale-%RANDOM%-%RANDOM%"
    if errorlevel 1 goto fail
)

echo Creating the NightShade Python environment...
python -m venv .venv
if errorlevel 1 py -3 -m venv .venv
if errorlevel 1 goto fail
if not exist "%NIGHTSIGHT_BUILD_PY%" goto fail
"%NIGHTSIGHT_BUILD_PY%" -c "import sys" || goto fail

:environment_ready
if /i "%~1"=="--launcher" goto launcher

echo Checking build dependencies...
"%NIGHTSIGHT_BUILD_PY%" -m pip install --disable-pip-version-check -r requirements.txt "pyinstaller>=6.20,<7"
if errorlevel 1 goto launcher

echo Building NightSight.exe...
"%NIGHTSIGHT_BUILD_PY%" -m PyInstaller --noconfirm --windowed --onefile ^
    --name NightSight --icon NightSight.ico ^
    --add-data "NightSight.ico;." --add-data "NightSight.png;." ^
    --add-data "NightSight.qml;." --add-data "ShapeIcon.qml;." ^
    --hidden-import PySide6.QtQuick --hidden-import PySide6.QtQuickControls2 ^
    qml_main.py
if errorlevel 1 goto fail
if not exist "dist\NightSight.exe" goto fail

echo.
echo Build complete. Open "%~dp0dist\NightSight.exe" to run NightSight.
if /i not "%~1"=="--no-pause" pause
exit /b 0

:launcher
"%NIGHTSIGHT_BUILD_PY%" -c "import PySide6" || goto fail
set "NIGHTSIGHT_CSC=%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%NIGHTSIGHT_CSC%" set "NIGHTSIGHT_CSC=%SystemRoot%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%NIGHTSIGHT_CSC%" goto fail
if not exist "dist" mkdir "dist"
set "TEMP=%~dp0dist"
set "TMP=%~dp0dist"
"%NIGHTSIGHT_CSC%" /nologo /target:winexe /reference:System.Windows.Forms.dll /win32icon:NightSight.ico "/out:dist\NightSight Launcher.exe" NightSightLauncher.cs
if errorlevel 1 goto fail
echo.
echo Built "%~dp0dist\NightSight Launcher.exe" for use with this project and its .venv.
if /i not "%~1"=="--no-pause" if /i not "%~2"=="--no-pause" pause
exit /b 0

:fail
echo.
echo Build failed. Review the errors above. Close any running NightSight.exe before rebuilding.
if /i not "%~1"=="--no-pause" pause
exit /b 1
