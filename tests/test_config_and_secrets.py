import os

from modem.config import ModemConfig
from modem.secrets import EnvSecretProvider


def test_config_defaults_match_agreed_v1_values():
    config = ModemConfig.from_env({})

    assert config.host == "192.168.0.1"
    assert config.port == "80"
    assert config.protocol == "http"
    assert config.poll_interval_seconds == 60
    assert config.low_battery_percent == 20
    assert config.full_battery_percent == 95
    assert config.request_timeout_seconds == 10
    assert config.max_login_retries == 3


def test_secret_provider_reads_inner_hash_only(monkeypatch):
    monkeypatch.setenv("INNER_HASH", "ABC123")

    provider = EnvSecretProvider()

    assert provider.get_inner_hash() == "ABC123"
    assert "MIFI_PASSWORD" not in os.environ
