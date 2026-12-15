import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ModemConfig:
    host: str = "192.168.0.1"
    port: str = "80"
    protocol: str = "http"
    poll_interval_seconds: int = 60
    low_battery_percent: int = 20
    full_battery_percent: int = 95
    request_timeout_seconds: int = 10
    max_login_retries: int = 3

    @classmethod
    def from_env(cls, env: dict | None = None) -> "ModemConfig":
        source = env if env is not None else os.environ
        return cls(
            host=str(source.get("MIFI_HOST", "192.168.0.1")),
            port=str(source.get("MIFI_PORT", "80")),
            protocol=str(source.get("MIFI_PROTOCOL", "http")),
            poll_interval_seconds=int(source.get("POLL_INTERVAL_SECONDS", 60)),
            low_battery_percent=int(source.get("LOW_BATTERY_PERCENT", 20)),
            full_battery_percent=int(source.get("FULL_BATTERY_PERCENT", 95)),
            request_timeout_seconds=int(source.get("REQUEST_TIMEOUT_SECONDS", 10)),
            max_login_retries=int(source.get("MAX_LOGIN_RETRIES", 3)),
        )
