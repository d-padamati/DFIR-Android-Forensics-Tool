# Data and migration policy proposal

**Status:** Accepted for Phase 2 review. Phase 3 adds no schema changes.

## Current storage facts

The current case database is SQLite schema version 2. It stores case metadata, evidence references, audit events, and parsed artifact rows. Source files are referenced in place. The case-creation workflow creates `evidence`, `exports`, and `logs` directories, but current imports do not create managed evidence copies.

`parsed_artifacts` currently associates records with evidence and parser versions, but not with a distinct analysis-run ID. Re-running the same parser deletes and replaces that evidence/parser's rows. This conflicts with the roadmap's requirement to retain prior runs.

## Ownership rules

- `CaseRepository` owns case metadata reads/writes and case schema migrations.
- `EvidenceRepository` owns evidence inventory and provenance metadata.
- `AnalysisRepository` owns analysis-run status and run-linked artifacts.
- `AuditRepository` owns audit event append and verification operations.
- UI modules and add-ons do not issue SQL or mutate tables directly.
- Parsers return structured findings; they do not open or modify the case database.

Repository names are proposed abstractions, not current files.

## Migration rules

1. Increment `SCHEMA_VERSION` for every persisted-format change.
2. Implement each migration as an ordered, transactional, idempotent step where SQLite permits.
3. Keep a backup/recovery plan for migration failures before changing existing user cases.
4. Test migrations from every supported prior version using synthetic case databases.
5. Validate foreign keys and record counts before committing a migration.
6. Never recreate a case database silently or delete prior analysis results during migration.
7. Document restore instructions and retain the pre-migration database if rollback is needed.

## Analysis-run data proposal

Before implementing append-only analysis history, design a migration that adds a stable run identifier and status/timestamps, then associates each parsed artifact row with that run. Existing schema-v2 artifacts should be preserved as a clearly identified legacy run or retained with a documented compatibility rule. The exact migration and UI comparison workflow require review before code changes.

## Evidence storage proposal

Keep `source_path` distinct from an optional `managed_path`. A managed copy must be created as a new file, hashed, recorded with its acquisition/copy method, and verified against the source where the method promises byte-for-byte copying. Never imply immutable storage unless filesystem permissions or an external storage system enforce it.

## Audit limitation

The current SQLite audit table is editable by anyone with write access to the case database. A local hash chain can detect some changes but is not a signed external anchor. Any stronger audit design must document key management, checkpoint export, verification, and failure behavior before it is described as tamper-proof.

