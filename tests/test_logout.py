from modem.zte_mf935 import ZteMf935
from tests.test_auth_and_poll import FakeResponse


def test_logout_returns_true_when_session_cleared(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret")
    calls = {"cmds": []}

    def fake_get(url, params=None, timeout=None):
        calls["cmds"].append(params.get("cmd"))
        if params.get("multi_data") == "1":
            return FakeResponse({"cr_version": "CR", "wa_inner_version": "WA"})
        if params.get("cmd") == "RD":
            return FakeResponse({"RD": "rd-nonce"})
        return FakeResponse({"loginfo": "expired"})

    def fake_post(url, data=None, headers=None, timeout=None):
        assert data["goformId"] == "LOGOUT"
        assert "AD" in data
        return FakeResponse({"result": "success"})

    monkeypatch.setattr(modem.session, "get", fake_get)
    monkeypatch.setattr(modem.session, "post", fake_post)

    assert modem.logout() is True
