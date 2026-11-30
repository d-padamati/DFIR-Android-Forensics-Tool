# Cybrot installation and launch guide

This guide explains what to install, how to install the Python requirements, and how to start Cybrot.

## What you need

- Windows 10 or later, or macOS 12 or later.
- Python 3.10 or newer.
- Tkinter, included with the recommended Python.org installers. Tkinter provides the desktop interface and must be present in the Python installation; `pip` cannot install it from `requirements.txt`.

The standard library already provides SQLite support (`sqlite3`), file hashing, and the other runtime modules. The root `requirements.txt` is the runtime dependency list. It is intentionally empty of package entries today, and the install command still works.

## Windows

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/windows/). In the installer, enable **Add Python to PATH** and keep the Tcl/Tk feature selected.
2. Open the folder containing Cybrot in File Explorer.
3. Create a virtual environment and install the requirements:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. Start Cybrot:

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

   Alternatively, double-click `install_windows.cmd`, then `run_cybrot.cmd`. The `.cmd` scripts work even when Windows PowerShell script execution is disabled. The PowerShell versions are also available if your execution policy permits them.

If `python` is not recognized, reopen PowerShell after installing Python or use the Python Launcher (`py -3`). If Cybrot reports that Tkinter is missing, rerun the Python installer and add Tcl/Tk support.

## macOS

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/macos/). That distribution includes Tkinter. Some other Python distributions may need a separate Tcl/Tk setup.
2. Open Terminal and change directory to the Cybrot project folder.
3. Create a virtual environment and install the requirements:

   ```sh
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```

4. Start Cybrot:

   ```sh
   .venv/bin/python app.py
   ```

   Or make the included scripts executable once with `chmod +x install_macos.sh run_cybrot.sh`, run `./install_macos.sh`, then launch with `./run_cybrot.sh`.

If Cybrot reports that Tkinter is missing, install a Python distribution that includes Tcl/Tk, then recreate `.venv` with that Python interpreter.

## What the install command does

`python -m pip install -r requirements.txt` asks pip to install every third-party runtime package listed in the file into the currently selected Python environment. Cybrot presently has no such packages, so pip has nothing extra to download. The operating system's Python installer provides Python and Tkinter; the requirements file cannot install either one.

`requirements-build.txt` is separate and is only for creating the standalone Windows bundle with PyInstaller. It is not needed to run Cybrot from source.
