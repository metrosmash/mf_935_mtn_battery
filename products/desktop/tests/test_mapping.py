from datetime import datetime, timezone

from modem.battery import BatteryStatus
from modem.monitor import Monitor, MonitorEvent
from mifi_desktop.app import ALERT_EVENTS, TrayAlert
from mifi_desktop.icons import icon_state, icon_text, tooltip


def make_status(percent, charging, reachable=True, session_available=True):
    return BatteryStatus(
        percent=percent,
        charging=charging,
        reachable=reachable,
        session_available=session_available,
        updated_at=datetime.now(timezone.utc),
    )


def test_icon_states_cover_charging_low_unreachable_normal():
    assert icon_state(make_status(87, True)) == "charging"
    assert icon_state(make_status(15, False)) == "low"
    assert icon_state(make_status(50, False)) == "normal"
    assert icon_state(make_status(None, None, reachable=False)) == "unreachable"


def test_missing_percent_never_renders_as_zero():
    status = make_status(None, None, reachable=True, session_available=False)
    assert icon_state(status) == "unreachable"
    assert icon_text(status) == "-"
    assert tooltip(status) == "MF935: session unavailable"


def test_tooltips_name_state_plainly():
    assert tooltip(make_status(87, True)) == "MF935: 87% - charging"
    assert tooltip(make_status(50, False)) == "MF935: 50% - not charging"
    assert tooltip(make_status(None, None, reachable=False)) == "MF935: unreachable"


def test_tray_sink_notifies_only_on_alert_subset():
    seen: list[str] = []
    sink = TrayAlert(lambda message, title: seen.append(title))

    for event in MonitorEvent:
        sink.send((event, 50, True))

    assert set(seen) == {event.name for event in ALERT_EVENTS}
    assert MonitorEvent.CHARGING_STARTED.name not in seen
    assert MonitorEvent.CHARGING_STOPPED.name not in seen


def test_persistent_low_notifies_once_until_cleared():
    seen: list[str] = []
    sink = TrayAlert(lambda message, title: seen.append(title))
    monitor = Monitor(low_battery_percent=20, full_battery_percent=95)

    for event in monitor.check(make_status(15, False)):
        sink.send((event, 15, False))
    for event in monitor.check(make_status(15, False)):
        sink.send((event, 15, False))

    assert seen == [MonitorEvent.LOW_BATTERY.name]
