# 04: Floating pill window plus tray

**What to build:** a small always-visible pill window (`src/tray/window.py`)
plus pure view-model (`src/tray/widget.py`), sharing the existing single
poller and tray icon, so the owner sees battery percent while scrolling.

**Status:** resolved

## Answer

Added `widget.py` (`pill_text`, `pill_colors`, `pill_toast`) and `window.py`
(220x64 draggable tkinter pill, normal non-topmost window). `TrayApp` gained
`attach_window` / `focus_window` / `start_tray_icon`; poll thread, tray thread,
and tkinter mainloop each own one thread, with `after(0, ...)` marshaling UI
updates. Tray menu gained `Show`. Tests in `test_widget.py` cover pill text
(`87% ●` charging, `50% ○` normal, `--%` never `0%`), colors, and toast
filtering. Full suite: 38 passed.
