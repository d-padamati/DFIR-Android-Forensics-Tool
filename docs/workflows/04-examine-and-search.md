# Workflow 4 — Examine and search evidence

## Goal

Review parsed Android artifacts and trace each result back to its source.

## Initial artifact groups

- Contacts.
- Call logs.
- SMS/MMS where supported by the input.
- Images, videos, and other media files.
- Browser history and downloads where supported.
- Selected application records, added only with documented parser coverage.

## Examiner flow

1. Select an evidence source and start analysis with a visible parser profile.
2. Review processing status, warnings, and parser coverage.
3. Browse artifact groups, search text, and filter by time or source.
4. Open a result to inspect normalized fields and its source-file/database reference.
5. Add relevant records to a report selection or examiner notes.

## Acceptance criteria

- Each result retains its evidence ID, source path, parser name/version, and available record locator.
- Timestamps preserve the original value and indicate timezone handling or uncertainty.
- Search and filters do not change the underlying evidence or parsed records.
- Partial parsing and unsupported data are visible in the analysis summary.
