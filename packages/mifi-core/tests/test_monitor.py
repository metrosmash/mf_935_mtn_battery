from datetime import datetime, timezone

from modem.battery import BatteryStatus
from modem.monitor import Monitor, MonitorEvent


def make_status(percent, charging, reachable=True, session_available=True):
    return BatteryStatus(
        percent=percent,
        charging=charging,
        reachable=reachable,
        session_available=session_available,
        updated_at=datetime.now(timezone.utc),
    )


def test_low_while_not_charging_fires_once_until_cleared():
    monitor = Monitor(low_battery_percent=20, full_battery_percent=95)
    events = []

    events += monitor.check(make_status(15, False))
    events += monitor.check(make_status(15, False))
    assert events == [MonitorEvent.LOW_BATTERY]

    events = monitor.check(make_status(15, True))
    assert MonitorEvent.LOW_BATTERY not in events

    events = monitor.check(make_status(15, False))
    assert MonitorEvent.LOW_BATTERY in events


def test_low_never_fires_while_charging():
    monitor = Monitor(low_battery_percent=20, full_battery_percent=95)

    assert monitor.check(make_status(10, True)) != [MonitorEvent.LOW_BATTERY]


def test_charging_and_reachability_transitions_fire_once():
    monitor = Monitor(low_battery_percent=20, full_battery_percent=95)

    assert MonitorEvent.CHARGING_STARTED in monitor.check(make_status(50, True))
    assert MonitorEvent.CHARGING_STARTED not in monitor.check(make_status(51, True))
    assert MonitorEvent.CHARGING_STOPPED in monitor.check(make_status(52, False))
    assert MonitorEvent.FULL_CHARGE in monitor.check(make_status(95, False))
    assert MonitorEvent.FULL_CHARGE not in monitor.check(make_status(96, False))
    assert MonitorEvent.UNREACHABLE in monitor.check(make_status(None, None, reachable=False))
    assert MonitorEvent.UNREACHABLE not in monitor.check(make_status(None, None, reachable=False))
    assert MonitorEvent.REACHABLE in monitor.check(make_status(50, False))
