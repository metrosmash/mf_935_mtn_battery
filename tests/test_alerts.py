from datetime import datetime, timezone

from modem.alerts import ConsoleAlert, DryRunAlert
from modem.battery import BatteryStatus
from modem.monitor import MonitorEvent


def make_status():
    return BatteryStatus(
        percent=15, charging=False, reachable=True, session_available=True,
        updated_at=datetime.now(timezone.utc),
    )


def test_console_sink_delivers_without_secrets(capsys):
    ConsoleAlert().send((MonitorEvent.LOW_BATTERY, make_status()))

    output = capsys.readouterr().out
    assert "LOW_BATTERY" in output
    assert "15" in output
    for secret in ("INNER_HASH", "password", "LD", "cookie", "stok"):
        assert secret not in output


def test_dry_run_evaluates_without_delivering(capsys):
    DryRunAlert().send((MonitorEvent.LOW_BATTERY, make_status()))

    assert capsys.readouterr().out == ""
