import logging

from .monitor import MonitorEvent

logger = logging.getLogger(__name__)


class AlertSink:
    def send(self, delivered: tuple[MonitorEvent, int | None, bool | None]) -> None:
        raise NotImplementedError


class ConsoleAlert(AlertSink):
    def send(self, delivered: tuple[MonitorEvent, int | None, bool | None]) -> None:
        event, percent, charging = delivered
        print(f"{event.name}: percent={percent} charging={charging}")


class DryRunAlert(AlertSink):
    def send(self, delivered: tuple[MonitorEvent, int | None, bool | None]) -> None:
        event, _, _ = delivered
        logger.info("dry run: would send %s", event.name)
