# Phase 3 service-boundary implementation

**Status:** Initial service boundary implemented; Tkinter workflow regression review remains in progress.

## Scope completed

The existing case and evidence operations now have in-process application services. The Tkinter shell delegates case creation/opening and evidence import/listing to those services. Extracted-folder traversal, including exclusion of files already inside the case directory, runs in the evidence service rather than a UI callback.

Existing add-ons now call application services for supported analysis, integrity checks, audit history, evidence inventory, timeline queries, read-only SQLite viewing, and HTML report export. The report service owns HTML escaping, output writing, hashing, and report-export audit recording.

## Service modules

| Module | Responsibility |
|---|---|
| `case_service.py` | Create and open a case using the existing case-store adapter. |
| `evidence_service.py` | Import files or extracted folders by reference and list evidence. |
| `analysis_service.py` | Invoke the existing read-only parser and list parsed records. |
| `ParserService` (`analysis_service.py`) | List supported parser IDs/versions and reject unsupported parser selections. |
| `integrity_service.py` | Rehash and compare a referenced evidence item. |
| `audit_service.py` | List and append case audit events. |
| `timeline_service.py` | Return timestamped artifacts in chronological order with optional type filtering. |
| `sqlite_view_service.py` | List tables and preview rows through read-only SQLite helpers. |
| `report_service.py` | Export escaped HTML reports and record the output hash. |

## Compatibility and data impact

- The Tkinter interface remains the only UI and has no planned visual redesign in this phase.
- The plugin API version and existing add-on manifests are unchanged.
- Existing case-store and parser functions remain the service adapters; their behavior is not duplicated.
- SQLite schema version 2 is unchanged. No migration runs and no user case database is modified by this service extraction.
- Evidence remains referenced in place. Import and analysis continue to avoid writing to source evidence.

## Files changed

- Added `cybrot/application/` service modules.
- Updated `cybrot/ui/main_window.py` to call `CaseService` and `EvidenceService`.
- Updated existing add-on pages to use the service layer instead of importing persistence/parser/viewer functions directly.
- Added service tests for case/evidence, analysis, integrity, audit, timeline, SQLite viewing, and report export.

## Validation

- 22 standard-library `unittest` cases pass with synthetic fixtures.
- The Tkinter main-window module imports successfully in the local Python environment.
- The suite checks source-byte preservation, parser provenance, read-only viewing, HTML escaping, and report-hash auditing.
- Interactive Tkinter workflows were not exercised in this environment; Windows CI build validation is pending for this Phase 3 branch.

## Remaining work

- Run the branch's Windows regression/build workflow and resolve any failures.
- Verify the case create/open and add-file/add-folder workflows in the Tkinter UI on Windows.
- Keep the database migration for append-only analysis runs in the separate evidence-integrity phase after its migration design and acceptance tests are reviewed.
- Do not mark the broader 24-week product roadmap complete from this service-boundary slice.

