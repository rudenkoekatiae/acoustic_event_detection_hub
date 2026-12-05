import os
from pathlib import Path


def load_env(path):
    if not path.exists():
        return
    for line in path.read_text(encoding = "utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env(Path(__file__).with_name(".env"))

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
SERIAL_PORT = os.environ.get("SERIAL_PORT", "")
SERIAL_BAUD = int(os.environ.get("SERIAL_BAUD", "115200"))
HTTP_PORT = int(os.environ.get("HTTP_PORT", "0"))
HUB_NAME = os.environ.get("HUB_NAME", "Acoustic Hub")
SUBSCRIBERS_FILE = Path(__file__).with_name("subscribers.json")
