# Contributing to Cybrot

This repository is private and uses an All Rights Reserved license. Access to the repository does not grant permission to redistribute or publish the code.

## Development setup

- Windows 10 or later.
- Python 3.10+ with Tkinter.
- Runtime application code uses only Python standard-library modules.
- Run the application with `.\run_cybrot.ps1` and build the standalone folder with `.\build_windows.ps1`.

## Code organization

- `cybrot/` holds shared services, persistence, and the add-on API.
- `cybrot/ui/` holds the desktop application shell.
- `addons/<id>/` holds optional feature modules with `plugin.json` and `plugin.py`.
- `docs/` contains product workflows, phase notes, and extension documentation.

Keep optional user-facing features in add-ons. Put shared schemas, migration logic, and stable services in the core. Add explicit migrations when changing case database formats. Do not claim a parser supports a format until its output has been checked against controlled sample evidence.

## Change process

1. Describe the issue or feature and its scope.
2. Keep changes focused and update the relevant workflow, README, and changelog.
3. Run the Windows build and available validation checks.
4. Submit the change for review before merging it into the main branch.

Do not include real case data, device identifiers, personal data, credentials, or acquired evidence in commits or issues.
