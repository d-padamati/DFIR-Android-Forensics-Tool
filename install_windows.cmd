@echo off
setlocal
cd /d "%~dp0"

set "PYTHON="
where py >nul 2>nul && set "PYTHON=py -3"
if defined PYTHON (
    %PYTHON% -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if errorlevel 1 set "PYTHON="
)
if not defined PYTHON where python >nul 2>nul && set "PYTHON=python"
if not defined PYTHON (
    echo Python 3.10 or newer is required. Install Python from python.org with Tcl/Tk support, then run this installer again.
    pause
    exit /b 1
)

%PYTHON% -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
    echo Cybrot requires Python 3.10 or newer with Tkinter enabled. Rerun the Python installer and include Tcl/Tk.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    %PYTHON% -m venv .venv
    if errorlevel 1 (
        echo Could not create the Cybrot virtual environment.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -m pip --version >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m ensurepip --upgrade
    if errorlevel 1 (
        echo Could not initialize pip in the Cybrot virtual environment.
        pause
        exit /b 1
    )
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Could not install the Cybrot requirements.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -c "import tkinter; from PIL import Image, ImageTk"
if errorlevel 1 (
    echo Runtime dependency check failed.
    pause
    exit /b 1
)

echo Cybrot is installed. Start it with run_cybrot.cmd.
pause
