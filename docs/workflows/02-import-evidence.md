# Workflow 2 — Import evidence

## Goal

Add existing Android evidence to a case while preserving the source and documenting its integrity.

## Initial supported input categories

- Android backup files (formats to be finalized against sample evidence).
- Forensic image files (formats to be finalized against sample evidence).
- Extracted filesystem directories.
- Individual files for targeted examination.

## Examiner flow

1. Choose **Add Evidence** and select files or a directory.
2. Enter source/device details and an evidence description when known.
3. Cybrot records file names, sizes, timestamps, and source paths, then calculates SHA-256 hashes.
4. The examiner reviews the import manifest and confirms adding the evidence to the case.
5. Cybrot references or copies the source according to an explicit case setting and records that choice.

## Acceptance criteria

- The app never modifies an imported source file.
- Hashing progress and errors are visible; failed hashes are not represented as verified.
- Duplicate files are identified by hash without silently removing provenance entries.
- The case records source path, import time, examiner, size, hash, and copy/reference mode.
- Unsupported formats can still be cataloged, with parsing status marked unsupported.
