from datetime import datetime, timezone

from modem.battery import BatteryStatus
from modem.errors import ModemNetworkError
from modem.monitor import Monitor, MonitorEvent, run_once


def make_status(percent, charging):
    return BatteryStatus(
        percent=percent,
        charging=charging,
        reachable=True,
        session_available=True,
        updated_at=datetime.now(timezone.utc),
    )


def test_run_once_delivers_events_to_sink():
    delivered = []
    monitor = Monitor(low_battery_percent=20, full_battery_percent=95)

    run_once(lambda: make_status(15, False), monitor, delivered.append)

    assert (MonitorEvent.LOW_BATTERY, 15, False) in delivered


def test_run_once_survives_poll_errors_without_alerting():
    delivered = []
    monitor = Monitor(low_battery_percent=20, full_battery_percent=95)

    def failing_poll():
        raise ModemNetworkError("modem unreachable")

    run_once(failing_poll, monitor, delivered.append)

    assert delivered == []
