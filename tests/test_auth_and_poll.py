from modem.zte_mf935 import ModemAuthError, SessionExpiredError, ZteMf935


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def _logged_in_poll(monkeypatch, modem, payload):
    def fake_get(url, params=None, timeout=None):
        if params.get("cmd") == "LD":
            return FakeResponse({"LD": "nonce"})
        return FakeResponse(payload)

    def fake_post(url, data=None, headers=None, timeout=None):
        return FakeResponse({"result": "0"})

    monkeypatch.setattr(modem.session, "get", fake_get)
    monkeypatch.setattr(modem.session, "post", fake_post)
    return modem.get_battery_status()


def test_prefers_voltage_percent_over_raw_value(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret")

    status = _logged_in_poll(
        monkeypatch,
        modem,
        {"battery_vol_percent": "65", "battery_value": "60", "battery_charging": "0", "loginfo": "ok"},
    )

    assert status.percent == 65
    assert status.charging is False
    assert status.session_available is True
    assert status.reachable is True


def test_empty_values_mean_session_unavailable(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret")

    status = _logged_in_poll(
        monkeypatch, modem, {"battery_vol_percent": "", "battery_value": "", "loginfo": ""}
    )

    assert status.percent is None
    assert status.charging is None
    assert status.session_available is False


def test_logged_out_flag_means_session_unavailable(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret")

    status = _logged_in_poll(
        monkeypatch,
        modem,
        {"battery_vol_percent": "80", "battery_value": "80", "battery_charging": "1", "loginfo": "expired"},
    )

    assert status.session_available is False


def test_bad_password_raises_auth_error(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret")
    calls = {"posts": 0}

    def fake_get(*args, **kwargs):
        return FakeResponse({"LD": "nonce"})

    def fake_post(*args, **kwargs):
        calls["posts"] += 1
        return FakeResponse({"result": "3"})

    monkeypatch.setattr(modem.session, "get", fake_get)
    monkeypatch.setattr(modem.session, "post", fake_post)

    try:
        modem.login()
    except ModemAuthError:
        pass
    else:
        raise AssertionError("expected ModemAuthError")

    assert calls["posts"] == 1


def test_contention_does_not_burn_retries(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret", max_login_retries=3)
    calls = {"posts": 0}

    def fake_get(*args, **kwargs):
        return FakeResponse({"LD": "nonce"})

    def fake_post(*args, **kwargs):
        calls["posts"] += 1
        return FakeResponse({"result": "2"})

    monkeypatch.setattr(modem.session, "get", fake_get)
    monkeypatch.setattr(modem.session, "post", fake_post)

    try:
        modem.login()
    except SessionExpiredError:
        pass
    else:
        raise AssertionError("expected SessionExpiredError")

    assert calls["posts"] == 1
