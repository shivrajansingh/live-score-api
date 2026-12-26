import json
from datetime import date

import pytest

SAMPLE_DATE = "2026-01-15"


def test_home_metadata(client):
    response = client.get("/")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["name"] == "Live Score API"
    assert payload["mode"] == "demo"
    assert payload["demoData"] is True
    assert payload["endpoints"]["event"] == "/api/v1/events/{eventId}"
    assert payload["endpoints"]["legacy"] == "/events"


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload == {
        "status": "ok",
        "name": "Live Score API",
        "version": "1.0.0",
        "mode": "demo",
    }


def test_security_headers(client):
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"


def test_sports(client):
    response = client.get("/api/v1/sports")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["source"] == "demo"
    slugs = [sport["slug"] for sport in payload["sports"]]
    assert slugs == ["football", "basketball"]
    assert payload["sports"][0]["eventCount"] == 4


def test_scheduled_events_with_date(client):
    response = client.get(f"/api/v1/scheduled-events/football/{SAMPLE_DATE}")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["source"] == "demo"
    assert payload["date"] == SAMPLE_DATE
    assert payload["sport"]["slug"] == "football"
    events = payload["events"]
    assert [event["id"] for event in events] == [1001, 1002, 1003, 1004]
    finished = events[0]
    assert finished["homeTeam"]["name"] == "Northbridge FC"
    assert finished["awayTeam"]["countryName"] == "Exampleland"
    assert finished["homeScore"] == 2
    assert finished["awayScore"] == 1
    assert finished["status"] == "Ended"
    assert finished["tournament"]["name"] == "Example Premier League"
    assert finished["startTime"] == f"{SAMPLE_DATE}T14:00:00Z"
    assert finished["startTimestamp"] == 1768485600
    live = events[2]
    assert live["time"] == {"minute": 34}
    postponed = events[3]
    assert "statusReason" in postponed


def test_scheduled_events_query_route_defaults_to_today(client):
    response = client.get("/api/v1/sports/football/events")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["date"] == date.today().isoformat()
    assert len(payload["events"]) == 4


def test_scheduled_events_query_route_with_date_and_numeric_sport_id(client):
    response = client.get(f"/api/v1/sports/2/events?date={SAMPLE_DATE}")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["sport"]["slug"] == "basketball"
    assert [event["id"] for event in payload["events"]] == [2001, 2002]


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/scheduled-events/football/2026-13-40",
        "/api/v1/scheduled-events/football/15-01-2026",
        "/api/v1/scheduled-events/football/2026-02-30",
        f"/api/v1/sports/football/events?date={SAMPLE_DATE}-extra",
    ],
)
def test_scheduled_events_rejects_bad_dates(client, path):
    response = client.get(path)
    assert response.status_code == 400
    assert response.get_json()["error"]["type"] == "bad_request"


@pytest.mark.parametrize(
    "sport",
    ["football!", "a" * 33, "%2e%2e"],
)
def test_scheduled_events_rejects_bad_sport(client, sport):
    response = client.get(f"/api/v1/scheduled-events/{sport}/{SAMPLE_DATE}")
    assert response.status_code == 400


def test_scheduled_events_unknown_sport(client):
    response = client.get(f"/api/v1/scheduled-events/cricket/{SAMPLE_DATE}")
    assert response.status_code == 404
    payload = response.get_json()
    assert payload["error"]["code"] == 404
    assert "football" in payload["error"]["message"]


def test_event_details(client):
    response = client.get("/api/v1/events/1001")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["source"] == "demo"
    event = payload["event"]
    assert event["id"] == 1001
    assert event["sport"]["slug"] == "football"
    assert event["status"] == {"code": 100, "type": "finished", "description": "Ended"}
    assert event["homeTeam"]["name"] == "Northbridge FC"
    assert event["awayTeam"]["name"] == "Riverside United"
    assert event["homeScore"] == 2
    assert event["awayScore"] == 1
    assert event["venue"] == {"name": "Example Arena", "city": "Sample City"}
    assert event["tournament"]["category"]["name"] == "Exampleland"
    assert event["startTime"].endswith("14:00:00Z")


def test_event_details_accepts_upstream_style_id(client):
    response = client.get("/api/v1/events/evt-42_x")
    assert response.status_code == 404


@pytest.mark.parametrize("event_id", ["9999", "abc", "0"])
def test_event_details_unknown(client, event_id):
    response = client.get(f"/api/v1/events/{event_id}")
    assert response.status_code == 404
    assert response.get_json()["error"]["type"] == "not_found"


def test_event_details_invalid_id(client):
    response = client.get("/api/v1/events/bad.id")
    assert response.status_code == 400
    response = client.get(f"/api/v1/events/{'a' * 33}")
    assert response.status_code == 400


@pytest.mark.parametrize(
    ("resource", "key"),
    [
        ("incidents", "incidents"),
        ("lineups", "home"),
        ("statistics", "statistics"),
        ("h2h", "events"),
        ("best-players", "bestPlayers"),
        ("pregame-form", "home"),
        ("managers", "home"),
        ("highlights", "highlights"),
        ("meta", "venue"),
    ],
)
def test_event_subresources(client, resource, key):
    response = client.get(f"/api/v1/events/1001/{resource}")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["source"] == "demo"
    assert payload["eventId"] == 1001
    assert key in payload


def test_incidents_and_highlights(client):
    incidents = client.get("/api/v1/events/1001/incidents").get_json()["incidents"]
    assert len(incidents) == 4
    assert incidents[0]["type"] == "goal"
    assert incidents[0]["player"] == "Jordan Lee"
    highlights = client.get("/api/v1/events/1001/highlights").get_json()["highlights"]
    assert len(highlights) == 3
    assert all(item["url"] is None for item in highlights)


def test_lineups_and_statistics_for_upcoming_event(client):
    lineups = client.get("/api/v1/events/1002/lineups").get_json()
    assert lineups["confirmed"] is False
    assert lineups["home"]["starters"] == []
    assert lineups["home"]["formation"]
    assert lineups["home"]["coach"]
    statistics = client.get("/api/v1/events/1002/statistics").get_json()
    assert statistics["statistics"] == []
    best = client.get("/api/v1/events/1002/best-players").get_json()
    assert best["bestPlayers"] == {"home": [], "away": []}


def test_lineups_and_statistics_for_finished_event(client):
    lineups = client.get("/api/v1/events/1001/lineups").get_json()
    assert lineups["confirmed"] is True
    assert len(lineups["home"]["starters"]) == 11
    assert len(lineups["away"]["substitutes"]) == 5
    statistics = client.get("/api/v1/events/1001/statistics").get_json()["statistics"]
    assert statistics[0]["groups"][0]["statisticsItems"][0]["name"] == "Ball possession"
    best = client.get("/api/v1/events/2002/best-players").get_json()["bestPlayers"]
    assert len(best["home"]) == 3
    assert best["home"][0]["rating"] >= best["home"][-1]["rating"]


def test_h2h_form_meta(client):
    h2h = client.get("/api/v1/events/1001/h2h").get_json()
    duel = h2h["teamDuel"]
    assert duel["homeWins"] + duel["draws"] + duel["awayWins"] == 4
    assert len(h2h["events"]) == 4
    form = client.get("/api/v1/events/1001/pregame-form").get_json()
    assert len(form["home"]) == 5
    assert {item["result"] for item in form["home"]} <= {"W", "D", "L"}
    managers = client.get("/api/v1/events/1001/managers").get_json()
    assert managers["home"]["name"] and managers["away"]["name"]
    meta = client.get("/api/v1/events/1001/meta").get_json()
    assert meta["dataSource"] == "bundled-demo-fixtures"
    assert isinstance(meta["attendance"], int)
    upcoming_meta = client.get("/api/v1/events/1002/meta").get_json()
    assert upcoming_meta["attendance"] is None


def test_full_event(client):
    response = client.get("/api/v1/events/1003/full")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["eventId"] == "1003"
    assert payload["mode"] == "demo"
    for key in (
        "details",
        "incidents",
        "lineups",
        "statistics",
        "headToHead",
        "bestPlayers",
        "pregameForm",
        "managers",
        "highlights",
        "meta",
    ):
        assert key in payload
    assert payload["details"]["event"]["id"] == 1003


def test_full_unknown_event(client):
    response = client.get("/api/v1/events/7777/full")
    assert response.status_code == 404
    assert response.get_json()["error"]["type"] == "not_found"


def test_unknown_resource_and_removed_proxy_are_404(client):
    for path in (
        "/api/v1/events/1001/unknown",
        "/api/v1/sport/football",
        "/proxy/sport/football",
        "/database/sport/football",
        "/events/legacy-path-that-does-not-exist",
    ):
        response = client.get(path)
        assert response.status_code == 404, path
        assert response.get_json()["error"]["type"] == "not_found"


def test_method_not_allowed_returns_json(client):
    response = client.post("/api/v1/sports")
    assert response.status_code == 405
    payload = response.get_json()
    assert payload["error"]["code"] == 405
    assert payload["error"]["type"] == "method_not_allowed"


def test_unexpected_error_returns_json(runner_app):
    application = runner_app(PROPAGATE_EXCEPTIONS=False)

    @application.route("/boom")
    def boom():
        raise RuntimeError("kaboom")

    response = application.test_client().get("/boom")
    assert response.status_code == 500
    payload = response.get_json()
    assert payload["error"]["type"] == "internal_error"
    assert "kaboom" not in response.get_data(as_text=True)


def test_cors_default_allows_any_origin(client):
    response = client.get("/api/v1/sports", headers={"Origin": "https://any.example.com"})
    assert response.headers["Access-Control-Allow-Origin"] == "*"


def test_cors_restricted_origins(runner_app):
    application = runner_app(
        CORS_ALLOWED_ORIGINS="https://app.example.com, https://demo.example.org/"
    )
    client = application.test_client()
    allowed = client.get("/api/v1/sports", headers={"Origin": "https://app.example.com"})
    assert allowed.headers["Access-Control-Allow-Origin"] == "https://app.example.com"
    assert "Origin" in allowed.headers["Vary"]
    blocked = client.get("/api/v1/sports", headers={"Origin": "https://evil.example.net"})
    assert "Access-Control-Allow-Origin" not in blocked.headers
    preflight = client.options(
        "/api/v1/sports",
        headers={
            "Origin": "https://demo.example.org",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight.status_code in (200, 204)
    assert preflight.headers["Access-Control-Allow-Origin"] == "https://demo.example.org"
    assert "GET" in preflight.headers["Access-Control-Allow-Methods"]


@pytest.mark.parametrize(
    ("legacy_path", "canonical_path"),
    [
        ("/events/details/1001", "/api/v1/events/1001"),
        ("/events/incidents/1001", "/api/v1/events/1001/incidents"),
        ("/events/meta/1001", "/api/v1/events/1001/meta"),
        ("/events/best-players/1001", "/api/v1/events/1001/best-players"),
        ("/events/pregame-form/1001", "/api/v1/events/1001/pregame-form"),
        ("/events/h2h/1001", "/api/v1/events/1001/h2h"),
        ("/events/managers/1001", "/api/v1/events/1001/managers"),
        ("/events/highlights/1001", "/api/v1/events/1001/highlights"),
        ("/events/statistics/1001", "/api/v1/events/1001/statistics"),
        ("/events/lineups/1001", "/api/v1/events/1001/lineups"),
        ("/events/full-details/1001", "/api/v1/events/1001/full"),
        ("/events/article/1001", "/api/v1/events/1001/article"),
        (
            f"/events/scheduled-events/football/{SAMPLE_DATE}",
            f"/api/v1/scheduled-events/football/{SAMPLE_DATE}",
        ),
        ("/events/", "/api/v1/sports"),
    ],
)
def test_legacy_routes_match_canonical(client, legacy_path, canonical_path):
    legacy = client.get(legacy_path)
    canonical = client.get(canonical_path)
    assert legacy.status_code == 200, legacy_path
    assert legacy.get_json() == canonical.get_json()


def test_demo_data_is_deterministic_across_calls(client):
    first = client.get(f"/api/v1/scheduled-events/football/{SAMPLE_DATE}").get_json()
    second = client.get(f"/api/v1/scheduled-events/football/{SAMPLE_DATE}").get_json()
    assert first == second
    assert json.dumps(first) == json.dumps(second)
