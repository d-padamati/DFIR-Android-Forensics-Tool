# Cybrot Android Forensics Tool

**Current version: 0.2.0**  
Desktop case and Android artifact review tool with a modular core and optional add-ons.

Cybrot is a modular desktop application for organizing Android investigation cases. The core handles case creation, local SQLite metadata, evidence references, hashing, and shared APIs. Optional features load from separate add-on folders.

## Install from source

Requirements: Windows 10 or later, or macOS 12 or later, and Python 3.10+ with Tkinter. The application uses only the Python standard library; `requirements.txt` documents runtime packages (currently none).

See [INSTALLATION.md](INSTALLATION.md) for the full requirements installation command, platform prerequisites, and launch instructions.

On Windows, double-click `install_windows.cmd`, then double-click `run_cybrot.cmd`. These Command Prompt launchers work when PowerShell script execution is disabled. You can also run them from Command Prompt in the project directory:

```bat
install_windows.cmd
run_cybrot.cmd
```

On macOS, run in Terminal from the project directory:

```sh
chmod +x install_macos.sh run_cybrot.sh
./install_macos.sh
./run_cybrot.sh
```

Use Python 3.10 or newer with Tkinter. The Python.org installers are recommended; some macOS Python installations may need separate Tcl/Tk support. The installer creates a project-local `.venv` and installs `requirements.txt` into it. Runtime packages are currently all in the Python standard library.

Alternatively, run without a virtual environment using `python app.py` (Windows) or `python3 app.py` (macOS).

## Build a standalone Windows folder

With Python and internet access available, run:

```powershell
.\build_windows.ps1
```

The script creates an isolated build environment, installs PyInstaller, and produces `dist\Cybrot\Cybrot.exe` plus its runtime files and add-ons. Copy the entire `Cybrot` folder to another Windows computer; do not copy just the executable. No Python installation is needed on that target computer. Build requirements are in `requirements-build.txt`.

The build folder includes `README.txt`. To make a portable archive after building, compress the complete `dist\Cybrot` folder; keep the add-ons folder beside `Cybrot.exe` when extracting it.

## Use the app

1. Select **New case**, enter case metadata, and choose a case folder.
2. Select **Add evidence files** or **Add evidence folder** to catalog source files and calculate streaming SHA-256 hashes.
3. Use **Android Analysis** to parse recognized SMS, call log, contacts, and Chrome History SQLite databases in read-only mode.
4. Use **SQLite Viewer** to inspect tables from imported database files; the viewer opens them read-only.
5. Review parsed events in **Timeline** and rehash sources with **Integrity Check**.
6. Use **Evidence Catalog**, **Audit Log**, and **Case Report** to review or export case records.

Cybrot currently references source evidence in place; it does not copy source files. Keep those files at their recorded paths. The parser supports recognized Android SMS, call log, contacts, and Chrome History SQLite layouts. Integrity checks and reports do not replace a validated forensic acquisition process. The report includes inventory and parsed records only from supported databases.

## Modular design

- `cybrot/` contains shared case services and the plug-in API.
- `cybrot/ui/` contains the desktop shell.
- `addons/<id>/` contains independently loadable feature modules and their manifest.
- `docs/addon-development.md` explains how to add an optional feature or change core services.

## Versioning

The current release is `0.2.0`. See [CHANGELOG.md](CHANGELOG.md) for changes and [VERSION](VERSION) for the release version. The repository excludes generated build folders and release binaries; use the Windows build script to recreate them.

Close Cybrot before copying or replacing an add-on. Only install add-on code from sources you trust; it runs with your account permissions.

## Current product boundary

This release does not acquire devices, bypass locks, decrypt protected databases, or claim complete extraction. The supported database schemas need validation against controlled sample evidence before operational use.

## License

This private project is **All Rights Reserved**. See [LICENSE](LICENSE) for the terms.
