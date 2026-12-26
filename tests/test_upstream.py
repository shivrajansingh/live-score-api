import json

import pytest
import requests

import data_source
from app import load_config
from data_source import DataSource, normalize_upstream_url
from tests.conftest import build_app

BASE = "https://upstream.example.com/api/v1"


class FakeResponse:
    def __init__(self, status_code=200, payload=None, raw_body=None, chunks=None):
        self.status_code = status_code
        self._chunks = chunks
        if raw_body is not None:
            self._body = raw_body
        elif chunks is not None:
            self._body = None
        else:
            self._body = json.dumps({} if payload is None else payload).encode("utf-8")

    def iter_content(self, chunk_size=1):
        if self._chunks is not None:
            yield from self._chunks
        else:
            yield self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def install_upstream(monkeypatch, handler):
    calls = []

    def fake_get(url, **kwargs):
        calls.append({"url": url, **kwargs})
        result = handler(url)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(data_source.requests, "get", fake_get)
    return calls


def upstream_app(**overrides):
    config = {
        "UPSTREAM_URL": BASE,
        "UPSTREAM_TOKEN": "unit-test-token",
        "UPSTREAM_TIMEOUT": 3.5,
    }
    config.update(overrides)
    return build_app(**config)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", ""),
        ("   ", ""),
        ("https://api.example.com/v1/", "https://api.example.com/v1"),
        ("http://127.0.0.1:9000", "http://127.0.0.1:9000"),
    ],
)
def test_normalize_upstream_url_accepts_plain_base_urls(raw, expected):
    assert normalize_upstream_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "ftp://api.example.com",
        "https://api.example.com/?token=abc",
        "https://api.example.com/#fragment",
        "api.example.com",
        "javascript:alert(1)",
    ],
)
def test_normalize_upstream_url_rejects_unsafe_values(raw):
    with pytest.raises(ValueError):
        normalize_upstream_url(raw)


def test_normalize_upstream_url_rejects_embedded_credentials():
    host = "api.example.com"
    credentials = "user" + ":" + "placeholder"
    with pytest.raises(ValueError):
        normalize_upstream_url("https://" + credentials + "@" + host)
    with pytest.raises(ValueError):
        normalize_upstream_url("https://" + "user" + "@" + host)


def test_load_config_defaults():
    assert load_config({}) == {
        "UPSTREAM_URL": "",
        "UPSTREAM_TOKEN": "",
        "UPSTREAM_TIMEOUT": 8.0,
        "CORS_ALLOWED_ORIGINS": ["*"],
        "DEBUG": False,
        "HOST": "0.0.0.0",
        "PORT": 5000,
    }


def test_load_config_reads_values():
    config = load_config(
        {
            "LIVE_SCORE_UPSTREAM_URL": "https://api.example.com/v1/",
            "LIVE_SCORE_UPSTREAM_TOKEN": "placeholder",
            "LIVE_SCORE_UPSTREAM_TIMEOUT": "4.5",
            "CORS_ALLOWED_ORIGINS": "https://a.example.com, https://b.example.com/",
            "FLASK_DEBUG": "true",
            "HOST": "127.0.0.1",
            "PORT": "8080",
        }
    )
    assert config == {
        "UPSTREAM_URL": "https://api.example.com/v1",
        "UPSTREAM_TOKEN": "placeholder",
        "UPSTREAM_TIMEOUT": 4.5,
        "CORS_ALLOWED_ORIGINS": ["https://a.example.com", "https://b.example.com"],
        "DEBUG": True,
        "HOST": "127.0.0.1",
        "PORT": 8080,
    }


@pytest.mark.parametrize(
    "env",
    [
        {"LIVE_SCORE_UPSTREAM_TIMEOUT": "soon"},
        {"LIVE_SCORE_UPSTREAM_TIMEOUT": "0"},
        {"LIVE_SCORE_UPSTREAM_TIMEOUT": "-1"},
        {"PORT": "eighty"},
        {"PORT": "70000"},
        {"LIVE_SCORE_UPSTREAM_URL": "ftp://api.example.com"},
    ],
)
def test_load_config_rejects_invalid_values(env):
    with pytest.raises(ValueError):
        load_config(env)


def test_data_source_defaults_to_demo_and_ignores_token():
    source = DataSource(upstream_token="unused-token")
    assert source.mode == "demo"
    assert source.sports()["source"] == "demo"
    assert DataSource("https://api.example.com/v1").mode == "upstream"


def test_upstream_passthrough_and_auth_header(monkeypatch):
    calls = install_upstream(
        monkeypatch, lambda url: FakeResponse(payload={"sports": [{"slug": "football"}]})
    )
    client = upstream_app().test_client()

    home = client.get("/").get_json()
    assert home["mode"] == "upstream"
    assert home["demoData"] is False

    response = client.get("/api/v1/sports")
    assert response.status_code == 200
    assert response.get_json() == {"sports": [{"slug": "football"}]}
    assert len(calls) == 1
    call = calls[0]
    assert call["url"] == f"{BASE}/sports"
    assert call["headers"]["Authorization"] == "Bearer unit-test-token"
    assert call["headers"]["Accept"] == "application/json"
    assert call["timeout"] == 3.5
    assert call["stream"] is True
    assert call["allow_redirects"] is False


def test_upstream_without_token_sends_no_authorization_header(monkeypatch):
    calls = install_upstream(monkeypatch, lambda url: FakeResponse(payload={"sports": []}))
    client = upstream_app(UPSTREAM_TOKEN="").test_client()
    assert client.get("/api/v1/sports").status_code == 200
    assert "Authorization" not in calls[0]["headers"]


@pytest.mark.parametrize(
    ("request_path", "upstream_path", "payload"),
    [
        (
            "/api/v1/scheduled-events/football/2026-01-15",
            "/sport/football/scheduled-events/2026-01-15",
            {"events": []},
        ),
        (
            "/api/v1/sports/tennis/events?date=2026-01-15",
            "/sport/tennis/scheduled-events/2026-01-15",
            {"events": [{"id": "evt-1"}]},
        ),
        ("/api/v1/events/evt-42", "/event/evt-42", {"event": {"id": "evt-42"}}),
        (
            "/api/v1/events/evt-42/incidents",
            "/event/evt-42/incidents",
            {"incidents": []},
        ),
        (
            "/api/v1/events/evt-42/best-players",
            "/event/evt-42/best-players",
            {"bestPlayers": {}},
        ),
        (
            "/events/details/evt-42",
            "/event/evt-42",
            {"event": {"id": "evt-42"}},
        ),
    ],
)
def test_upstream_path_mapping(monkeypatch, request_path, upstream_path, payload):
    calls = install_upstream(monkeypatch, lambda url: FakeResponse(payload=payload))
    response = upstream_app().test_client().get(request_path)
    assert response.status_code == 200
    assert response.get_json() == payload
    assert [call["url"] for call in calls] == [BASE + upstream_path]


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/scheduled-events/football/not-a-date",
        "/api/v1/scheduled-events/football!/2026-01-15",
        "/api/v1/sports/football/events?date=2026-99-99",
        "/api/v1/events/bad.id",
        "/api/v1/events/bad.id/incidents",
        "/api/v1/events/" + "a" * 40,
        "/events/scheduled-events/football/2026-02-31",
        "/events/incidents/bad.id",
    ],
)
def test_invalid_input_never_reaches_upstream(monkeypatch, path):
    calls = install_upstream(monkeypatch, lambda url: FakeResponse(payload={}))
    response = upstream_app().test_client().get(path)
    assert response.status_code == 400
    assert response.get_json()["error"]["type"] == "bad_request"
    assert calls == []


@pytest.mark.parametrize(
    ("result", "expected_status", "expected_type"),
    [
        (FakeResponse(status_code=404, payload={"error": "missing"}), 404, "not_found"),
        (FakeResponse(status_code=500, payload={"error": "boom"}), 502, "upstream_error"),
        (FakeResponse(status_code=302, payload={}), 502, "upstream_error"),
        (FakeResponse(status_code=200, raw_body=b"not json"), 502, "upstream_error"),
        (FakeResponse(status_code=200, raw_body=b"\xff\xfe"), 502, "upstream_error"),
        (requests.ConnectionError("refused"), 502, "upstream_error"),
        (requests.Timeout("slow"), 502, "upstream_error"),
        (FakeResponse(chunks=[b"x" * 65536] * 40), 502, "upstream_error"),
    ],
)
def test_upstream_failures_are_mapped_to_safe_errors(
    monkeypatch, result, expected_status, expected_type
):
    install_upstream(monkeypatch, lambda url: result)
    response = upstream_app().test_client().get("/api/v1/events/evt-1")
    assert response.status_code == expected_status
    payload = response.get_json()
    assert payload["error"]["type"] == expected_type
    assert payload["error"]["code"] == expected_status
    text = response.get_data(as_text=True)
    assert "unit-test-token" not in text
    assert "Traceback" not in text


def _full_handler(url):
    if url.endswith("/event/evt-9"):
        return FakeResponse(
            payload={
                "event": {
                    "id": "evt-9",
                    "status": {"type": "finished", "description": "Ended"},
                    "homeTeam": {"name": "Home <b>FC</b>"},
                    "awayTeam": {"name": "Away FC"},
                    "homeScore": 1,
                    "awayScore": 0,
                    "tournament": {"name": "Cup"},
                    "venue": {"name": "Ground"},
                    "startTime": "2026-01-15T14:00:00Z",
                }
            }
        )
    if url.endswith("/event/evt-9/h2h"):
        return FakeResponse(status_code=404)
    if url.endswith("/event/evt-9/incidents"):
        return FakeResponse(
            payload={
                "incidents": [
                    {"type": "goal", "minute": 10, "description": "Goal <script>x</script>"}
                ]
            }
        )
    if url.endswith("/event/evt-9/lineups"):
        return FakeResponse(
            payload={
                "confirmed": True,
                "home": {"formation": "4-4-2", "starters": [{"name": "Jordan Lee"}]},
            }
        )
    if url.endswith("/event/evt-9/managers"):
        return FakeResponse(payload={"home": {"name": "Coach One"}})
    return FakeResponse(payload={"ok": True, "path": url})


def test_upstream_full_aggregation_skips_missing_sections(monkeypatch):
    calls = install_upstream(monkeypatch, _full_handler)
    client = upstream_app().test_client()
    response = client.get("/api/v1/events/evt-9/full")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["eventId"] == "evt-9"
    assert payload["mode"] == "upstream"
    for key in (
        "details",
        "incidents",
        "lineups",
        "statistics",
        "bestPlayers",
        "pregameForm",
        "managers",
        "highlights",
        "meta",
    ):
        assert key in payload, key
    assert "headToHead" not in payload
    assert all(call["url"].startswith(BASE + "/event/evt-9") for call in calls)


def test_upstream_article_escapes_data(monkeypatch):
    install_upstream(monkeypatch, _full_handler)
    response = upstream_app().test_client().get("/api/v1/events/evt-9/article")
    assert response.status_code == 200
    article = response.get_json()
    assert article["title"] == "Home <b>FC</b> 1-0 Away FC: Match Report"
    content = article["content"]
    assert "<b>FC</b>" not in content
    assert "Home &lt;b&gt;FC&lt;/b&gt;" in content
    assert "<script>" not in content
    assert "&lt;script&gt;x&lt;/script&gt;" in content
    assert "upstream match data" in content
    assert article["generatedBy"] == "template"


def test_upstream_full_propagates_server_errors(monkeypatch):
    def handler(url):
        if url.endswith("/event/evt-9"):
            return FakeResponse(payload={"event": {"id": "evt-9"}})
        if url.endswith("/incidents"):
            return FakeResponse(status_code=500)
        return FakeResponse(payload={})

    install_upstream(monkeypatch, handler)
    response = upstream_app().test_client().get("/api/v1/events/evt-9/full")
    assert response.status_code == 502
    assert response.get_json()["error"]["type"] == "upstream_error"
