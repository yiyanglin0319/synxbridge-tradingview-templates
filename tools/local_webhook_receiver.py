#!/usr/bin/env python3
"""Local-only helper: accept a JSON POST and write it to a file.

This script is a teaching aid for LocalWebhookReceiverEA.mq5.
It binds to 127.0.0.1 by default, never forwards the payload, and
must not be pointed at SynxBridge or any other remote trading API.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


LATEST_NAME = "latest.json"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Write posted alert JSON to a local folder. Binds to 127.0.0.1 by default."
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Bind port (default: 8765)")
    parser.add_argument(
        "--out-dir",
        default="./signals",
        help="Folder where JSON files are written",
    )
    parser.add_argument(
        "--expected-secret",
        default="",
        help="If set, reject posts whose JSON secret does not match",
    )
    return parser.parse_args()


def make_handler(out_dir: Path, expected_secret: str):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: dict) -> None:
            payload = json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:  # noqa: N802
            if self.path.split("?", 1)[0] in ("/health", "/"):
                self._send(200, {"ok": True, "bound": "local-demo", "forwards": False})
                return
            if self.path.split("?", 1)[0] == "/latest":
                latest = out_dir / LATEST_NAME
                if not latest.is_file():
                    self._send(204, {"ok": True, "empty": True})
                    return
                text = latest.read_text(encoding="utf-8")
                payload = text.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                # One-shot: remove after a successful read so the EA does not loop.
                try:
                    latest.unlink()
                except OSError:
                    pass
                return
            self._send(404, {"ok": False, "error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path not in ("/", "/signal", "/webhook"):
                self._send(404, {"ok": False, "error": "not found"})
                return
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0 or length > 16_384:
                self._send(400, {"ok": False, "error": "invalid content length"})
                return
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send(400, {"ok": False, "error": "body must be JSON"})
                return
            if not isinstance(data, dict):
                self._send(400, {"ok": False, "error": "JSON object required"})
                return
            if not data.get("action"):
                self._send(400, {"ok": False, "error": "missing action"})
                return
            if expected_secret and str(data.get("secret", "")) != expected_secret:
                self._send(403, {"ok": False, "error": "secret mismatch"})
                return

            out_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            dest = out_dir / f"signal_{stamp}.json"
            text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
            dest.write_text(text, encoding="utf-8")
            latest = out_dir / LATEST_NAME
            tmp = out_dir / f".{LATEST_NAME}.tmp"
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(latest)
            self._send(200, {"ok": True, "file": dest.name})

        def log_message(self, fmt: str, *args) -> None:
            sys.stderr.write("%s - %s\n" % (self.log_date_time_string(), fmt % args))

    return Handler


def main() -> int:
    args = parse_args()
    host = args.host.strip() or DEFAULT_HOST
    if host not in ("127.0.0.1", "localhost", "::1"):
        print(
            "Refusing to bind to %s. This demo only listens on 127.0.0.1 / localhost / ::1 "
            "so it cannot be reached from the internet." % host,
            file=sys.stderr,
        )
        return 2
    # Normalise aliases to the IPv4 loopback unless the user asked for IPv6.
    if host == "localhost":
        host = "127.0.0.1"
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((host, args.port), make_handler(out_dir, args.expected_secret))
    print("Local webhook receiver on http://%s:%s" % (host, args.port))
    print("Writing files to %s" % out_dir)
    print("This process does not forward requests to any remote server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
