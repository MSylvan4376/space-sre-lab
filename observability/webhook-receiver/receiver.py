"""Local Alertmanager webhook receiver for notification testing."""

import json
import signal
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROUTES = {
    "/page": "page-webhook",
    "/ticket": "ticket-webhook",
    "/default": "default-webhook",
}

MAX_BODY_BYTES = 1024 * 1024


class WebhookHandler(BaseHTTPRequestHandler):

    def respond(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            self.respond(200, {"status": "ok"})
        else:
            self.respond(404, {"error": "not found"})

    def do_POST(self):
        if self.path not in ROUTES:
            self.respond(404, {"error": "unknown route"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.respond(400, {"error": "invalid content length"})
            return

        if length <= 0:
            self.respond(400, {"error": "empty payload"})
            return

        if length > MAX_BODY_BYTES:
            self.respond(413, {"error": "payload too large"})
            return

        try:
            payload = json.loads(self.rfile.read(length))
        except (ValueError, UnicodeDecodeError):
            self.respond(400, {"error": "invalid JSON"})
            return

        if not isinstance(payload, dict):
            self.respond(400, {"error": "invalid payload"})
            return

        if payload.get("receiver") != ROUTES[self.path]:
            self.respond(400, {"error": "receiver mismatch"})
            return

        if payload.get("status") not in ("firing", "resolved"):
            self.respond(400, {"error": "invalid alert status"})
            return

        alerts = payload.get("alerts")

        if not isinstance(alerts, list) or not alerts:
            self.respond(400, {"error": "missing alerts"})
            return

        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "alertmanager_notification",
            "route": self.path,
            "receiver": payload["receiver"],
            "status": payload["status"],
            "alert_count": len(alerts),
            "payload": payload,
        }

        print(json.dumps(event), flush=True)

        self.respond(200, {"status": "accepted"})

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8081), WebhookHandler)
    shutdown_requested = threading.Event()

    def handle_shutdown(signum, frame):
        if shutdown_requested.is_set():
            return

        shutdown_requested.set()

        print(json.dumps({
            "event": "receiver_shutdown_requested",
            "signal": signal.Signals(signum).name,
        }), flush=True)

        threading.Thread(
            target=server.shutdown,
            daemon=True,
        ).start()

    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    print(json.dumps({
        "event": "receiver_started",
        "port": 8081,
    }), flush=True)

    try:
        server.serve_forever()
    finally:
        server.server_close()

        print(json.dumps({
            "event": "receiver_stopped",
        }), flush=True)
