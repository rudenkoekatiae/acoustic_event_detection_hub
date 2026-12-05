import json
import threading
import time

import config
from alerts import Alert, format_alert
from sources import http_server, serial_reader
from telegram_api import TelegramApi

HELP = (
    "Acoustic Event Detection Hub\n"
    "/start - підписатися на тривоги\n"
    "/stop - відписатися\n"
    "/status - стан хаба\n"
    "/test - тестове сповіщення"
)


class Hub:
    def __init__(self, api):
        self.api = api
        self.lock = threading.Lock()
        self.subscribers = self.load_subscribers()
        self.started = time.time()
        self.alert_count = 0
        self.last_alert = None

    def load_subscribers(self):
        if config.SUBSCRIBERS_FILE.exists():
            return set(json.loads(config.SUBSCRIBERS_FILE.read_text()))
        return set()

    def save_subscribers(self):
        config.SUBSCRIBERS_FILE.write_text(json.dumps(sorted(self.subscribers)))

    def on_alert(self, alert):
        with self.lock:
            self.alert_count += 1
            self.last_alert = alert
            chats = list(self.subscribers)
        print(f"alert: {alert.label} {alert.prob:.2f} via {alert.source}")
        text = format_alert(alert, config.HUB_NAME)
        for chat_id in chats:
            try:
                self.api.send_message(chat_id, text)
            except Exception as exc:
                print(f"send to {chat_id} failed: {exc}")

    def status_text(self):
        uptime = int(time.time() - self.started)
        last = "немає"
        if self.last_alert:
            when = time.strftime("%H:%M:%S", time.localtime(self.last_alert.timestamp))
            last = f"{self.last_alert.label} ({self.last_alert.prob * 100:.0f}%) о {when}"
        return (
            f"Хаб: {config.HUB_NAME}\n"
            f"Працює: {uptime // 3600} год {uptime % 3600 // 60} хв\n"
            f"Тривог: {self.alert_count}\n"
            f"Остання: {last}\n"
            f"Підписників: {len(self.subscribers)}"
        )

    def handle(self, message):
        chat_id = message["chat"]["id"]
        command = message.get("text", "").split()[0].split("@")[0] if message.get("text") else ""
        if command == "/start":
            with self.lock:
                self.subscribers.add(chat_id)
                self.save_subscribers()
            self.api.send_message(chat_id, "Підписку оформлено.\n\n" + HELP)
        elif command == "/stop":
            with self.lock:
                self.subscribers.discard(chat_id)
                self.save_subscribers()
            self.api.send_message(chat_id, "Ви відписалися від тривог.")
        elif command == "/status":
            self.api.send_message(chat_id, self.status_text())
        elif command == "/test":
            self.on_alert(Alert(label = "baby_cry", prob = 0.99, source = "test"))
        else:
            self.api.send_message(chat_id, HELP)

    def poll(self, stop_event):
        offset = 0
        while not stop_event.is_set():
            try:
                updates = self.api.get_updates(offset)
            except Exception as exc:
                print(f"getUpdates: {exc}")
                stop_event.wait(5)
                continue
            for update in updates:
                offset = update["update_id"] + 1
                if "message" in update:
                    self.handle(update["message"])


def main():
    if not config.TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set (see .env.example)")

    hub = Hub(TelegramApi(config.TOKEN))
    stop_event = threading.Event()

    if config.SERIAL_PORT:
        args = (config.SERIAL_PORT, config.SERIAL_BAUD, hub.on_alert, stop_event)
        threading.Thread(target = serial_reader, args = args, daemon = True).start()
    if config.HTTP_PORT:
        http_server(config.HTTP_PORT, hub.on_alert)

    print("bot: polling Telegram, Ctrl+C to exit")
    try:
        hub.poll(stop_event)
    except KeyboardInterrupt:
        stop_event.set()


if __name__ == "__main__":
    main()
