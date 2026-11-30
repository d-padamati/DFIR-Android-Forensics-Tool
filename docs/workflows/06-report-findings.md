# Workflow 6 — Report findings

## Goal

Produce a reproducible report that identifies the case, selected findings, and their evidence sources.

## Examiner flow

1. Select findings and optional case notes for inclusion.
2. Preview report sections and verify case/examiner details.
3. Export an HTML report to a chosen destination.
4. Cybrot records report time, application version, selected records, and output hash in the case audit log.

## Initial report contents

- Case and examiner details.
- Evidence inventory and hash status.
- Selected findings with source references and timestamps.
- Processing methods, parser versions, and relevant warnings.
- Report generation metadata.

## Acceptance criteria

- Every included finding can be traced to a case evidence source.
- The report distinguishes examiner notes from parsed data.
- The report states when a parser or source was incomplete or unsupported.
- Export does not modify evidence or prior reports.
