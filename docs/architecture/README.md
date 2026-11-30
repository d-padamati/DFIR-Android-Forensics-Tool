# Cybrot service architecture proposal

**Status:** Phase 2 architecture approved by the user on 2026-11-05. Phase 3 service extraction is implemented in the current development branch.

This proposal describes how Cybrot can add investigation features while keeping the existing Tkinter application usable. The current case store and parser already contain reusable Python processing logic. The next step is to put a documented application-service boundary around those operations, then move UI callers across that boundary incrementally.

## Current structure

```text
Tkinter shell ──> case_store
      │          android_parser
      │          plugin_loader
      └──> add-on pages ──> case_store / android_parser / raw_sqlite
```

`case_store` currently owns SQLite persistence and evidence operations. `android_parser` performs supported SQLite parsing. The shell and add-ons call these modules directly. Add-ons are loaded as Python code in the application process.

## Proposed dependency direction

```text
Tkinter presentation ──┐
Future presentation ────┼──> application services ──> forensic engine ──> persistence / evidence
CLI or batch client ────┘
```

Presentation modules may collect input and render service results. They must not own parsing, hashing, migration, or case-database logic. Application services coordinate use cases. Engine modules own reusable processing. Persistence owns database and managed-evidence operations. A future PySide6 client must call the same services as Tkinter.

## Proposed package boundaries

- `cybrot/application/models/`: typed request, result, and shared value objects.
- `cybrot/application/services/`: case, evidence, analysis, integrity, timeline, search, reporting, and plugin use cases.
- `cybrot/engine/`: parsers, acquisition adapters, timeline normalization, hashing, and report-data generation.
- `cybrot/persistence/`: case database access and versioned migrations.
- `cybrot/presentation/themes/`: centralized UI tokens and theme selection when theme work begins.
- `cybrot/ui/`: existing Tkinter presentation, migrated incrementally.
- `addons/<id>/`: optional presentation and feature registration; calls approved services instead of reaching into persistence internals.

This is a target layout, not a request to create empty packages. A package should be introduced when its first tested implementation is ready.

## Boundaries that remain explicit

- Initial service calls are in-process Python calls. Local IPC is deferred unless isolation needs justify it.
- Existing case databases remain readable. Any future schema change requires a versioned, tested migration.
- Original evidence remains separate from managed working copies and derived outputs.
- Plugins are not sandboxed by the current design. A manifest does not make in-process code safe.
- Analysis results should be associated with a run so reruns do not remove prior results. The schema change needed for that is not part of this proposal's implementation.

## Phase 2 review deliverables

- [Module boundaries](module-boundaries.md)
- [Service contracts](service-contracts.md)
- [Data and migration policy](data-and-migrations.md)
- [Testing strategy](testing-strategy.md)
- [ADR-0001: in-process service boundary](decisions/ADR-0001-in-process-service-boundary.md)
- [ADR-0002: analysis-run history](decisions/ADR-0002-analysis-run-history.md)

The first Phase 3 slice is now implemented: case, evidence, analysis, integrity, audit, timeline, SQLite-view, and report operations are exposed through application services. The database schema is unchanged. See [Phase 3 case and evidence service report](phase-3-service-boundary.md).

