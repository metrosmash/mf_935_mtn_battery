# 02: Tray app loop and alerts

**What to build:** `src/tray/app.py` owning the single poller with pystray icon,
menu, background poll thread, and balloon toasts for the v1 alert subset.

**Blocked by:** 01 (needs the icon/tooltip mapping).

**Status:** resolved

## Answer

Added `src/tray/app.py` with `TrayAlert` filtering to low/full/unreachable/
reachable, `TrayApp` daemon poll thread reusing `load_status` + `Monitor`, and
pystray menu (Refresh now, Pause 30 min, Quit). Sink-filter and persistent-low
tests pass.

- [ ] Reuse `cli.load_status`, `Monitor`, `ModemConfig`, `EnvSecretProvider`
  without modifying modem logic.
- [ ] Daemon poll thread every `POLL_INTERVAL_SECONDS`; UI thread swaps icon /
  tooltip and calls `Icon.notify()` only for `LOW_BATTERY`, `FULL_CHARGE`,
  `UNREACHABLE`, `REACHABLE`.
- [ ] Menu: status line (disabled), `Refresh now`, `Pause 30 min`, `Quit`.
- [ ] Safe logging: percent, charging, reachability, event names only.
- [ ] Document mutual exclusion with `python -m modem.cli monitor`.
- [ ] Tests: sink-filter drops charge start/stop; persistent low notifies once.
