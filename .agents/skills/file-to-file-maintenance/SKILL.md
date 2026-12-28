---
name: file-to-file-maintenance
description: Maintain, test and package FILE-to-file; use for this repository's converters, readiness checks, installer and release changes.
---

# FILE-to-file

Read root AGENTS.md and PROJECT_PROGRESS.md first. This skill applies only to this repository.

Preserve collision-safe outputs (`_1`, `_2`) and original file integrity across all converters. Smart Auto must only offer targets backed by installed tools and compatible input streams/modes. Keep Linux Nautilus runner (`scripts/run_action.sh`) and Windows desktop entrypoint (`app.py`, `core/windows_gui.py`) working without breaking each other. Frozen Windows builds execute conversions in-process via `core.auto_convert.execute_conversion`.

Run `python -m unittest discover -s tests -v` on Linux. For installer changes, run the Windows installer workflow and inspect `scripts/verify_windows_install.py` results against the exact commit. Native setup remains per-user with Start Menu and Send To shortcuts and requires no Python on the target Windows machine.

Record changed behavior, actual exit codes and remaining limitations in PROJECT_PROGRESS.md. Do not substitute Linux/source tests for installed Windows runtime acceptance.
