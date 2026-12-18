"""Windows desktop frontend for the ZTE MF935 battery monitor.

Small floating pill window plus a tray icon, sharing one poller. Run this app
OR ``python -m modem.cli monitor``, never both: the device holds one global
session slot and concurrent pollers evict each other.
"""

import logging
import threading
import time

from modem.alerts import AlertSink
from modem.battery import BatteryStatus
from modem.cli import find_env_file, load_status
from modem.config import ModemConfig
from modem.monitor import Monitor, MonitorEvent, run_once
from modem.secrets import EnvSecretProvider

from .icons import render_icon, tooltip

logger = logging.getLogger(__name__)

ALERT_EVENTS = frozenset(
    {
        MonitorEvent.LOW_BATTERY,
        MonitorEvent.FULL_CHARGE,
        MonitorEvent.UNREACHABLE,
        MonitorEvent.REACHABLE,
    }
)

EVENT_MESSAGES = {
    MonitorEvent.LOW_BATTERY: "Battery low - plug in the MiFi",
    MonitorEvent.FULL_CHARGE: "Battery full - you can unplug",
    MonitorEvent.UNREACHABLE: "MiFi unreachable - polling is blind",
    MonitorEvent.REACHABLE: "MiFi reachable again",
}


class TrayAlert(AlertSink):
    def __init__(self, notify):
        self._notify = notify

    def send(self, delivered: tuple[MonitorEvent, int | None, bool | None]) -> None:
        event, _, _ = delivered
        if event not in ALERT_EVENTS:
            return
        message = EVENT_MESSAGES[event]
        logger.info("tray alert: %s", event.name)
        self._notify(message, event.name)


class TrayApp:
    def __init__(self, poll_interval_seconds=60, low_percent=20, full_percent=95, paused_seconds=1800):
        self.poll_interval_seconds = poll_interval_seconds
        self.paused_seconds = paused_seconds
        self.monitor = Monitor(low_percent, full_percent)
        self.paused_until = 0.0
        self.icon = None
        self._window = None
        self._stop = threading.Event()

    def poll_fn(self):
        return load_status()

    def poll_and_update(self) -> None:
        if time.monotonic() < self.paused_until:
            return
        latest: list[BatteryStatus] = []

        def poll_and_capture() -> BatteryStatus:
            status = self.poll_fn()
            latest.append(status)
            return status

        run_once(poll_and_capture, self.monitor, TrayAlert(self.notify).send)
        if not latest:
            logger.info("tray poll failed; keeping last icon")
            return
        self.update_display(latest[-1])

    def should_stop(self) -> bool:
        return self._stop.is_set()

    def update_display(self, status: BatteryStatus) -> None:
        if self._window is not None:
            try:
                self._window.after(0, self._window.show, status)
            except Exception:
                logger.info("window gone; skipping update")
        if self.icon is None:
            return
        self.icon.icon = render_icon(status, self.monitor.low_battery_percent)
        self.icon.title = tooltip(status)

    def notify(self, message: str, title: str) -> None:
        if self.icon is None:
            logger.info("tray notify (no icon): %s", message)
            return
        try:
            self.icon.notify(message, title)
        except Exception:
            logger.info("tray notify failed: %s", message)

    def refresh_now(self) -> None:
        self.paused_until = 0.0
        self.poll_and_update()

    def pause(self) -> None:
        self.paused_until = time.monotonic() + self.paused_seconds

    def run_loop(self) -> None:
        while not self._stop.is_set():
            self.poll_and_update()
            self._stop.wait(self.poll_interval_seconds)

    def stop(self, icon=None, item=None) -> None:
        self._stop.set()
        target = icon if icon is not None else self.icon
        if target is not None:
            target.stop()

    def attach_window(self, window) -> None:
        self._window = window

    def start_tray_icon(self) -> None:
        import pystray

        self.icon = pystray.Icon(
            "mf935-battery",
            render_icon_snapshot_pending(),
            "MF935: starting...",
            menu=pystray.Menu(
                pystray.MenuItem("Show", lambda icon, item: self.focus_window(), default=True),
                pystray.MenuItem("Refresh now", lambda icon, item: self.refresh_now()),
                pystray.MenuItem("Pause 30 min", lambda icon, item: self.pause()),
                pystray.MenuItem("Quit", lambda icon, item: self.stop(icon, item)),
            ),
        )
        self.icon.run()

    def focus_window(self) -> None:
        if self._window is not None:
            self._window.after(0, self._window.focus)

    def run(self) -> int:
        logging.basicConfig(level=logging.INFO)
        logger.info("desktop app starting (single poller; stop cli monitor first)")
        poller = threading.Thread(target=self.run_loop, daemon=True)
        poller.start()
        tray = threading.Thread(target=self.start_tray_icon, daemon=True)
        tray.start()
        try:
            from .window import PillWindow

            PillWindow(self, self.monitor.low_battery_percent).run()
        except KeyboardInterrupt:
            logger.info("desktop app stopped by user")
        finally:
            self._stop.set()
        return 0


def render_icon_snapshot_pending():
    from datetime import datetime, timezone

    pending = BatteryStatus(None, None, False, False, datetime.now(timezone.utc))
    return render_icon(pending)


def main() -> int:
    env_file = find_env_file()
    if env_file:
        config = ModemConfig.from_dotenv(env_file)
        secrets = EnvSecretProvider.from_dotenv(env_file)
    else:
        config = ModemConfig.from_env()
        secrets = EnvSecretProvider()
    _ = secrets
    app = TrayApp(
        poll_interval_seconds=config.poll_interval_seconds,
        low_percent=config.low_battery_percent,
        full_percent=config.full_battery_percent,
    )
    app.poll_fn = lambda: load_status(config)
    return app.run()


if __name__ == "__main__":
    raise SystemExit(main())
