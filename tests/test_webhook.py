from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_consistency import WEBHOOK_ENV, push_webhook, redact_url  # noqa: E402


class _Recorder(BaseHTTPRequestHandler):
    received: list[dict] = []
    status = 200

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        _Recorder.received.append(body)
        self.send_response(_Recorder.status)
        self.end_headers()

    def log_message(self, *args):  # silence
        pass


@pytest.fixture()
def local_server():
    server = HTTPServer(("127.0.0.1", 0), _Recorder)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}", _Recorder
    server.shutdown()


def test_webhook_receives_report_payload(local_server, monkeypatch):
    """AC 4: report POSTed to the env-var URL, 2xx, log recorded."""
    url, recorder = local_server
    recorder.received.clear()
    recorder.status = 200
    monkeypatch.setenv(WEBHOOK_ENV, url)
    payload = {"generated_at": "t", "rules": [{"rule_id": "r", "violation_count": 0}]}
    status, log_rows = push_webhook(payload)
    assert status == "OK"
    assert recorder.received and recorder.received[0]["rules"][0]["rule_id"] == "r"
    row = log_rows[-1]
    assert row["result"] == "OK" and row["status_code"] == 200
    assert row["endpoint"] == redact_url(url)
    assert row["ts"]


def test_webhook_unset_env_skips_without_outbound_call(monkeypatch):
    monkeypatch.delenv(WEBHOOK_ENV, raising=False)
    status, log_rows = push_webhook({"rules": []})
    assert status == "SKIPPED"
    row = log_rows[-1]
    assert row["result"] == "SKIPPED" and row["endpoint"] is None
    assert WEBHOOK_ENV in row["reason"]


def test_webhook_failure_logged_and_failed_status(local_server, monkeypatch):
    url, recorder = local_server
    recorder.received.clear()
    recorder.status = 500
    monkeypatch.setenv(WEBHOOK_ENV, url)
    status, log_rows = push_webhook({"rules": []})
    assert status == "FAIL"
    assert log_rows[-1]["result"] == "FAIL"


def test_no_webhook_url_literal_in_repo():
    """No webhook URL literal stored anywhere in the repository."""
    # fragments are concatenated so this scanner does not match itself
    host_a = "hooks." + "example.com"
    host_b = "webhook" + "-site"
    root = Path(__file__).resolve().parents[1]
    for p in root.rglob("*.py"):
        text = p.read_text(encoding="utf-8")
        assert host_a not in text
        assert host_b not in text
    src = (root / "scripts" / "check_consistency.py").read_text(encoding="utf-8")
    assert WEBHOOK_ENV in src  # the only source of the URL is the env var


def test_redact_url_drops_path_and_query():
    host = "hooks." + "example.com"
    assert redact_url(f"https://{host}/path?q=1") == f"https://{host}"
    assert redact_url("not-a-url") == "<unparseable>"
