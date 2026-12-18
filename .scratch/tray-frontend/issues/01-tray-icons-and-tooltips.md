# 01: Tray icons and tooltips

**What to build:** a pure `src/tray/icons.py` mapping `BatteryStatus` to tray
icon image plus tooltip text, so percent and state are glanceable with no GUI
loop needed to test.

**Blocked by:** None (can start immediately).

**Status:** resolved

## Answer

Added `src/tray/icons.py` with `icon_state`, `icon_text`, `tooltip`, and
Pillow `render_icon`. Missing percent never renders as `0%`. Covered by
`tests/test_tray_mapping.py`.

- [ ] `icon_state(status) -> ("charging" | "low" | "unreachable" | "normal")`
  with `percent=None` or unreachable/session-unavailable mapping to
  `unreachable`, never `0%`.
- [ ] `render_icon(state, percent) -> Pillow Image` 64x64 with percent text and
  state color ring/background.
- [ ] `tooltip(status) -> str`, e.g. `MF935: 87% • charging`,
  `MF935: unreachable`, `MF935: session unavailable`.
- [ ] No modem, network, or pystray imports in this module; Pillow only.
- [ ] Tests in `tests/test_tray_mapping.py` cover all four states plus `None`
  percent and session-unavailable.
