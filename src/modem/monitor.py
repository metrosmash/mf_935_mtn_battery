from enum import Enum, auto
from typing import Callable

from .battery import BatteryStatus
from .errors import ModemError

import logging

logger = logging.getLogger(__name__)


class MonitorEvent(Enum):
    LOW_BATTERY = auto()
    CHARGING_STARTED = auto()
    CHARGING_STOPPED = auto()
    FULL_CHARGE = auto()
    UNREACHABLE = auto()
    REACHABLE = auto()


class Monitor:
    def __init__(self, low_battery_percent: int = 20, full_battery_percent: int = 95):
        self.low_battery_percent = low_battery_percent
        self.full_battery_percent = full_battery_percent
        self.low_active = False
        self.full_active = False
        self.was_charging: bool | None = None
        self.was_reachable: bool | None = None

    def check(self, status: BatteryStatus) -> list[MonitorEvent]:
        events: list[MonitorEvent] = []
        if not status.reachable:
            if self.was_reachable is not False:
                events.append(MonitorEvent.UNREACHABLE)
            self.was_reachable = False
            return events
        if self.was_reachable is False:
            events.append(MonitorEvent.REACHABLE)
        self.was_reachable = True

        if status.charging is True and self.was_charging is not True:
            events.append(MonitorEvent.CHARGING_STARTED)
        elif status.charging is False and self.was_charging is True:
            events.append(MonitorEvent.CHARGING_STOPPED)
        self.was_charging = status.charging

        if (
            status.percent is not None
            and status.charging is False
            and status.percent <= self.low_battery_percent
        ):
            if not self.low_active:
                events.append(MonitorEvent.LOW_BATTERY)
                self.low_active = True
        else:
            self.low_active = False

        if status.percent is not None and status.percent >= self.full_battery_percent:
            if not self.full_active:
                events.append(MonitorEvent.FULL_CHARGE)
                self.full_active = True
        elif status.percent is not None and status.percent < self.full_battery_percent:
            self.full_active = False

        return events


def run_once(
    poll: Callable[[], BatteryStatus],
    monitor: "Monitor",
    sink: Callable[[tuple], None],
) -> None:
    try:
        status = poll()
    except ModemError as exc:
        logger.info("poll failed; continuing: %s", type(exc).__name__)
        return
    for event in monitor.check(status):
        sink((event, status.percent, status.charging))
