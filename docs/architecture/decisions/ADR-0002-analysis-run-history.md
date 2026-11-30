# ADR 0002 Preserve analysis runs

**Status:** Accepted as a design direction by the user on 2026-11-05; schema change not implemented.

## Context

The current `store_analysis_results` operation deletes the existing rows for an evidence/parser pair before inserting a rerun. That prevents comparison and conflicts with the roadmap's requirement to preserve prior results.

## Decision proposal

Represent each analysis execution as a distinct run with a stable identifier, parser identity/version, tool version, start/end timestamps, status, and associated output records. A rerun appends a new run and never deletes prior results as a side effect.

## Consequences

- Case databases need a versioned migration before run IDs become required for new results.
- Existing schema-v2 artifacts need a documented legacy-run mapping.
- The UI will need a way to select or compare runs, which is separate implementation work.
- Retention and export policies must account for case database growth.

## Review gate

The user approved this data direction, but this ADR does not define the exact migration. A versioned migration design, legacy-result mapping, and tests are still required before changing the schema.

