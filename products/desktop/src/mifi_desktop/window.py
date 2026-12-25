"""Small floating pill showing MiFi battery percent.

Normal (non-topmost) window; drag it anywhere and leave it visible while
scrolling. Close the window or Quit from the tray menu to exit.
"""

import logging

from modem.battery import BatteryStatus

from .widget import pill_colors, pill_text

logger = logging.getLogger(__name__)

WIDTH, HEIGHT = 220, 64


class PillWindow:
    def __init__(self, app, low_threshold: int = 20):
        import tkinter as tk

        self._app = app
        self._low_threshold = low_threshold
        self._root = tk.Tk()
        self._root.title("MF935 Battery")
        self._root.geometry(f"{WIDTH}x{HEIGHT}")
        self._root.resizable(False, False)
        self._root.attributes("-toolwindow", True)
        self._label = tk.Label(self._root, text="--%", font=("Segoe UI", 20, "bold"))
        self._label.pack(expand=True, fill="both")
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._bind_drag(self._root)
        self._bind_drag(self._label)
        app.attach_window(self)

    def _bind_drag(self, widget):
        widget.bind("<Button-1>", self._start_drag)
        widget.bind("<B1-Motion>", self._on_drag)

    def _start_drag(self, event):
        self._x, self._y = event.x, event.y

    def _on_drag(self, event):
        self._root.geometry(f"+{event.x_root - self._x}+{event.y_root - self._y}")

    def show(self, status: BatteryStatus) -> None:
        bg, fg = pill_colors(status, self._low_threshold)
        self._label.config(text=pill_text(status), bg=bg, fg=fg)
        self._root.config(bg=bg)

    def after(self, ms: int, fn, *args):
        try:
            self._root.after(ms, fn, *args)
        except Exception:
            logger.info("window already closed; dropping callback")

    def focus(self):
        self._root.deiconify()
        self._root.lift()

    def _on_close(self):
        self._app.stop()

    def _watch_stop_flag(self):
        if self._app.should_stop():
            try:
                self._root.destroy()
            except Exception:
                pass
            return
        self._root.after(250, self._watch_stop_flag)

    def run(self) -> None:
        self._root.after(250, self._watch_stop_flag)
        self._root.mainloop()
