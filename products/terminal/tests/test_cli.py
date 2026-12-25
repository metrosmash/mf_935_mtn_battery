import json

from mifi_terminal import cli


def test_status_prints_safe_json_only(capsys, monkeypatch):
    from datetime import datetime, timezone

    from modem.battery import BatteryStatus

    monkeypatch.setattr(
        cli,
        "load_status",
        lambda: BatteryStatus(18, False, True, True, datetime.now(timezone.utc)),
    )

    assert cli.main(["status"]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload == {
        "percent": 18,
        "charging": False,
        "reachable": True,
        "session_available": True,
        "updated_at": payload["updated_at"],
    }


def test_monitor_dry_run_uses_no_delivery_sink(monkeypatch):
    from modem.alerts import DryRunAlert
    from modem.monitor import Monitor

    seen = {}

    def fake_loop(config, monitor, sink, poll):
        seen["sink"] = sink
        seen["monitor"] = monitor

    monkeypatch.setattr(cli, "run_loop", fake_loop)

    assert cli.main(["monitor", "--dry-run"]) == 0

    assert isinstance(seen["sink"], DryRunAlert)
    assert isinstance(seen["monitor"], Monitor)
