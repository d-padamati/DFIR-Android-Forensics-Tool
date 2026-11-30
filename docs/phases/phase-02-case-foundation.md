# Phase 2 — Case foundation

## Implemented

- Modular Tkinter desktop shell for Windows with a versioned add-on API.
- Create and reopen a case directory with `evidence/`, `exports/`, and `logs/` subdirectories.
- SQLite case database (`cybrot_case.sqlite3`) with metadata, evidence inventory, and audit events.
- Explicit database schema versioning and migration from the original version-1 prototype cases.
- Individual-file evidence cataloging by reference, without copying or modifying the source.
- Streaming SHA-256 hash calculation, hash status, file size, source path, import time, examiner, and duplicate-hash linkage.
- Case overview and evidence inventory UI.
- Add-on manager with enable/disable settings and separate folders for evidence catalog, audit log, integrity check, and HTML case report.
- Read-only SQLite parser and viewer add-ons, folder import, normalized records, and chronological timeline.
- Windows onedir packaging specification and PowerShell build script.

## Current boundaries

- Evidence import can catalog individual files or a selected directory tree by reference; it does not perform device acquisition.
- The database records audit events, but the SQLite database itself is not tamper-proof or digitally signed.
- Evidence paths are references to their original locations. Moving or deleting a source file can break that reference.
- The HTML report covers inventory, supported parsed records, and audit events. No device acquisition, protected database decryption, or broad app parsing is implemented.

## Next work

Validate the supported database parsers against controlled Android sample files and document the results. Device acquisition remains a separate later phase requiring explicit hardware/version coverage.
