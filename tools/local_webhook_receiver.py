#!/usr/bin/env python3
"""Local-only helper: accept a JSON POST and write it to a file.

This script is a teaching aid for LocalWebhookReceiverEA.mq5.
It binds to 127.0.0.1 by default, never forwards the payload, and
must not be pointed at SynxBridge or any other remote trading API.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import socket
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LATEST_NAME = "latest.json"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_BODY_BYTES = 16_384
ALLOWED_BIND_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
ALLOWED_ACTIONS = frozenset(
    {
        "buy",
        "sell",
        "close_buy",
        "close_sell",
        "close_all",
        "reverse_buy",
        "reverse_sell",
    }
)
POST_PATHS = frozenset({"/", "/signal", "/webhook"})


class AlertError(Exception):
    """A rejected alert payload, with an HTTP status and a public message."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def resolve_bind_host(host: str) -> str:
    """Return a loopback address, or raise ValueError for any other host."""
    cleaned = (host or "").strip() or DEFAULT_HOST
    if cleaned not in ALLOWED_BIND_HOSTS:
        raise ValueError(
            f"Refusing to bind to {cleaned}. This demo only listens on "
            "127.0.0.1 / localhost / ::1 so it cannot be reached from the internet."
        )
    if cleaned == "localhost":
        return "127.0.0.1"
    return cleaned


def parse_content_length(value: str | None, max_body_bytes: int = MAX_BODY_BYTES) -> int:
    try:
        length = int(value or "0")
    except (TypeError, ValueError) as exc:
        raise AlertError(400, "invalid content length") from exc
    if length <= 0 or length > max_body_bytes:
        raise AlertError(400, "invalid content length")
    return length


def parse_alert_payload(raw: bytes, expected_secret: str = "") -> dict:
    """Parse and validate a flat alert JSON object.

    The returned dict has a normalised lowercase ``action``. The secret is
    never included in exception messages.
    """
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AlertError(400, "body must be JSON") from exc
    if not isinstance(data, dict):
        raise AlertError(400, "JSON object required")

    action = str(data.get("action") or "").strip().lower()
    if not action:
        raise AlertError(400, "missing action")
    if action not in ALLOWED_ACTIONS:
        raise AlertError(400, "unknown action")
    data["action"] = action

    secret = data.get("secret")
    if not isinstance(secret, str) or secret == "":
        raise AlertError(400, "missing secret")
    if expected_secret and not hmac.compare_digest(secret, expected_secret):
        raise AlertError(403, "secret mismatch")
    return data


def write_signal_files(out_dir: Path, data: dict) -> str:
    """Write a timestamped copy and atomically update latest.json. Return the file name."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = out_dir / f"signal_{stamp}.json"
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    dest.write_text(text, encoding="utf-8")
    latest = out_dir / LATEST_NAME
    tmp = out_dir / f".{LATEST_NAME}.tmp"
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(latest)
    return dest.name


class LoopbackHTTPServer(ThreadingHTTPServer):
    """Threading HTTP server that can bind IPv4 or IPv6 loopback."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, host: str, port: int, handler: type[BaseHTTPRequestHandler]) -> None:
        if host == "::1":
            self.address_family = socket.AF_INET6
        else:
            self.address_family = socket.AF_INET
        super().__init__((host, port), handler)


def make_handler(
    out_dir: Path,
    expected_secret: str,
    max_body_bytes: int = MAX_BODY_BYTES,
) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: dict | None = None) -> None:
            payload = b"" if body is None else json.dumps(body).encode("utf-8")
            self.send_response(code)
            if body is not None:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if payload:
                self.wfile.write(payload)

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path in ("/health", "/"):
                self._send(200, {"ok": True, "bound": "local-demo", "forwards": False})
                return
            if path == "/latest":
                latest = out_dir / LATEST_NAME
                if not latest.is_file():
                    # 204 must not include a body.
                    self._send(204, None)
                    return
                text = latest.read_text(encoding="utf-8")
                payload = text.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                try:
                    latest.unlink()
                except OSError:
                    pass
                return
            self._send(404, {"ok": False, "error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path not in POST_PATHS:
                self._send(404, {"ok": False, "error": "not found"})
                return
            try:
                length = parse_content_length(
                    self.headers.get("Content-Length"),
                    max_body_bytes=max_body_bytes,
                )
                raw = self.rfile.read(length)
                data = parse_alert_payload(raw, expected_secret)
                name = write_signal_files(out_dir, data)
            except AlertError as exc:
                self._send(exc.status, {"ok": False, "error": exc.message})
                return
            self._send(200, {"ok": True, "file": name})

        def log_message(self, fmt: str, *args) -> None:
            # Log only the already-redacted format from log_request
            # (request line + status). Never log headers or bodies.
            sys.stderr.write(f"{self.log_date_time_string()} - {fmt % args}\n")

    return Handler


def make_server(
    host: str,
    port: int,
    out_dir: Path,
    expected_secret: str = "",
    max_body_bytes: int = MAX_BODY_BYTES,
) -> LoopbackHTTPServer:
    bind_host = resolve_bind_host(host)
    handler = make_handler(out_dir, expected_secret, max_body_bytes=max_body_bytes)
    return LoopbackHTTPServer(bind_host, port, handler)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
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
        default=os.environ.get("LOCAL_WEBHOOK_SECRET", ""),
        help="If set, or LOCAL_WEBHOOK_SECRET is set, reject a JSON secret that does not match",
    )
    parser.add_argument(
        "--max-body-bytes",
        type=int,
        default=MAX_BODY_BYTES,
        help=f"Maximum POST body size in bytes (default: {MAX_BODY_BYTES})",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        host = resolve_bind_host(args.host)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.max_body_bytes <= 0:
        print("max-body-bytes must be positive", file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    server = make_server(
        host,
        args.port,
        out_dir,
        expected_secret=args.expected_secret,
        max_body_bytes=args.max_body_bytes,
    )
    bound_host, bound_port = server.server_address[:2]
    print(f"Local webhook receiver on http://{bound_host}:{bound_port}")
    print(f"Writing files to {out_dir}")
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
