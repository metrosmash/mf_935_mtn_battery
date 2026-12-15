from datetime import datetime, timezone

from modem.battery import BatteryStatus


def test_unavailable_status_is_distinct_from_zero_percent():
    unavailable = BatteryStatus(
        percent=None,
        charging=None,
        reachable=False,
        session_available=False,
        updated_at=datetime.now(timezone.utc),
    )
    assert unavailable.percent is None
    assert unavailable.session_available is False
