from modem.battery import BatteryStatus

BG = {
    "charging": "#2ea043",
    "low": "#d29922",
    "unreachable": "#6e7681",
    "normal": "#24292f",
}
FG = "#ffffff"


def pill_text(status: BatteryStatus) -> str:
    if not status.reachable:
        return "--%  offline"
    if not status.session_available or status.percent is None:
        return "--%  no session"
    dot = "\u25cf" if status.charging else "\u25cb"
    return f"{status.percent}%  {dot}"


def pill_colors(status: BatteryStatus, low_threshold: int = 20) -> tuple[str, str]:
    from .icons import icon_state

    return BG[icon_state(status, low_threshold)], FG


def pill_toast(status: BatteryStatus, low_threshold: int = 20) -> str | None:
    if not status.reachable:
        return "MiFi unreachable - polling is blind"
    if (
        status.session_available
        and status.percent is not None
        and status.charging is False
        and status.percent <= low_threshold
    ):
        return "Battery low - plug in the MiFi"
    return None
