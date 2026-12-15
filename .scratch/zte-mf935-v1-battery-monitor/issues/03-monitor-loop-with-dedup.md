# 03: Monitor loop with dedup

**What to build:** a polling monitor loop that watches battery status and emits each v1 event exactly once until it clears, so the owner gets warned about low battery without spam.

**Blocked by:** 01: Stabilized status reader.

**Status:** resolved

- [x] Polls at the configured interval and detects low-while-not-charging, charging started/stopped, full charge, and unreachable/reachable transitions.
- [x] Low never fires while charging; each condition alerts once until its agreed clearing rule; dedup is in-memory only with restart re-alert documented.
- [x] Session expiry triggers bounded re-authentication with contention backoff; recoverable errors never stop polling and never surface as 0%.
- [x] Fake-sink tests with injected status sequences cover all events, clearing rules, suppression, recovery, and backoff without hardware or timers.

## Answer

Added `src/modem/monitor.py` with `MonitorEvent`, `Monitor.check()` (pure status-in/events-out decision with in-memory dedup and the agreed clearing rules), and `run_once()` (poll → check → sink; `ModemError` swallowed with an INFO log so the loop continues). Session recovery lives in the layer from ticket 01. Tests: `test_monitor.py` (event transitions, low suppression while charging, one-shot dedup and re-fire after clear) and `test_monitor_loop.py` (sink delivery shape, error survival without alerting). 22 tests pass total.
