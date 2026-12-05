import requests

API_URL = "https://api.telegram.org/bot{token}/{method}"


class TelegramApi:
    def __init__(self, token):
        self.token = token
        self.session = requests.Session()

    def call(self, method, payload = None, timeout = 15):
        url = API_URL.format(token = self.token, method = method)
        response = self.session.post(url, json = payload or {}, timeout = timeout)
        data = response.json()
        if not data.get("ok"):
            raise RuntimeError(f"{method}: {data.get('description')}")
        return data["result"]

    def send_message(self, chat_id, text):
        return self.call("sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "HTML"})

    def get_updates(self, offset, timeout = 30):
        payload = {"offset": offset, "timeout": timeout, "allowed_updates": ["message"]}
        return self.call("getUpdates", payload, timeout = timeout + 10)
