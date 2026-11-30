# Workflow 1 — Create and manage a case

## Goal

Create a case workspace that keeps examiner notes, evidence references, processing results, and reports organized.

## Examiner flow

1. Choose **New Case**.
2. Enter a case ID, case name, examiner, organization (optional), creation date, and notes.
3. Choose a case directory and review the proposed folder layout.
4. Create the case and open its overview page.
5. Reopen an existing case by selecting its case file or directory.

## Data to record

- Stable case UUID and user-supplied case ID.
- Case name, examiner, organization, notes, and creation timestamp.
- Application version and case schema version.
- Audit events for case creation, edits, evidence imports, processing, and report exports.

## Acceptance criteria

- Required fields are validated before creating a case.
- Case IDs need not be globally unique; the internal UUID is unique.
- Reopening a case preserves its metadata and evidence references.
- The case overview clearly shows the case directory and current evidence count.
