import json
import time
from dataclasses import dataclass, field

ALERT_PREFIX = "ALERT "

LABELS_UA = {
    "baby_cry": "👶 Плач дитини",
    "glass_breaking": "🪟 Розбиття скла",
    "siren": "🚨 Сирена",
    "scream": "😱 Крик",
    "water_leak": "💧 Витік води",
    "gas_leak": "🔥 Витік газу",
}


@dataclass
class Alert:
    label: str
    prob: float
    source: str
    class_id: int = -1
    timestamp: float = field(default_factory = time.time)


def parse_line(line, source = "uart"):
    pos = line.find(ALERT_PREFIX)
    if pos < 0:
        return None
    try:
        data = json.loads(line[pos + len(ALERT_PREFIX):].strip())
    except json.JSONDecodeError:
        return None
    return from_dict(data, source)


def from_dict(data, source):
    if "label" not in data:
        return None
    return Alert(
        label = str(data["label"]),
        prob = float(data.get("prob", 0.0)),
        class_id = int(data.get("class_id", -1)),
        source = source,
    )


def format_alert(alert, hub_name):
    title = LABELS_UA.get(alert.label, alert.label)
    when = time.strftime("%H:%M:%S %d.%m.%Y", time.localtime(alert.timestamp))
    return (
        f"<b>ТРИВОГА: {title}</b>\n"
        f"Ймовірність: {alert.prob * 100:.0f}%\n"
        f"Хаб: {hub_name}\n"
        f"Час: {when}"
    )
