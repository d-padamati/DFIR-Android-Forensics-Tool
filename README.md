# Cybrot Android Forensics Tool

**Version: 0.3.0 | Development snapshot for team review**  
Desktop case and Android artifact review tool with a modular core and optional add-ons.

Cybrot is a modular desktop application for organizing Android investigation cases. The core handles case creation, local SQLite metadata, evidence references, hashing, and shared APIs. Optional features load from separate add-on folders.

## Install from source

Requirements: Windows 10 or later, or macOS 12 or later, and Python 3.10+ with Tkinter. Install the dependencies listed in `requirements.txt`, including Pillow. Python 3.12 is recommended for regression testing. Disk Forensics also requires The Sleuth Kit command-line tools (`fsstat`, `fls`, `tsk_recover`) for filesystem examination and recovery.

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

Use Python 3.10 or newer with Tkinter. The Python.org installers are recommended; some macOS Python installations may need separate Tcl/Tk support. The installer creates a project-local `.venv` and installs `requirements.txt` into it. Check the current requirements file for runtime dependencies.

After installing runtime dependencies into your selected interpreter, you may run without a virtual environment using `python app.py` (Windows) or `python3 app.py` (macOS).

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

## Development updates for review

| Module | Current development scope |
| --- | --- |
| Disk Forensics | RAW image analysis, partition and filesystem identification, deleted-file listing and recovery through Sleuth Kit, SHA-256 checks and recovery manifests. |
| File carving | Bounded synthetic sample carving, offsets and hashes; separate preliminary PNG, JPEG, PDF and ZIP validation. |
| SQLite Viewer | Read-only table previews, schema, statistics and structural integrity checks; header and sidecar inspection updates supplied. |
| Timeline | UTC normalization, chronological sorting, category and time-based analytics, charts and CSV export; date-range backend. |
| File Inspector | Metadata, signature identification, bounded hex previews and SHA-256 comparison. |
| GUI | Add-on controls and background processing improvements while retaining the main shell. |

These are development changes supplied for integration; their presence and behavior in the final checkout must be confirmed by reviewers.

## Testing and review

From the project root, using the project Python environment:

```sh
python -m pip install pytest
python -m compileall cybrot addons
python -m pytest tests/ -v
```

Last reported baseline: **77 passed, 1 skipped**. Later changes have not been independently regression-tested.

Use synthetic or authorized test evidence only. Reviewers should check image analysis, deleted-file listing and recovery, manifest hashes, sample carving, SQLite inspection, timeline analytics and File Inspector. Confirm that source contents remain unchanged and that the GUI remains responsive.

### Remaining work

- Complete Disk Forensics GUI testing and recovery accuracy validation.
- Implement and validate real-format carving; current carving is synthetic-only.
- Develop controlled SQLite deleted-record recovery experiments and GUI integration.
- Complete timeline date-range GUI controls and integration tests.
- Verify Belkasoft X and Autopsy research and practical feature comparison.
- Run the full regression suite and record reviewer feedback.

## Repository hygiene

Do not commit private evidence, case records, recovered files, credentials, local environments or generated binaries. Review staged files before pushing. Ignore rules do not remove already tracked files. Keep approved synthetic fixtures under version control only after reviewing their contents.

## Modular design

- `cybrot/` contains shared case services and the plug-in API.
- `cybrot/ui/` contains the desktop shell.
- `addons/<id>/` contains independently loadable feature modules and their manifest.
- `docs/addon-development.md` explains how to add an optional feature or change core services.

## Versioning

The current development version is `0.3.0`; this snapshot is not a validated new release. See [CHANGELOG.md](CHANGELOG.md) for changes and [VERSION](VERSION) for the release version. The repository excludes generated build folders and release binaries; use the Windows build script to recreate them.

Close Cybrot before copying or replacing an add-on. Only install add-on code from sources you trust; it runs with your account permissions.

## Current product boundary

This release does not acquire devices, bypass locks, decrypt protected databases, or claim complete extraction. The supported database schemas need validation against controlled sample evidence before operational use.

## License

This private project is **All Rights Reserved**. See [LICENSE](LICENSE) for the terms.
