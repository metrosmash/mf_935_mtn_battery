# 04: CLI plus console alert

**What to build:** a one-shot status command and a loop monitor command sharing the same layer and monitor code, so scripts and the owner get safe battery status with no ZTE knowledge.

**Blocked by:** 02: Hash provisioning helper, 03: Monitor loop with dedup.

**Status:** resolved

- [x] One-shot status prints safe JSON with only percent, charging, reachability, session availability, and timestamp.
- [x] Monitor command runs the loop with optional dry-run that evaluates and logs without delivering.
- [x] Console/desktop alert sits behind the small send interface and is replaceable without touching monitor logic.
- [x] Single-poller-only operation is documented; tests assert safe output fields and dry-run no-delivery.

## Answer

Added `src/modem/alerts.py` (`AlertSink` interface, `ConsoleAlert` printing `EVENT: percent= charging=`, `DryRunAlert` logging only) and `src/modem/cli.py` (`status` printing safe JSON, `monitor [--dry-run]` running `run_loop` with the matching sink, both sharing `load_status` + `Monitor` + `run_once`). Tests: `test_alerts.py` (delivery content, secret absence, dry-run silence) and `test_cli.py` (exact safe JSON shape, dry-run sink wiring). 26 tests pass total. Run via `python -m modem.cli status` / `python -m modem.cli monitor [--dry-run]` with `src/` on the path.
