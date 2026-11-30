# Service contracts proposal

**Status:** Accepted for Phase 3. Case, evidence, analysis, integrity, audit, timeline, SQLite-view, and report service entry points are implemented in `cybrot/application/services/`.

## Contract conventions

- Use Python type hints and immutable request/result models where practical.
- Inject persistence and engine collaborators through constructors.
- Pass the examiner/actor explicitly for audit attribution; never infer it from a widget.
- Use `Path` for local paths and UTC-aware timestamps for event times.
- Return typed results for expected outcomes. Raise documented exceptions for invalid requests or unavailable resources.
- Keep service methods independent of Tkinter and other presentation frameworks.

## Proposed models

```python
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

@dataclass(frozen=True)
class EvidenceRef:
    evidence_id: str
    source_path: Path
    managed_path: Path | None
    sha256: str | None

@dataclass(frozen=True)
class AnalysisRun:
    run_id: str
    evidence_id: str
    parser_id: str
    parser_version: str
    started_at: datetime
    completed_at: datetime | None
    status: str
```

These models describe the intended boundary; the current schema does not yet persist `managed_path` or an analysis-run record.

## Proposed service surfaces

```python
class CaseService(Protocol):
    def create_case(self, request: CreateCaseRequest) -> CaseSummary: ...
    def open_case(self, case_directory: Path) -> CaseSummary: ...

class EvidenceService(Protocol):
    def import_paths(self, case_id: str, paths: Sequence[Path], actor: str) -> Sequence[EvidenceRef]: ...
    def list_evidence(self, case_id: str) -> Sequence[EvidenceRef]: ...

class IntegrityService(Protocol):
    def verify(self, case_id: str, evidence_id: str, actor: str) -> IntegrityResult: ...

class AnalysisService(Protocol):
    def analyze(self, case_id: str, evidence_id: str, parser_id: str, actor: str) -> AnalysisRun: ...
    def list_runs(self, case_id: str, evidence_id: str) -> Sequence[AnalysisRun]: ...

class TimelineService(Protocol):
    def query(self, request: TimelineQuery) -> Sequence[TimelineEvent]: ...

class ReportService(Protocol):
    def export(self, request: ReportRequest) -> ReportResult: ...
```

The contracts deliberately omit GUI choices such as file dialogs and message boxes. The presentation layer gathers those values and passes them to a service. The current add-ons call the implemented services directly; legacy case-store and parser functions remain the underlying adapters during this incremental migration.

## Error contract

- `ValidationError`: malformed or incomplete request.
- `CaseNotFoundError`: case database is absent or unsupported.
- `EvidenceNotFoundError`: evidence identifier is not part of the case.
- `EvidenceUnavailableError`: the referenced source cannot be read.
- `IntegrityMismatchError`: source bytes do not match the recorded baseline.
- `UnsupportedFormatError`: no registered parser supports the input.
- `ParserExecutionError`: a parser failed; include parser identity and a safe diagnostic, not evidence contents.
- `PersistenceError`: database operation failed; preserve the original exception for internal diagnostics without logging sensitive values.

UI adapters may display safe messages. Services must preserve enough structured context for tests and audit records without leaking evidence content or credentials.

## Compatibility and versioning

Treat the first implemented contracts as service API version 1. Add optional fields compatibly; breaking method or model changes require a new interface version and a migration plan for callers. The current add-on API version 1 remains unchanged until a concrete compatible adapter and tests exist.

