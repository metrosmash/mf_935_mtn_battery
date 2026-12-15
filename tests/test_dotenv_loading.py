from modem.config import ModemConfig
from modem.secrets import EnvSecretProvider


def test_dotenv_file_values_flow_into_config_and_secrets(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text('INNER_HASH="FILEHASH"\nMIFI_HOST="192.168.0.5"\n', encoding="utf-8")
    monkeypatch.delenv("INNER_HASH", raising=False)
    monkeypatch.delenv("MIFI_HOST", raising=False)

    config = ModemConfig.from_dotenv(str(env_file))
    provider = EnvSecretProvider.from_dotenv(str(env_file))

    assert config.host == "192.168.0.5"
    assert provider.get_inner_hash() == "FILEHASH"
