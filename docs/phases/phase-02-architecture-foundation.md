# Phase 2 Architecture Foundation

**Status:** Approved by the user on 2026-11-05

## Objective

Agree on module ownership, service boundaries, error contracts, data ownership, versioning, migration rules, and test strategy before extracting application services.

## Deliverables

- [Architecture overview](../architecture/README.md)
- [Module boundaries](../architecture/module-boundaries.md)
- [Service contracts](../architecture/service-contracts.md)
- [Data and migration policy](../architecture/data-and-migrations.md)
- [Testing strategy](../architecture/testing-strategy.md)
- Proposed ADRs for the service boundary and analysis-run history

## Scope exclusions

- No Python source or UI changes.
- No database schema changes or migration execution.
- No new dependencies.
- No Android acquisition implementation.
- No claim that planned roadmap capabilities are implemented.

## Acceptance criteria

1. Each proposed module has a single responsibility and clear ownership.
2. UI modules depend on services rather than persistence or engine internals.
3. Service contracts have typed inputs/results and documented errors.
4. Migration policy preserves existing schema-v2 cases and prior analysis results.
5. Plugin trust and in-process execution limitations are explicit.
6. Testing rules require synthetic fixtures and source-preservation assertions.
7. Tkinter compatibility and future reuse by PySide6 are maintained.
8. The architecture and interface proposals are reviewed before Phase 3 begins.

## Review outcome

The user approved proceeding with Phase 3. The service direction and append-only analysis-run history are accepted as design directions. The analysis-run database schema still requires a specific migration proposal before implementation.

## Next phase proposal

After approval, Phase 3 should add the first in-process case and evidence services, route only existing case/evidence UI calls through them, and add service-level tests. Parser, integrity, reporting, and database schema work should remain separate slices.

