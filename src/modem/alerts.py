import logging

from .battery import BatteryStatus
from .monitor import MonitorEvent

logger = logging.getLogger(__name__)


class AlertSink:
    def send(self, delivered: tuple[MonitorEvent, BatteryStatus]) -> None:
        raise NotImplementedError


class ConsoleAlert(AlertSink):
    def send(self, delivered: tuple[MonitorEvent, BatteryStatus]) -> None:
        event, status = delivered
        print(f"{event.name}: percent={status.percent} charging={status.charging}")


class DryRunAlert(AlertSink):
    def send(self, delivered: tuple[MonitorEvent, BatteryStatus]) -> None:
        event, _ = delivered
        logger.info("dry run: would send %s", event.name)
