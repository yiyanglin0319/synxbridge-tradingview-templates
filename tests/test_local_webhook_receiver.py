"""Tests for the local webhook receiver and alert templates."""

from __future__ import annotations

import json
import threading
from http.client import HTTPConnection
from pathlib import Path

import pytest

import local_webhook_receiver as lwr
import validate_templates

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
SCHEMA = ROOT / "schema" / "alert.schema.json"
UNIQUE_SECRET = "unit-test-secret-do-not-use-elsewhere"


@pytest.fixture()
def server(tmp_path: Path):
    httpd = lwr.make_server("127.0.0.1", 0, tmp_path, expected_secret="")
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd, tmp_path
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=2)


@pytest.fixture()
def authed_server(tmp_path: Path):
    httpd = lwr.make_server("127.0.0.1", 0, tmp_path, expected_secret=UNIQUE_SECRET)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd, tmp_path
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=2)


def _request(
    httpd,
    method: str,
    path: str,
    body: bytes | None = None,
    headers: dict | None = None,
) -> tuple[int, bytes]:
    host, port = httpd.server_address[:2]
    conn = HTTPConnection(host, port, timeout=3)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def _post_json(httpd, payload: dict | str | bytes, path: str = "/signal") -> tuple[int, dict | str]:
    if isinstance(payload, dict):
        raw = json.dumps(payload).encode("utf-8")
    elif isinstance(payload, str):
        raw = payload.encode("utf-8")
    else:
        raw = payload
    status, body = _request(
        httpd,
        "POST",
        path,
        body=raw,
        headers={"Content-Type": "application/json", "Content-Length": str(len(raw))},
    )
    if not body:
        return status, ""
    try:
        return status, json.loads(body.decode("utf-8"))
    except json.JSONDecodeError:
        return status, body.decode("utf-8", errors="replace")


def test_parse_valid_buy() -> None:
    raw = json.dumps(
        {
            "secret": UNIQUE_SECRET,
            "symbol": "XAUUSD",
            "action": "BUY",
            "lots": 0.1,
            "sl": 300,
            "tp": 500,
        }
    ).encode()
    data = lwr.parse_alert_payload(raw, expected_secret=UNIQUE_SECRET)
    assert data["action"] == "buy"
    assert data["symbol"] == "XAUUSD"
    assert data["lots"] == 0.1


def test_parse_rejects_bad_json() -> None:
    with pytest.raises(lwr.AlertError) as exc:
        lwr.parse_alert_payload(b"{not-json", expected_secret="")
    assert exc.value.status == 400
    assert "JSON" in exc.value.message


def test_parse_rejects_non_object() -> None:
    with pytest.raises(lwr.AlertError) as exc:
        lwr.parse_alert_payload(b"[1, 2]", expected_secret="")
    assert exc.value.status == 400


def test_parse_rejects_missing_action() -> None:
    with pytest.raises(lwr.AlertError) as exc:
        lwr.parse_alert_payload(b'{"secret": "abcdefgh", "symbol": "XAUUSD"}')
    assert exc.value.status == 400
    assert "action" in exc.value.message


def test_parse_rejects_unknown_action() -> None:
    raw = json.dumps({"secret": UNIQUE_SECRET, "symbol": "XAUUSD", "action": "explode"}).encode()
    with pytest.raises(lwr.AlertError) as exc:
        lwr.parse_alert_payload(raw)
    assert exc.value.status == 400
    assert exc.value.message == "unknown action"


def test_parse_rejects_secret_mismatch() -> None:
    raw = json.dumps({"secret": "wrong-secret-value", "action": "buy", "symbol": "XAUUSD"}).encode()
    with pytest.raises(lwr.AlertError) as exc:
        lwr.parse_alert_payload(raw, expected_secret=UNIQUE_SECRET)
    assert exc.value.status == 403
    assert UNIQUE_SECRET not in str(exc.value)
    assert "wrong-secret-value" not in str(exc.value)


def test_parse_content_length_rejects_too_large() -> None:
    with pytest.raises(lwr.AlertError) as exc:
        lwr.parse_content_length(str(lwr.MAX_BODY_BYTES + 1))
    assert exc.value.status == 400


def test_parse_content_length_rejects_garbage() -> None:
    with pytest.raises(lwr.AlertError) as exc:
        lwr.parse_content_length("not-a-number")
    assert exc.value.status == 400


def test_resolve_bind_host_defaults_and_localhost() -> None:
    assert lwr.resolve_bind_host("127.0.0.1") == "127.0.0.1"
    assert lwr.resolve_bind_host("localhost") == "127.0.0.1"
    assert lwr.resolve_bind_host("::1") == "::1"


def test_resolve_bind_host_refuses_public_interface() -> None:
    with pytest.raises(ValueError, match="Refusing to bind"):
        lwr.resolve_bind_host("0.0.0.0")
    with pytest.raises(ValueError, match="Refusing to bind"):
        lwr.resolve_bind_host("192.168.1.10")


def test_main_refuses_non_loopback(capsys: pytest.CaptureFixture[str]) -> None:
    code = lwr.main(["--host", "0.0.0.0", "--port", "8765"])
    captured = capsys.readouterr()
    assert code == 2
    assert "Refusing to bind" in captured.err


def test_health(server) -> None:
    httpd, _ = server
    status, body = _request(httpd, "GET", "/health")
    assert status == 200
    data = json.loads(body.decode())
    assert data["ok"] is True
    assert data["forwards"] is False


def test_post_buy_writes_file(server) -> None:
    httpd, out_dir = server
    status, data = _post_json(
        httpd,
        {
            "secret": UNIQUE_SECRET,
            "symbol": "XAUUSD",
            "action": "buy",
            "lots": 0.1,
        },
    )
    assert status == 200
    assert data["ok"] is True
    latest = json.loads((out_dir / "latest.json").read_text(encoding="utf-8"))
    assert latest["action"] == "buy"
    assert latest["symbol"] == "XAUUSD"


def test_post_unknown_action_http(server) -> None:
    httpd, _ = server
    status, data = _post_json(
        httpd,
        {"secret": UNIQUE_SECRET, "symbol": "XAUUSD", "action": "liquidate_earth"},
    )
    assert status == 400
    assert data["error"] == "unknown action"


def test_post_bad_json_http(server) -> None:
    httpd, _ = server
    status, data = _post_json(httpd, "{")
    assert status == 400
    assert data["error"] == "body must be JSON"


def test_secret_check_accepts_and_rejects(authed_server) -> None:
    httpd, out_dir = authed_server
    ok_status, ok_data = _post_json(
        httpd,
        {"secret": UNIQUE_SECRET, "symbol": "EURUSD", "action": "sell", "lots": 0.2},
    )
    assert ok_status == 200
    assert ok_data["ok"] is True
    bad_status, bad_data = _post_json(
        httpd,
        {"secret": "another-secret-value", "symbol": "EURUSD", "action": "sell", "lots": 0.2},
    )
    assert bad_status == 403
    assert bad_data["error"] == "secret mismatch"


def test_body_size_limit_http(tmp_path: Path) -> None:
    httpd = lwr.make_server("127.0.0.1", 0, tmp_path, expected_secret="", max_body_bytes=64)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        payload = json.dumps(
            {
                "secret": UNIQUE_SECRET,
                "symbol": "XAUUSD",
                "action": "buy",
                "lots": 0.1,
                "pad": "x" * 200,
            }
        ).encode()
        assert len(payload) > 64
        status, data = _post_json(httpd, payload)
        assert status == 400
        assert data["error"] == "invalid content length"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def test_secret_not_written_to_logs(authed_server, capsys: pytest.CaptureFixture[str]) -> None:
    httpd, _ = authed_server
    _post_json(
        httpd,
        {"secret": UNIQUE_SECRET, "symbol": "XAUUSD", "action": "buy", "lots": 0.1},
    )
    # Force a flush of BaseHTTPRequestHandler logs (they go to stderr).
    captured = capsys.readouterr()
    combined = captured.out + captured.err
    assert UNIQUE_SECRET not in combined


def test_latest_empty_is_204(server) -> None:
    httpd, _ = server
    status, body = _request(httpd, "GET", "/latest")
    assert status == 204
    assert body == b""


def test_latest_is_one_shot(server) -> None:
    httpd, out_dir = server
    _post_json(
        httpd,
        {"secret": UNIQUE_SECRET, "symbol": "XAUUSD", "action": "close_all"},
    )
    status, body = _request(httpd, "GET", "/latest")
    assert status == 200
    data = json.loads(body.decode())
    assert data["action"] == "close_all"
    assert not (out_dir / "latest.json").exists()
    status2, body2 = _request(httpd, "GET", "/latest")
    assert status2 == 204
    assert body2 == b""


def test_unknown_path(server) -> None:
    httpd, _ = server
    status, data = _post_json(
        httpd, {"secret": UNIQUE_SECRET, "action": "buy", "symbol": "X", "lots": 0.1}, path="/admin"
    )
    assert status == 404


def test_all_bundled_templates_validate() -> None:
    code = validate_templates.main(["--schema", str(SCHEMA), "--templates", str(TEMPLATES)])
    assert code == 0
    files = list(TEMPLATES.glob("*.json"))
    assert len(files) == 7


def test_all_bundled_templates_post(server) -> None:
    httpd, _ = server
    files = sorted(TEMPLATES.glob("*.json"))
    assert len(files) == 7
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        status, data = _post_json(httpd, payload)
        assert status == 200, f"{path.name} failed: {data}"


def test_schema_rejects_unknown_action(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text(
        json.dumps({"secret": "abcdefgh", "symbol": "XAUUSD", "action": "explode", "lots": 0.1}),
        encoding="utf-8",
    )
    code = validate_templates.main(["--schema", str(SCHEMA), "--templates", str(tmp_path)])
    assert code == 1
