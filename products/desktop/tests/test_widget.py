from datetime import datetime, timezone

from modem.battery import BatteryStatus
from mifi_desktop.widget import pill_colors, pill_text, pill_toast


def make_status(percent, charging, reachable=True, session_available=True):
    return BatteryStatus(
        percent=percent,
        charging=charging,
        reachable=reachable,
        session_available=session_available,
        updated_at=datetime.now(timezone.utc),
    )


def test_pill_text_shows_percent_and_charge_state():
    assert pill_text(make_status(87, True)) == "87%  \u25cf"
    assert pill_text(make_status(50, False)) == "50%  \u25cb"


def test_pill_text_never_shows_zero_for_missing_data():
    assert pill_text(make_status(None, None, reachable=False)) == "--%  offline"
    assert pill_text(make_status(None, None, session_available=False)) == "--%  no session"
    for text in (pill_text(make_status(None, None, reachable=False)),):
        assert "0%" not in text


def test_pill_colors_match_icon_states():
    assert pill_colors(make_status(87, True))[0] == "#2ea043"
    assert pill_colors(make_status(15, False))[0] == "#d29922"
    assert pill_colors(make_status(None, None, reachable=False))[0] == "#6e7681"
    assert pill_colors(make_status(50, False))[0] == "#24292f"


def test_pill_toast_only_for_unreachable_or_low():
    assert pill_toast(make_status(15, False)) == "Battery low - plug in the MiFi"
    assert pill_toast(make_status(None, None, reachable=False)) is not None
    assert pill_toast(make_status(87, True)) is None
    assert pill_toast(make_status(50, False)) is None
