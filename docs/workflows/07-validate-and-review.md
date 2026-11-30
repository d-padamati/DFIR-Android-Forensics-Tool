# Workflow 7 — Validate processing results

## Goal

Check that supported inputs produce repeatable, traceable results and document limitations.

## Validation flow

1. Run the documented workflow against controlled sample evidence.
2. Compare expected and actual artifact counts and selected field values.
3. Recalculate hashes to confirm source integrity.
4. Record tool version, sample provenance, results, known gaps, and reviewer.
5. Repeat after parser or acquisition changes and compare outputs.

## Acceptance criteria

- Each supported format and parser has a defined sample-based validation record.
- Known limitations are documented with the relevant parser or input format.
- A processing change does not silently overwrite prior case results.
- Validation materials are authorized for testing and contain no unapproved personal data.
