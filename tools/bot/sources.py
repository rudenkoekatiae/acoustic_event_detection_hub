import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from alerts import from_dict, parse_line


def serial_reader(port, baud, on_alert, stop_event):
    import serial

    while not stop_event.is_set():
        try:
            with serial.Serial(port, baud, timeout = 1) as conn:
                print(f"serial: listening on {port} @ {baud}")
                while not stop_event.is_set():
                    raw = conn.readline()
                    if not raw:
                        continue
                    alert = parse_line(raw.decode("utf-8", errors = "ignore"))
                    if alert:
                        on_alert(alert)
        except serial.SerialException as exc:
            print(f"serial: {exc}, retry in 3 s")
            stop_event.wait(3)


def http_server(port, on_alert):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/alert":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", 0))
            try:
                alert = from_dict(json.loads(self.rfile.read(length)), "http")
            except (json.JSONDecodeError, ValueError, TypeError):
                alert = None
            if alert is None:
                self.send_error(400)
                return
            on_alert(alert)
            self.send_response(204)
            self.end_headers()

        def log_message(self, fmt, *args):
            pass

    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"http: POST /alert on port {port}")
    threading.Thread(target = server.serve_forever, daemon = True).start()
    return server
