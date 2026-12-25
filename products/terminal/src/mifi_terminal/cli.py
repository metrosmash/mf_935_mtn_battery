"""Single-poller CLI for the ZTE MF935 battery monitor.

Do not run `status` and `monitor` at the same time: the device holds one
global session and concurrent pollers evict each other.
"""

import argparse
import json
import logging
import sys

from modem.alerts import ConsoleAlert, DryRunAlert
from modem.battery import BatteryStatus
from modem.monitor import Monitor
from modem.service import load_config, load_status, run_loop

logger = logging.getLogger(__name__)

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
    config = load_config()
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
