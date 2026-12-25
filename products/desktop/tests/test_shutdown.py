from mifi_desktop.app import TrayApp


def test_menu_callbacks_accept_pystray_args():
    app = TrayApp()

    class FakeIcon:
        def __init__(self):
            self.stopped = False

        def stop(self):
            self.stopped = True

    icon = FakeIcon()
    app.stop(icon, object())
    assert app._stop.is_set()
    assert icon.stopped is True


def test_refresh_now_clears_pause():
    app = TrayApp()
    app.pause()
    app.poll_fn = lambda: (_ for _ in ()).throw(AssertionError("poll stubbed"))
    try:
        app.refresh_now()
    except AssertionError:
        pass
    assert app.paused_until == 0.0


def test_stop_sets_flag_without_window_or_icon():
    app = TrayApp()
    assert app.should_stop() is False
    app.stop()
    assert app.should_stop() is True


def test_update_display_survives_dead_window():
    from datetime import datetime, timezone

    from modem.battery import BatteryStatus

    app = TrayApp()

    class DeadWindow:
        def after(self, ms, fn, *args):
            raise RuntimeError("window destroyed")

    app.attach_window(DeadWindow())
    status = BatteryStatus(50, False, True, True, datetime.now(timezone.utc))
    app.update_display(status)  # must not raise
