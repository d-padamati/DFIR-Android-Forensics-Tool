# Phase 3 — Android artifact review

## Implemented in this build

- Recursive cataloging of a selected extracted filesystem directory.
- Read-only SQLite inspection with a 200-row table preview.
- Recognized schema parsing for SMS, call logs, Contacts provider records, and Chrome URL history.
- SHA-256 comparison before and after parser execution; analysis is blocked if the source differs from its import baseline.
- Normalized records retain evidence ID, source file, source row locator, parser ID/version, parse time, and original fields.
- Chronological event timeline and HTML report export.

## Supported parser shape

The parser recognizes common SQLite table and column layouts by schema. Android/OEM/app versions may use different layouts; unsupported databases are left unchanged and reported to the examiner. This implementation does not decrypt application databases or recover deleted records.

## Validation required

Before operational use, compare results against controlled sample databases representing each supported schema. Record app/Android version, expected record counts and values, observed output, hash results, parser version, reviewer, and known gaps in a validation record. No sample evidence was available in this workspace, so parser accuracy has not yet been independently established.

## Future phase

Device acquisition, additional artifact formats, media review, and parser coverage should be added as separate modules after requirements and device/version test material are available.
