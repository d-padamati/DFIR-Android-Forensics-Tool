# Workflow 5 — Timeline and raw-data review

## Goal

Compare time-based events and inspect supported source data at a lower level.

## Examiner flow

1. Open the case timeline and select event types, evidence sources, and time range.
2. Review events with original timestamp, normalized display time, and source reference.
3. Open the linked source file or supported SQLite database viewer.
4. Record relevant observations in case notes without changing the source.

## Acceptance criteria

- Original timestamps remain available alongside normalized display values.
- Timezone assumptions are shown and can be changed for display without rewriting source values.
- The raw viewer opens evidence read-only.
- Any database query support is read-only and has clear limits.
