@echo off
cd /d "%~dp0"
echo CloudGuard demo - starting. Press Enter after each section to continue.
echo.

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY (
    where py >nul 2>nul && set "PY=py"
)
if not defined PY (
    echo Python was not found on this computer.
    echo Install it from https://www.python.org/downloads/
    echo and tick "Add Python to PATH" during setup, then double-click this file again.
    echo.
    echo If you only need to READ the demo, open docs\generated\DEMO-TRANSCRIPT.txt
    echo.
    pause
    exit /b 1
)

%PY% -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo.
    echo Could not install PyYAML automatically. That is harmless if it is already installed;
    echo if the demo fails to start, run: %PY% -m pip install PyYAML
    echo.
)

%PY% demo\demo.py --pause
echo.
pause
