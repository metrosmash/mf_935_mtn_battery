"""Single-poller CLI for the ZTE MF935 battery monitor.

Do not run `status` and `monitor` at the same time: the device holds one
global session and concurrent pollers evict each other.
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path

from .alerts import ConsoleAlert, DryRunAlert
from .battery import BatteryStatus
from .config import ModemConfig
from .monitor import Monitor, run_once
from .secrets import EnvSecretProvider
from .zte_mf935 import ZteMf935

logger = logging.getLogger(__name__)

ENV_CANDIDATES = (Path(".env"), Path("src/modem/.env"), Path(__file__).resolve().parent / ".env")


def find_env_file() -> str | None:
    for candidate in ENV_CANDIDATES:
        if candidate.is_file():
            return str(candidate)
    return None


def load_status(config: ModemConfig | None = None, secrets=None) -> BatteryStatus:
    env_file = find_env_file()
    if config is None:
        config = ModemConfig.from_dotenv(env_file) if env_file else ModemConfig.from_env()
    if secrets is None:
        secrets = EnvSecretProvider.from_dotenv(env_file) if env_file else EnvSecretProvider()
    inner_hash = secrets.get_inner_hash()
    with ZteMf935(
        config.protocol,
        config.host,
        config.port,
        inner_hash,
        timeout_seconds=config.request_timeout_seconds,
        max_login_retries=config.max_login_retries,
    ) as modem:
        return modem.get_battery_status()


def run_loop(config, monitor, sink, poll) -> None:
    while True:
        run_once(poll, monitor, sink.send)
        time.sleep(config.poll_interval_seconds)


def cmd_status() -> int:
    status = load_status()
    print(
        json.dumps(
            {
                "percent": status.percent,
                "charging": status.charging,
                "reachable": status.reachable,
                "session_available": status.session_available,
                "updated_at": status.updated_at.isoformat(),
            }
        )
    )
    return 0


def cmd_monitor(dry_run: bool = False) -> int:
    env_file = find_env_file()
    config = ModemConfig.from_dotenv(env_file) if env_file else ModemConfig.from_env()
    monitor = Monitor(config.low_battery_percent, config.full_battery_percent)
    sink = DryRunAlert() if dry_run else ConsoleAlert()
    logging.basicConfig(level=logging.INFO)
    logger.info("monitor starting (single poller; stop others first)")
    try:
        run_loop(config, monitor, sink, lambda: load_status(config))
    except KeyboardInterrupt:
        logger.info("monitor stopped by user")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mifi-battery")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    monitor_parser = sub.add_parser("monitor")
    monitor_parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "status":
        return cmd_status()
    return cmd_monitor(dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
