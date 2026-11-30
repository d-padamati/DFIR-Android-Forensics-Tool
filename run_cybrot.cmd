@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Cybrot is not installed yet. Run install_windows.cmd first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" app.py
if errorlevel 1 (
    echo Cybrot exited with an error.
    pause
    exit /b 1
)
