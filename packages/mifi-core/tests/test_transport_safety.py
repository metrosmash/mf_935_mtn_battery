import pytest
import requests

from modem.zte_mf935 import ModemNetworkError, ModemResponseError, ZteMf935


def test_unreachable_modem_maps_to_network_error():
    modem = ZteMf935("http", "192.0.2.1", "80", "secret", timeout_seconds=0.01)

    with pytest.raises(ModemNetworkError):
        modem.get_battery_status()


def test_malformed_response_maps_to_response_error(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret", timeout_seconds=10)

    class BadResponse:
        def raise_for_status(self):
            return None

        def json(self):
            raise ValueError("not json")

        @property
        def text(self):
            return "<html>"

    monkeypatch.setattr(modem.session, "get", lambda *a, **k: BadResponse())

    with pytest.raises(ModemResponseError):
        modem.get_battery_status()


def test_http_error_maps_to_response_error(monkeypatch):
    modem = ZteMf935("http", "192.168.0.1", "80", "secret", timeout_seconds=10)

    def fail(*args, **kwargs):
        raise requests.HTTPError("500")

    monkeypatch.setattr(modem.session, "get", fail)

    with pytest.raises(ModemResponseError):
        modem.get_battery_status()
