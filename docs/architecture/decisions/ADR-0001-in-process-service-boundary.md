# ADR 0001 In-process service boundary

**Status:** Accepted by the user on 2026-11-05; initial service layer implemented.

## Context

The Tkinter window and add-ons call case storage and parser modules directly. The code already runs in one Python process, and no current requirement demonstrates a need for IPC or a separate service process.

## Decision proposal

Introduce an in-process application-service layer. Keep forensic processing in reusable Python modules. Migrate the Tkinter shell and add-ons to service calls incrementally, while preserving current workflows.

## Consequences

- Tkinter and a future PySide6 client can share the same service objects.
- Existing direct calls can be migrated in small steps behind regression tests.
- In-process plugins still execute with the application's permissions; this decision does not sandbox plugins.
- IPC or process isolation can be revisited if concrete reliability or security requirements justify it.

## Review gate

The initial implementation routes current workflows through in-process service classes. Further extraction remains incremental and must preserve Tkinter behavior.

