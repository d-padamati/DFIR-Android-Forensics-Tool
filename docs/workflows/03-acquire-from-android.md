# Workflow 3 — Acquire from an Android device

## Goal

Collect data through an explicit, documented, examiner-authorized method and preserve a record of what the method could access.

## MVP status

Planned after import and case integrity workflows. The first implementation should use documented ADB interfaces and make device prompts and limitations visible. Do not promise a full file-system or physical extraction when the device, Android version, permissions, or method cannot provide it.

## Examiner flow

1. Select **Acquire Device** and review the authorization reminder and method description.
2. Connect an unlocked device with USB debugging enabled and approve its on-device debugging prompt.
3. Cybrot displays device identifiers and connection status for examiner review.
4. The examiner selects the supported collection profile and destination case.
5. Cybrot records commands/method version, start/end times, device details exposed by the method, warnings, and collected files.
6. Collected output is hashed and added to the case as derived evidence, linked to the acquisition record.

## Acceptance criteria

- No hidden, unattended, or bypass-based collection.
- The examiner can cancel an acquisition and see what completed.
- Errors and inaccessible data are recorded rather than hidden.
- The acquisition log distinguishes device-reported facts from examiner-entered facts.
- The workflow does not overstate completeness.
