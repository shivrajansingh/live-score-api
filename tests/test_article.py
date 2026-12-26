from article import build_article


def test_article_for_finished_match(client):
    response = client.get("/api/v1/events/1001/article")
    assert response.status_code == 200
    article = response.get_json()
    assert article["eventId"] == "1001"
    assert article["generatedBy"] == "template"
    assert article["format"] == "html"
    assert article["title"] == "Northbridge FC 2-1 Riverside United: Match Report"
    content = article["content"]
    assert content.startswith("<h1>Northbridge FC 2-1 Riverside United: Match Report</h1>")
    for fragment in (
        "Match overview",
        "Key incidents",
        "Line-ups",
        "Managers",
        "Head-to-head",
        "Jordan Lee",
        "Example Arena, Sample City",
        "bundled demo data",
        "not editorial coverage",
        "12&#x27;",
        "Home (",
        "Away (",
    ):
        assert fragment in content, fragment
    assert "Home(" not in content
    assert article["wordCount"] > 120


def test_article_for_upcoming_event(client):
    article = client.get("/api/v1/events/1002/article").get_json()
    assert article["title"] == "Lakeside Athletic vs Hillcrest Rovers: Match Preview"
    assert "host" in article["content"]
    assert "Key incidents" not in article["content"]
    assert "Kick-off" in article["content"]
    assert "Hillcrest Rovers in round 12." in article["content"]


def test_article_for_live_event(client):
    article = client.get("/api/v1/events/1003/article").get_json()
    assert article["title"] == "Riverside United 1-0 Lakeside Athletic: Live Match Update"
    assert "Riverside United lead Lakeside Athletic 1-0" in article["content"]
    assert "Riverside United lead Riverside United" not in article["content"]


def test_article_for_postponed_event(client):
    article = client.get("/api/v1/events/1004/article").get_json()
    assert article["title"] == "Hillcrest Rovers vs Northbridge FC: Match Postponed"
    assert "has been postponed" in article["content"]
    assert "waterlogged pitch" in article["content"]


def test_article_for_basketball_event(client):
    article = client.get("/api/v1/events/2001/article").get_json()
    assert article["title"] == "Harbor City Hawks 58-54 Meadowbrook Bears: Live Match Update"
    assert "three-pointer" in article["content"]
    assert "dunk" in article["content"]


def test_article_identifies_correct_winner_for_large_scores(client):
    article = client.get("/api/v1/events/2002/article").get_json()
    assert article["title"] == "Summit Peak 101-97 Valley Vipers: Match Report"
    assert "Summit Peak defeated Valley Vipers 101-97" in article["content"]
    assert "Valley Vipers defeated" not in article["content"]


def test_article_compares_numeric_string_scores():
    details = {
        "event": {
            "homeTeam": {"name": "Home"},
            "awayTeam": {"name": "Away"},
            "homeScore": "9",
            "awayScore": "101",
            "status": {"type": "finished", "description": "Ended"},
        }
    }
    article = build_article(details, {})
    assert "Away defeated Home 101-9" in article["content"]


def test_article_escapes_untrusted_content():
    details = {
        "event": {
            "id": 1,
            "status": {"type": "finished", "description": "<b>Ended</b>"},
            "homeTeam": {"name": "<script>alert(1)</script>"},
            "awayTeam": {"name": "Away & Co"},
            "homeScore": 3,
            "awayScore": 0,
            "tournament": {"name": "<img src=x onerror=alert(2)>", "category": {"name": "Cat"}},
            "venue": {"name": "<i>Ground</i>", "city": "City"},
            "startTime": "2026-01-15T14:00:00Z",
            "roundInfo": {"round": 1},
        }
    }
    extras = {
        "incidents": {
            "incidents": [{"type": "goal", "minute": 5, "description": "<script>alert(3)</script>"}]
        },
        "lineups": {
            "confirmed": True,
            "home": {"formation": "4-4-2", "starters": [{"name": "<svg onload=alert(4)>"}]},
        },
        "managers": {"home": {"name": "<b>Boss</b>"}},
        "h2h": {
            "teamDuel": {"homeWins": 1, "draws": 0, "awayWins": 0},
            "events": [
                {
                    "homeTeam": {"name": "<u>Host</u>"},
                    "awayTeam": {"name": "Guest"},
                    "homeScore": 1,
                    "awayScore": 0,
                    "date": "2025-01-01",
                }
            ],
        },
    }
    article = build_article(details, extras, event_id="1", mode="upstream")
    content = article["content"]
    assert "<script>" not in content
    assert "<img" not in content
    assert "<svg" not in content
    assert "<b>Boss</b>" not in content
    assert "<u>Host</u>" not in content
    assert "&lt;script&gt;alert(3)&lt;/script&gt;" in content
    assert "&lt;img src=x onerror=alert(2)&gt;" in content
    assert "upstream match data" in content
    assert article["title"] == "<script>alert(1)</script> 3-0 Away & Co: Match Report"


def test_article_tolerates_missing_data():
    article = build_article({}, None)
    assert article["title"] == "Home Team vs Away Team: Match Preview"
    assert article["generatedBy"] == "template"
    assert article["format"] == "html"
    assert article["wordCount"] > 0


def test_legacy_article_route(client):
    legacy = client.get("/events/article/1001")
    canonical = client.get("/api/v1/events/1001/article")
    assert legacy.status_code == 200
    assert legacy.get_json() == canonical.get_json()
