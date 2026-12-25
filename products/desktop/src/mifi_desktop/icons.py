from modem.battery import BatteryStatus

ICON_SIZE = 64

COLORS = {
    "charging": (46, 160, 67),
    "low": (210, 153, 0),
    "unreachable": (130, 130, 130),
    "normal": (36, 36, 36),
}


def icon_state(status: BatteryStatus, low_threshold: int = 20) -> str:
    if not status.reachable or not status.session_available or status.percent is None:
        return "unreachable"
    if status.charging is True:
        return "charging"
    if status.charging is False and status.percent <= low_threshold:
        return "low"
    return "normal"


def icon_text(status: BatteryStatus) -> str:
    if status.percent is None:
        return "-"
    return str(status.percent)


def tooltip(status: BatteryStatus) -> str:
    if not status.reachable:
        return "MF935: unreachable"
    if not status.session_available or status.percent is None:
        return "MF935: session unavailable"
    charging = "charging" if status.charging else "not charging"
    return f"MF935: {status.percent}% - {charging}"


def render_icon(status: BatteryStatus, low_threshold: int = 20):
    from PIL import Image, ImageDraw

    color = COLORS[icon_state(status, low_threshold)]
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([2, 2, ICON_SIZE - 3, ICON_SIZE - 3], radius=12, fill=color)
    text = icon_text(status)
    bbox = draw.textbbox((0, 0), text)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    draw.text(((ICON_SIZE - width) / 2, (ICON_SIZE - height) / 2), text, fill="white")
    return image
