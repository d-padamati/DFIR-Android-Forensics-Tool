# Module boundaries proposal

**Status:** Accepted for Phase 3 implementation. Current service modules are listed below.

## Ownership map

| Area | Owns | Must not own |
|---|---|---|
| Presentation (`cybrot/ui`, add-on views) | Widgets, user input, display state, dialogs | Database transactions, hashing, parsing, migrations, evidence writes |
| Application services (`cybrot/application/services`) | Use-case validation, orchestration, actor/context propagation, error translation | Tkinter widgets, SQL statements, parser internals |
| Forensic engine (`cybrot/engine`) | Hashing, parsing, timeline normalization, acquisition adapters, report data | UI callbacks, case-folder selection dialogs |
| Persistence (`cybrot/persistence`) | SQLite connections, queries, transactions, migrations | UI state or feature-specific presentation |
| Evidence storage (`cybrot/evidence`) | Managed copy operations, source/managed path metadata, verification inputs | Analysis result presentation |
| Add-on registry (`cybrot/plugins`) | Manifest validation, registration, compatibility checks | Direct writes to unrelated feature tables |
| Tests (`tests`) | Synthetic fixtures, service contracts, regression and integration coverage | Real client evidence |

## Proposed service ownership

- `CaseService`: create/open cases and retrieve case metadata.
- `EvidenceService`: catalog source paths, create managed copies when requested, list evidence, and preserve source metadata.
- `IntegrityService`: calculate and compare hashes and report explicit outcomes.
- `AnalysisService`: create analysis runs and coordinate parser selection and result persistence.
- `ParserService`: list supported parsers and invoke a parser through a documented contract.
- `TimelineService`: return normalized, source-linked event records.
- `SearchService`: query indexed artifacts with stable filters and limits.
- `ReportService`: prepare reproducible report data and export through selected formats.
- `PluginService`: validate manifests and register extensions against the approved API.

These services are logical responsibilities. They need not each become a separate file until implementation requires it.

## Implemented service modules

- `case_service.py`: case create/open.
- `evidence_service.py`: evidence listing, file import, and extracted-directory enumeration.
- `analysis_service.py`: supported parser invocation and artifact retrieval.
- `ParserService` in `analysis_service.py`: supported parser listing and version-aware parser invocation.
- `integrity_service.py`: evidence hash verification.
- `audit_service.py`: audit-event listing and recording.
- `timeline_service.py`: event-time filtering and chronological ordering.
- `sqlite_view_service.py`: read-only table listing and previews.
- `report_service.py`: HTML report construction, export, hashing, and export audit event.

## Dependency rules

1. Presentation imports application-service interfaces only for case and forensic workflows.
2. Application services may depend on engine and persistence interfaces, but not on Tkinter.
3. Engine modules do not import UI, case-window state, or add-on widgets.
4. Persistence does not import feature add-ons.
5. Add-ons use documented service APIs; direct SQL and internal persistence calls are disallowed for new code.
6. Cross-feature changes use explicit service contracts and shared typed models.
7. Existing direct calls are migrated incrementally and remain covered by regression tests during transition.

## Proposed implementation order

1. Add service wrappers for existing case and evidence operations without changing behavior.
2. Route the current shell through those services.
3. Route existing add-ons through the same service objects.
4. Add service tests that compare behavior with existing workflows.
5. Move parsing and integrity workflows behind service boundaries.
6. Consider further package splits only when an implemented feature needs them.

