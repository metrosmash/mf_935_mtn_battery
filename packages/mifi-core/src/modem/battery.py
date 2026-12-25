from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BatteryStatus:
    percent: int | None
    charging: bool | None
    reachable: bool
    session_available: bool
    updated_at: datetime
