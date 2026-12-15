from modem.zte_mf935 import ZteMf935
from tests.test_auth_and_poll import FakeResponse


def test_expired_session_triggers_one_bounded_relogin(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret", max_login_retries=3)
    states = {"polls": 0}

    def fake_get(url, params=None, timeout=None):
        if params.get("cmd") == "LD":
            return FakeResponse({"LD": "nonce"})
        states["polls"] += 1
        if states["polls"] == 1:
            return FakeResponse({"battery_value": "", "loginfo": ""})
        return FakeResponse(
            {"battery_vol_percent": "55", "battery_value": "55", "battery_charging": "0", "loginfo": "ok"}
        )

    def fake_post(url, data=None, headers=None, timeout=None):
        return FakeResponse({"result": "0"})

    monkeypatch.setattr(modem.session, "get", fake_get)
    monkeypatch.setattr(modem.session, "post", fake_post)

    status = modem.get_battery_status()

    assert states["polls"] == 2
    assert status.percent == 55
    assert status.session_available is True
