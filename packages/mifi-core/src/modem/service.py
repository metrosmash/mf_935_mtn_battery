"""Shared configuration loading and modem polling operations."""

import time
from pathlib import Path
from typing import Callable

from .alerts import AlertSink
from .battery import BatteryStatus
from .config import ModemConfig
from .monitor import Monitor, run_once
from .secrets import EnvSecretProvider, SecretProvider
from .zte_mf935 import ZteMf935

ENV_CANDIDATES = (Path(".env"), Path("src/modem/.env"))


def find_env_file() -> str | None:
    for candidate in ENV_CANDIDATES:
        if candidate.is_file():
            return str(candidate)
    return None


def load_config() -> ModemConfig:
    env_file = find_env_file()
    return ModemConfig.from_dotenv(env_file) if env_file else ModemConfig.from_env()


def load_status(
    config: ModemConfig | None = None,
    secrets: SecretProvider | None = None,
) -> BatteryStatus:
    env_file = find_env_file()
    if config is None:
        config = ModemConfig.from_dotenv(env_file) if env_file else ModemConfig.from_env()
    if secrets is None:
        secrets = EnvSecretProvider.from_dotenv(env_file) if env_file else EnvSecretProvider()
    with ZteMf935(
        config.protocol,
        config.host,
        config.port,
        secrets.get_inner_hash(),
        timeout_seconds=config.request_timeout_seconds,
        max_login_retries=config.max_login_retries,
    ) as modem:
        return modem.get_battery_status()


def run_loop(
    config: ModemConfig,
    monitor: Monitor,
    sink: AlertSink,
    poll: Callable[[], BatteryStatus],
) -> None:
    while True:
        run_once(poll, monitor, sink.send)
        time.sleep(config.poll_interval_seconds)
