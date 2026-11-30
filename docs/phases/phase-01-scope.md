# Phase 1 — Product scope and requirements

## Purpose

Define the first usable release of Cybrot Android Forensics Tool before implementation begins. Cybrot is an Android-focused forensic examination app inspired by established forensic workflows. It will use its own branding, interface, code, and documentation.

## Product assumptions

- Initial target: Windows desktop.
- Primary users: trained examiners working with devices and evidence they are authorized to examine.
- Initial release focuses on importing, preserving, examining, and reporting on Android evidence.
- Original evidence is treated as read-only. Any derived or working data is stored separately in the case folder.
- Every acquisition or import records its source, time, operator, method, and integrity hashes where applicable.

## MVP scope

1. Create and reopen an investigation case.
2. Import individual files or extracted filesystem folders by reference. Additional backup and image formats require format-specific work.
3. Record evidence metadata and calculate SHA-256 hashes.
4. Parse a small, documented set of artifacts from recognized SQLite layouts: contacts, call logs, SMS, and Chrome URL history.
5. Review parsed records while retaining references to their source files.
6. View a basic case timeline and inspect supported SQLite databases in read-only mode.
7. Export an HTML report containing case details, parsed records, provenance, audit events, and hashes.

## Out of scope for the first release

- iOS, cloud, computer, memory, vehicle, or drone forensics.
- Locked-device bypass, exploit-based access, or covert collection.
- Chip-off, JTAG, Qualcomm/MTK/Unisoc physical acquisition, or broad device-model claims.
- Automated decryption of third-party application data without a documented, authorized method.
- Multi-user case collaboration or a cloud-hosted evidence repository.

## Quality requirements

- Preserve original evidence and clearly distinguish originals from derived data.
- Keep an auditable record of case actions and processing versions.
- Make parser coverage and known limitations visible to the examiner.
- Do not silently discard malformed, unsupported, or partially parsed records; record the outcome.
- Make report contents traceable to source evidence and the case that produced them.

## Phase 1 decisions to confirm during implementation

These are working defaults until evidence or project constraints require a change:

- Desktop UI: Python Tkinter for the initial Windows desktop shell.
- Case database: SQLite, stored inside the case directory.
- Evidence hash: SHA-256, calculated at import and rechecked when requested.
- Report format: HTML first; PDF can follow after report layout is stable.
- Initial release: import-first. Android device acquisition is deferred until device and Android-version coverage can be specified and validated.

## Phase 1 completion checklist

- [x] Product purpose and MVP boundaries written down.
- [x] Examiner workflows split into separate files under `docs/workflows/`.
- [x] Select implementation stack: Python 3.10+ / Tkinter / SQLite.
- [ ] Confirm supported Android evidence inputs with representative sample files.

## Next phase

Phase 3 parser validation — compare supported parser output against controlled sample databases and document known layout coverage.
