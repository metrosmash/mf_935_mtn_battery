## Problem Statement

The v1 backend exposes battery status only through `ZteMf935.get_battery_status()`
plus the `status` / `monitor` CLI commands. The owner watches the MiFi from a
Windows desktop and wants the two essentials always visible without opening a
terminal or the web panel: current battery percentage, and a toast when the
battery needs attention. The device holds one global authenticated session, so
the tray app must become the single polling owner whenever it runs.

## Solution

Ship a Windows tray/taskbar app under `src/tray/` that owns the single poller.
Each `POLL_INTERVAL_SECONDS` it builds one normalized `BatteryStatus` via the
existing modem layer, feeds it to the existing `Monitor` for dedup, renders the
percent into the tray icon plus tooltip, and raises a balloon toast only for the
alert subset. No web UI, no threshold editor, no new transports in v1 of this
frontend.

## User Stories

1. As a desktop owner, I want the tray icon to show the current battery percent,
   so that I see charge at a glance.
2. As a desktop owner, I want the icon color to signal charging / low /
   unreachable at a glance, so that I notice state without reading text.
3. As a desktop owner, I want a balloon toast on low battery while not charging,
   so that I plug in before the MiFi dies.
4. As a desktop owner, I want a balloon toast on full charge, so that I unplug.
5. As a desktop owner, I want a balloon toast when the modem goes unreachable
   and when it recovers, so that I know polling is blind versus healthy.
6. As a desktop owner, I want hover/tooltip text with percent, charging, and
   freshness, so that stale data is obvious.
7. As a desktop owner, I want `Refresh now`, `Pause 30 min`, and `Quit` menu
   items, so that I control polling without killing the process.
8. As a desktop owner, I want the tray app documented as mutually exclusive
   with `python -m modem.cli monitor`, so that I never cause self-eviction by
   running two pollers.
9. As a security-conscious owner, I want the tray app to log and display only
   safe fields, so that no password material, hashes, nonces, cookies, or full
   responses leak.

## Implementation Decisions

- Layout: `src/tray/app.py` (pystray wiring, poll thread, menu), `src/tray/icons.py`
  (pure status-to-icon/tooltip mapping + Pillow render). No `server.py`, no web
  assets.
- Deps: add `pystray` + `Pillow` only. Windows balloon via `Icon.notify()`.
- Polling reuses `cli.load_status`, `Monitor`, `ModemConfig.from_dotenv`, and
  `EnvSecretProvider` untouched — the tray is a consumer, not a second modem
  speaker.
- V1 alert subset: `LOW_BATTERY`, `FULL_CHARGE`, `UNREACHABLE`, `REACHABLE`.
  `CHARGING_STARTED` / `CHARGING_STOPPED` are computed by `Monitor` but ignored
  by the tray sink, keeping toasts to what the owner asked for.
- Icon states: green = charging, amber = low and not charging, grey =
  unreachable or session unavailable, neutral = discharging normally.
  `percent=None` never renders as `0%`; icon shows `–` and tooltip says
  `unreachable` or `session unavailable`.
- Poll thread is a daemon doing `run_once`-equivalent per tick; UI thread only
  swaps icon/tooltip and fires `notify()`. `Refresh now` triggers one
  out-of-band poll; `Pause 30 min` suspends polling with icon dimmed.
- Thresholds stay in `.env` (`LOW_BATTERY_PERCENT`, `FULL_BATTERY_PERCENT`);
  no in-UI editor in v1.
- Entrypoint: `python -m tray.app` with `src/` on the path, same as CLI.
- Safe fields only in icon, tooltip, toasts, and logs: percent, charging,
  reachable, session_available, event name, timestamp.

## Testing Decisions

- Pure mapping tests for `icons.py`: percent+charging to color/text/tooltip,
  including `None` percent, session-unavailable, and unreachable cases.
- Sink-filter test: given a `Monitor` event sequence, the tray sink notifies
  only on the v1 subset and drops charge start/stop.
- Dedup test via injected fake `poll()`: persistent low alerts once per run.
- No live-modem tests, no GUI event-loop tests.

## Out of Scope

- Web dashboard, TUI, Firefox extension, second-device support.
- Threshold editing UI, autostart installer, PyInstaller `.exe`.
- Email, Telegram, webhook, push, or sound alerts.
- SQLite persistence or restart recovery (in-memory `Monitor` dedup only).
- Automatic logout during monitoring.

## Further Notes

- Single-poller rule extends to this frontend: run the tray app OR
  `python -m modem.cli monitor`, never both.
- `cli.py status` one-shot remains for debugging but should not run on a loop
  alongside the tray app.
