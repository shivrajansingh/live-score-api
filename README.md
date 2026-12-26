# Live Score API

A lightweight, self-contained REST API for live sports scores, match details and match recaps. It is built with Flask, runs with zero configuration on bundled fictional demo data, and can be pointed at any upstream JSON data source that implements the documented contract.

No API keys, databases or external services are required to run or deploy it.

## Overview

Live Score API exposes clean, predictable JSON endpoints for sports, scheduled fixtures, event details, incidents, line-ups, statistics, head-to-head records, player ratings, pre-game form, managers, highlights, metadata and template-based match recaps. It is designed as a small reference implementation and demo project that can run locally, behind Gunicorn, or as a single serverless function on Vercel.

Two data modes are supported:

| Mode | When it is active | Behaviour |
| --- | --- | --- |
| `demo` | Default (`LIVE_SCORE_UPSTREAM_URL` is empty) | Serves the bundled fictional fixtures from `demo_data.py`. No network calls are made. |
| `upstream` | `LIVE_SCORE_UPSTREAM_URL` is set | Forwards requests to that fixed upstream base URL, with strict input validation and a hard-coded path allow-list. |

## Features

- Clean versioned API under `/api/v1`, plus legacy `/events/...` aliases.
- Bundled demo fixtures: two sports, eight fictional teams and six events covering finished, live, upcoming and postponed matches.
- Configurable upstream mode with no open proxy: callers can never supply a URL or host.
- Strict validation for sport slugs, calendar dates and event IDs before any lookup or upstream call.
- Safe upstream client: fixed base URL, no redirects, 2 MB response cap, request timeout, optional bearer token sent only to the upstream host.
- Template-based match recap generator (`/article`) that works locally and escapes all external text.
- Consistent JSON payloads and JSON error responses for 400, 404, 405, 500 and 502.
- Configurable CORS allow-list, security headers, debug mode off by default.
- Vercel-ready: `app.py` exposes the WSGI `app`, with no required secrets.
- Automated test suite (112 tests) and Ruff lint/format configuration.

## Tech stack

- Python 3.9+ (developed and verified on Python 3.12)
- Flask 3.x
- Requests 2.x
- Gunicorn 22–25 for production WSGI serving on Linux
- pytest and Ruff for tests and linting
- Vercel Python runtime for optional serverless hosting

## Project structure

```text
live-score-api/
├── app.py                 # Flask app factory, config loading, metadata, health, error handlers
├── events.py              # API blueprint (/api/v1) and legacy aliases (/events)
├── data_source.py         # Demo/upstream data source, upstream HTTP client, URL validation
├── demo_data.py           # Bundled fictional fixtures and deterministic resource builders
├── article.py             # Local template-based match recap generator
├── errors.py              # API error types
├── wsgi.py                # WSGI entrypoint (re-exports app)
├── gunicorn_config.py     # Gunicorn settings driven by environment variables
├── run.sh                 # Gunicorn start script
├── requirements.txt       # Runtime dependencies
├── requirements-dev.txt   # Runtime + test/lint dependencies
├── pytest.ini             # pytest configuration
├── ruff.toml              # Ruff lint configuration
├── vercel.json            # Vercel function settings
├── .env.example           # Environment variable names with placeholder values
├── .gitignore
├── LICENSE
├── README.md
└── tests/
    ├── conftest.py
    ├── test_demo_api.py
    ├── test_article.py
    └── test_upstream.py
```

## Prerequisites

- Python 3.9 or newer (Python 3.12 recommended)
- pip and venv (bundled with standard Python installers)
- Optional: Node.js/npm only if you want to use the Vercel CLI

## Quick start

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python app.py
```

Open <http://127.0.0.1:5000/> (or <http://127.0.0.1:5000/health>). The server listens on `HOST` and `PORT` from the environment, defaulting to `0.0.0.0:5000`.

### Run with Gunicorn (Linux/macOS)

```bash
pip install -r requirements.txt
sh run.sh
# equivalent to:
gunicorn --config gunicorn_config.py wsgi:app
```

`run.sh` and Gunicorn are intended for Linux/macOS and container or Vercel environments. On Windows, use `python app.py` or `python -m flask --app app run`.

### Tests and linting

```bash
pytest
ruff check .
ruff format --check .
```

Useful variants: `pytest -q`, `pytest tests/test_upstream.py`, `ruff format .`.

## Configuration

Configuration is read from process environment variables. `.env.example` lists every name with placeholder values; the app does not load `.env` files automatically, so export the variables or configure them in your hosting dashboard.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `LIVE_SCORE_UPSTREAM_URL` | No | *(empty)* | Base URL of an upstream JSON API. Empty means demo mode. Must be a plain `http://` or `https://` base URL without credentials, query string or fragment (example placeholder: `https://api.example.com/v1`). |
| `LIVE_SCORE_UPSTREAM_TOKEN` | No | *(empty)* | Optional bearer token sent to the upstream as `Authorization: Bearer <token>`. Ignored in demo mode. Placeholder: `replace-with-your-upstream-token`. |
| `LIVE_SCORE_UPSTREAM_TIMEOUT` | No | `8` | Upstream request timeout in seconds; must be greater than zero. |
| `CORS_ALLOWED_ORIGINS` | No | `*` | Comma-separated list of browser origins allowed to call the API (for example `https://app.example.com,https://demo.example.org`), or `*` for any origin. |
| `HOST` | No | `0.0.0.0` | Bind address for `python app.py` and `gunicorn_config.py`. |
| `PORT` | No | `5000` | Bind port for `python app.py` and `gunicorn_config.py` (1–65535). |
| `FLASK_DEBUG` | No | `false` | Enables Flask debug mode for local development (`true`, `1`, `yes`, `on`). Keep `false` in production. |
| `WEB_CONCURRENCY` | No | `2` | Gunicorn worker count (read by `gunicorn_config.py`). |
| `GUNICORN_TIMEOUT` | No | `60` | Gunicorn worker timeout in seconds. |

Invalid values (malformed upstream URL, non-numeric timeout or port, timeout ≤ 0) fail fast at startup with a clear `ValueError`.

## API reference

### Conventions

- Base path: `/api/v1` (legacy prefix: `/events`).
- All endpoints are `GET` and return `application/json; charset=utf-8`.
- JSON keys are serialized in alphabetical order by Flask.
- Demo-mode payloads include `"source": "demo"` and use the fictional data described below.
- Upstream-mode payloads are passed through unchanged.
- Timestamps use UTC. `startTimestamp` is a Unix timestamp in seconds; `startTime` is ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`).

### Error format

```json
{
  "error": {
    "code": 404,
    "message": "Event '9999' was not found.",
    "type": "not_found"
  }
}
```

| HTTP status | `type` | Meaning |
| --- | --- | --- |
| 400 | `bad_request` | Invalid sport, date or event ID format |
| 404 | `not_found` | Unknown route, sport, event or resource |
| 405 | `method_not_allowed` | Anything other than GET/OPTIONS |
| 500 | `internal_error` | Unexpected server error (details are logged, never returned) |
| 502 | `upstream_error` | Upstream timed out, failed, redirected, exceeded 2 MB or returned invalid JSON |

### Endpoints

| Method | Path | Description |
| --- | --- | --- |
| GET | `/` | Service metadata and endpoint index |
| GET | `/health` | Health probe with active data mode |
| GET | `/api/v1/sports` | List supported sports |
| GET | `/api/v1/sports/{sport}/events?date=YYYY-MM-DD` | Scheduled events for a sport; `date` defaults to today (UTC) |
| GET | `/api/v1/scheduled-events/{sport}/{date}` | Same as above with the date in the path |
| GET | `/api/v1/events/{eventId}` | Event details |
| GET | `/api/v1/events/{eventId}/incidents` | Goals, cards and other key incidents |
| GET | `/api/v1/events/{eventId}/lineups` | Formations, coaches, starters and substitutes |
| GET | `/api/v1/events/{eventId}/statistics` | Team statistics for the match |
| GET | `/api/v1/events/{eventId}/h2h` | Head-to-head summary and recent meetings |
| GET | `/api/v1/events/{eventId}/best-players` | Top-rated players per side |
| GET | `/api/v1/events/{eventId}/pregame-form` | Last five results for each team |
| GET | `/api/v1/events/{eventId}/managers` | Coaches/managers for each team |
| GET | `/api/v1/events/{eventId}/highlights` | Key moments (no media URLs in demo data) |
| GET | `/api/v1/events/{eventId}/meta` | Venue, attendance and update metadata |
| GET | `/api/v1/events/{eventId}/full` | Aggregated payload: details plus every sub-resource that exists |
| GET | `/api/v1/events/{eventId}/article` | Template-generated HTML match recap |

#### Input rules

| Input | Rule in upstream mode | Rule in demo mode |
| --- | --- | --- |
| `sport` | Lowercased; `^[a-z0-9][a-z0-9-]{0,31}$` | Same, and must match a demo slug (`football`, `basketball`) or numeric demo ID (`1`, `2`) |
| `date` | Strict `YYYY-MM-DD` and a real calendar date | Same |
| `eventId` | `^[A-Za-z0-9_-]{1,32}$` | Same; demo IDs are numeric (`1001`–`1004`, `2001`–`2002`) |

Invalid input returns `400` before any data lookup or upstream request. Because callers cannot pass a URL, there is no generic proxy endpoint.

#### Response shapes for sub-resources

Every sub-resource response contains `source` (demo) and `eventId`, plus:

| Path suffix | Additional top-level keys | Notes |
| --- | --- | --- |
| `incidents` | `incidents` | List of `{id, type, minute or clock, teamSide, player, description}`; goals may include `assist` |
| `lineups` | `confirmed`, `home`, `away` | Each side has `team`, `formation`, `coach`, `starters`, `substitutes`; squads are empty until the match starts |
| `statistics` | `statistics` | List of `{period, groups: [{groupName, statisticsItems: [{name, home, away}]}]}`; empty before kick-off |
| `h2h` | `teamDuel`, `events` | `teamDuel` has `homeWins`, `draws`, `awayWins` from the current home team's perspective |
| `best-players` | `bestPlayers` | `{home: [...], away: [...]}` each entry `{player: {id, name, position, teamSide}, rating}` |
| `pregame-form` | `home`, `away` | Five entries `{date, opponent, home, score, result}` with `result` in `W`, `D`, `L` |
| `managers` | `home`, `away` | `{name, nationality}` |
| `highlights` | `highlights` | List of `{id, type, title, teamSide, player, minute or clock, url}`; `url` is `null` in demo data |
| `meta` | `attendance`, `dataSource`, `sport`, `updatedAt`, `venue` | `attendance` is `null` before kick-off |

### Example responses

#### `GET /`

```json
{
  "demoData": true,
  "description": "A lightweight REST API for live sports scores, match details and match recaps.",
  "endpoints": {
    "event": "/api/v1/events/{eventId}",
    "eventArticle": "/api/v1/events/{eventId}/article",
    "eventBestPlayers": "/api/v1/events/{eventId}/best-players",
    "eventFull": "/api/v1/events/{eventId}/full",
    "eventHeadToHead": "/api/v1/events/{eventId}/h2h",
    "eventHighlights": "/api/v1/events/{eventId}/highlights",
    "eventIncidents": "/api/v1/events/{eventId}/incidents",
    "eventLineups": "/api/v1/events/{eventId}/lineups",
    "eventManagers": "/api/v1/events/{eventId}/managers",
    "eventMeta": "/api/v1/events/{eventId}/meta",
    "eventPregameForm": "/api/v1/events/{eventId}/pregame-form",
    "eventStatistics": "/api/v1/events/{eventId}/statistics",
    "health": "/health",
    "legacy": "/events",
    "scheduledEvents": "/api/v1/sports/{sport}/events?date=YYYY-MM-DD",
    "scheduledEventsByDate": "/api/v1/scheduled-events/{sport}/{date}",
    "sports": "/api/v1/sports"
  },
  "mode": "demo",
  "name": "Live Score API",
  "status": "ok",
  "version": "1.0.0"
}
```

#### `GET /health`

```json
{
  "mode": "demo",
  "name": "Live Score API",
  "status": "ok",
  "version": "1.0.0"
}
```

#### `GET /api/v1/sports`

```json
{
  "source": "demo",
  "sports": [
    {
      "eventCount": 4,
      "id": 1,
      "name": "Football",
      "slug": "football"
    },
    {
      "eventCount": 2,
      "id": 2,
      "name": "Basketball",
      "slug": "basketball"
    }
  ]
}
```

#### `GET /api/v1/scheduled-events/football/2026-01-15`

The response contains all four football events for the requested date. The first event is shown here:

```json
{
  "date": "2026-01-15",
  "events": [
    {
      "awayScore": 1,
      "awayTeam": {
        "countryName": "Exampleland",
        "id": 102,
        "name": "Riverside United",
        "shortName": "RIV"
      },
      "homeScore": 2,
      "homeTeam": {
        "countryName": "Exampleland",
        "id": 101,
        "name": "Northbridge FC",
        "shortName": "NBR"
      },
      "id": 1001,
      "roundInfo": {
        "round": 12
      },
      "startTime": "2026-01-15T14:00:00Z",
      "startTimestamp": 1768485600,
      "status": "Ended",
      "statusCode": 100,
      "statusType": "finished",
      "tournament": {
        "categoryName": "Exampleland",
        "id": 10,
        "name": "Example Premier League"
      },
      "winnerCode": 1
    }
  ],
  "source": "demo",
  "sport": {
    "id": 1,
    "name": "Football",
    "slug": "football"
  }
}
```

Live events include `"time": {"minute": 34}`; postponed events include `statusReason`. Demo fixtures can be requested for any valid date: event IDs stay the same and kick-off times are placed on the requested date at each event's fixed kick-off time. `winnerCode` is `1` for a home win and `0` when there is no winner or the match has not finished.

#### `GET /api/v1/events/1001`

`startTime` uses the current UTC date at the event's kick-off time; `2026-01-15` is shown for illustration.

```json
{
  "event": {
    "awayScore": 1,
    "awayTeam": {
      "country": {
        "name": "Exampleland"
      },
      "id": 102,
      "name": "Riverside United",
      "shortName": "RIV"
    },
    "homeScore": 2,
    "homeTeam": {
      "country": {
        "name": "Exampleland"
      },
      "id": 101,
      "name": "Northbridge FC",
      "shortName": "NBR"
    },
    "id": 1001,
    "roundInfo": {
      "round": 12
    },
    "sport": {
      "id": 1,
      "name": "Football",
      "slug": "football"
    },
    "startTime": "2026-01-15T14:00:00Z",
    "startTimestamp": 1768485600,
    "status": {
      "code": 100,
      "description": "Ended",
      "type": "finished"
    },
    "tournament": {
      "category": {
        "name": "Exampleland"
      },
      "id": 10,
      "name": "Example Premier League"
    },
    "venue": {
      "city": "Sample City",
      "name": "Example Arena"
    },
    "winnerCode": 1
  },
  "source": "demo"
}
```

#### `GET /api/v1/events/1001/incidents`

```json
{
  "eventId": 1001,
  "incidents": [
    {
      "assist": "Casey Taylor",
      "description": "Goal! Jordan Lee opens the scoring for Northbridge FC.",
      "id": 1,
      "minute": 12,
      "player": "Jordan Lee",
      "teamSide": "home",
      "type": "goal"
    },
    {
      "description": "Yellow card for Avery Brooks (Riverside United).",
      "id": 2,
      "minute": 27,
      "player": "Avery Brooks",
      "teamSide": "away",
      "type": "yellow-card"
    },
    {
      "description": "Goal! Quinn Harper equalises for Riverside United.",
      "id": 3,
      "minute": 41,
      "player": "Quinn Harper",
      "teamSide": "away",
      "type": "goal"
    },
    {
      "assist": "Jordan Lee",
      "description": "Goal! Rowan Blake restores the lead for Northbridge FC.",
      "id": 4,
      "minute": 63,
      "player": "Rowan Blake",
      "teamSide": "home",
      "type": "goal"
    }
  ],
  "source": "demo"
}
```

#### `GET /api/v1/events/1001/best-players` (excerpt)

```json
{
  "bestPlayers": {
    "away": [
      {
        "player": {
          "id": 10202,
          "name": "Skyler Reed",
          "position": "DF",
          "teamSide": "away"
        },
        "rating": 9.3
      }
    ],
    "home": [
      {
        "player": {
          "id": 10104,
          "name": "Quinn Harper",
          "position": "DF",
          "teamSide": "home"
        },
        "rating": 8.9
      }
    ]
  },
  "eventId": 1001,
  "source": "demo"
}
```

#### `GET /api/v1/events/1001/statistics` (excerpt)

```json
{
  "eventId": 1001,
  "source": "demo",
  "statistics": [
    {
      "groups": [
        {
          "groupName": "Match statistics",
          "statisticsItems": [
            {
              "away": "46%",
              "home": "54%",
              "name": "Ball possession"
            },
            {
              "away": 13,
              "home": 15,
              "name": "Total shots"
            }
          ]
        }
      ],
      "period": "ALL"
    }
  ]
}
```

#### `GET /api/v1/events/1001/managers`

```json
{
  "away": {
    "name": "Jamie Hughes",
    "nationality": "Exampleland"
  },
  "eventId": 1001,
  "home": {
    "name": "Robin Whitfield",
    "nationality": "Exampleland"
  },
  "source": "demo"
}
```

#### `GET /api/v1/events/1001/meta`

```json
{
  "attendance": 10982,
  "dataSource": "bundled-demo-fixtures",
  "eventId": 1001,
  "source": "demo",
  "sport": "football",
  "updatedAt": "2026-01-15T16:00:00Z",
  "venue": {
    "city": "Sample City",
    "name": "Example Arena"
  }
}
```

#### `GET /api/v1/events/1001/full`

Returns `eventId`, `mode` (`demo` or `upstream`), `details`, and the sub-resource payloads under `incidents`, `lineups`, `statistics`, `headToHead`, `bestPlayers`, `pregameForm`, `managers`, `highlights` and `meta`. Sub-resources that return `404` are omitted; other upstream failures abort the request with `502`. In upstream mode this endpoint can issue up to ten upstream requests.

#### `GET /api/v1/events/1001/article`

```json
{
  "content": "<h1>Northbridge FC 2-1 Riverside United: Match Report</h1>\n<p><strong>Example Premier League</strong> &mdash; Northbridge FC defeated Riverside United 2-1 at Example Arena, Sample City in round 12.</p>\n<h2>Match overview</h2>\n...",
  "eventId": "1001",
  "format": "html",
  "generatedBy": "template",
  "title": "Northbridge FC 2-1 Riverside United: Match Report",
  "wordCount": 234
}
```

The recap is assembled locally from the event details plus `incidents`, `lineups`, `h2h` and `managers`. Headlines adapt to the match state (`Match Report` for finished matches, `Live Match Update` for live matches, `Match Preview` for upcoming matches, `Match Postponed` for postponed fixtures). Every dynamic value is HTML-escaped before being placed into `content`; `title` is plain text. `generatedBy` is always `template` and the body ends with a note explaining that the recap is illustrative sample content. No external AI service is called.

### Legacy endpoint aliases

The original endpoint prefix `/events` is preserved as an alias for existing clients:

| Legacy path | Canonical path |
| --- | --- |
| `/events/` | `/api/v1/sports` |
| `/events/scheduled-events/{sport}/{date}` | `/api/v1/scheduled-events/{sport}/{date}` |
| `/events/details/{eventId}` | `/api/v1/events/{eventId}` |
| `/events/incidents/{eventId}` | `/api/v1/events/{eventId}/incidents` |
| `/events/lineups/{eventId}` | `/api/v1/events/{eventId}/lineups` |
| `/events/statistics/{eventId}` | `/api/v1/events/{eventId}/statistics` |
| `/events/h2h/{eventId}` | `/api/v1/events/{eventId}/h2h` |
| `/events/best-players/{eventId}` | `/api/v1/events/{eventId}/best-players` |
| `/events/pregame-form/{eventId}` | `/api/v1/events/{eventId}/pregame-form` |
| `/events/managers/{eventId}` | `/api/v1/events/{eventId}/managers` |
| `/events/highlights/{eventId}` | `/api/v1/events/{eventId}/highlights` |
| `/events/meta/{eventId}` | `/api/v1/events/{eventId}/meta` |
| `/events/full-details/{eventId}` | `/api/v1/events/{eventId}/full` |
| `/events/article/{eventId}` | `/api/v1/events/{eventId}/article` |

The legacy prefix is not versioned and may be removed in a future release. New clients should use `/api/v1`.

## Demo data

All demo teams, players, coaches, venues, competitions and results are fictional and live in `demo_data.py`.

| Event ID | Sport | Home | Away | Score | Status | Kick-off (UTC) | Competition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `1001` | Football | Northbridge FC | Riverside United | 2–1 | Ended | 14:00 | Example Premier League |
| `1002` | Football | Lakeside Athletic | Hillcrest Rovers | 0–0 | Not started | 17:30 | Example Premier League |
| `1003` | Football | Riverside United | Lakeside Athletic | 1–0 | 1st half (34') | 19:45 | Sampleland Championship |
| `1004` | Football | Hillcrest Rovers | Northbridge FC | 0–0 | Postponed | 20:00 | Sampleland Championship |
| `2001` | Basketball | Harbor City Hawks | Meadowbrook Bears | 58–54 | 3rd quarter | 19:00 | Example Basketball League |
| `2002` | Basketball | Summit Peak | Valley Vipers | 101–97 | Ended | 20:30 | Example Basketball League |

- Countries and venues: `Exampleland`, `Sampleland`, `Sample City`, `Example City`; venues include `Example Arena`, `Lakeside Park`, `Riverside Stadium`, `Hillcrest Ground`, `Harbor Arena`, `Summit Hall`.
- Players and coaches use generic fictional names such as `Jordan Lee`, `Casey Taylor`, `Robin Whitfield` and `Jamie Hughes`.
- Fixture details, statistics, line-ups, ratings, form and head-to-head records are generated deterministically from the event templates, so repeated calls return identical data. Date fields are anchored to the current UTC date so demo responses always look current.
- Demo mode makes no outbound network requests, even if `LIVE_SCORE_UPSTREAM_TOKEN` is set.

## Connecting an upstream data source

Set `LIVE_SCORE_UPSTREAM_URL` (and optionally `LIVE_SCORE_UPSTREAM_TOKEN`, `LIVE_SCORE_UPSTREAM_TIMEOUT`) to switch from demo fixtures to a real or self-hosted JSON API. Live Score API does not include a scraper and never contacts a third-party site by default.

The upstream must be a base URL that serves JSON at these relative paths (paths are appended to the configured base URL, which may itself include a path prefix such as `/v1`):

| Upstream path | Triggered by | Expected response |
| --- | --- | --- |
| `GET /sports` | `/api/v1/sports` | Sports list JSON (passed through) |
| `GET /sport/{sport}/scheduled-events/{date}` | Scheduled events endpoints | Events JSON (passed through) |
| `GET /event/{eventId}` | Event details endpoint | Object containing an `event` object (used by `/full` and `/article`) |
| `GET /event/{eventId}/{resource}` | Sub-resource endpoints, `/full`, `/article` | JSON (passed through); `resource` is one of `incidents`, `lineups`, `statistics`, `h2h`, `best-players`, `pregame-form`, `managers`, `highlights`, `meta` |

For `/article`, the generator reads `event` from the details response and expects sub-resources shaped like the demo responses (`{"incidents": [...]}`, `{"confirmed": true, "home": {...}, "away": {...}}` for line-ups, `{"home": {...}, "away": {...}}` for managers, `{"teamDuel": {...}, "events": [...]}` for head-to-head). Missing or differently shaped fields are tolerated and simply omitted from the recap; every field that is present is HTML-escaped.

Upstream client behaviour:

- Requests go only to the configured base URL plus the allow-listed relative paths above. There is no endpoint for fetching arbitrary URLs.
- Redirects are not followed; any `3xx` response is treated as an upstream error (`502`).
- `404` from the upstream becomes `404` with `not_found`; any other non-`200` status becomes `502` with `upstream_error`.
- Responses larger than 2 MB are rejected with `502`.
- Network errors and timeouts become `502`; internal exception details are not returned to clients.
- The token is sent only in the `Authorization` header to the configured upstream and is never included in responses, errors or logs.

## Deploying to Vercel

The repository is ready to deploy as a single Vercel Function using the Vercel Python runtime.

1. Push the project to a Git provider (GitHub, GitLab or Bitbucket). No generated files need to be committed.
2. In Vercel, choose **Add New → Project** and import the repository.
3. Framework preset: **Flask** (auto-detected). Root directory: `./`. Leave build command, install command and output directory at their defaults.
4. Environment variables: none are required for the demo. Optionally add `LIVE_SCORE_UPSTREAM_URL`, `LIVE_SCORE_UPSTREAM_TOKEN`, `LIVE_SCORE_UPSTREAM_TIMEOUT` or `CORS_ALLOWED_ORIGINS` under **Project Settings → Environment Variables**.
5. Deploy, then verify `https://<your-project>.vercel.app/health` and `https://<your-project>.vercel.app/api/v1/sports`.

CLI alternative (optional):

```bash
npm install -g vercel
vercel          # preview deployment
vercel --prod   # production deployment
```

Deployment notes:

- Entrypoint: `app.py`, which exposes the WSGI application as `app`. `wsgi.py` re-exports the same object for Gunicorn. `vercel.json` keys function settings on `app.py`.
- Dependencies come from `requirements.txt`; test and lint tools live in `requirements-dev.txt` and are excluded from the function bundle along with `tests/`.
- `vercel.json` sets `maxDuration` to 30 seconds. Memory/CPU are managed by Fluid Compute in the dashboard and are intentionally not set in `vercel.json`.
- The app is stateless and does not write to disk at runtime. Demo mode needs no outbound network access, so the deployment works on the Hobby plan as-is.
- No `.env` file, database, cron job or external service is needed. Python 3.12, 3.13 and 3.14 are supported by the Vercel Python runtime; local verification was performed on Python 3.12.

## Security notes

- Debug mode defaults to off (`FLASK_DEBUG=false`).
- No generic URL proxy, database route or admin route is exposed; only the fixed API routes exist.
- Sport, date and event ID parameters are validated against strict patterns, and path segments cannot contain slashes, dots or percent-encoded traversal sequences after routing.
- CORS is read-only (`GET, OPTIONS`); set `CORS_ALLOWED_ORIGINS` to a specific allow-list for production frontends.
- Responses include `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`.
- The optional upstream token is sent only to the configured upstream origin and is never echoed to clients.
- HTML produced by `/article` escapes all data values to prevent injection from upstream or demo content.

## Limitations

- Demo data is fictional, illustrative and not real live sports data. It makes no claims about real teams, players, leagues or results.
- The project ships no scraping or data-collection code. If you connect a real upstream, you are responsible for ensuring you have the right to access and redistribute that data and for complying with the upstream's terms of service, robots policies, rate limits and applicable law.
- Upstream mode expects the JSON contract described above; there is no schema translation layer for arbitrary providers.
- Responses are not cached and there is no rate limiting or API-key management built in. For public production use, place the function behind a gateway, CDN or Vercel Firewall rules as appropriate.
- `/full` and `/article` perform multiple upstream calls per request in upstream mode; latency depends on the upstream.
- `/article` output is a structural template recap, not editorial writing or AI-generated analysis.
- The legacy `/events` aliases exist only for backward compatibility and are not covered by semantic versioning.
- No persistence layer, authentication, user accounts or write operations are included.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Live Score API contributors.

All product names, team names, player names, venues and competitions used in the demo data are fictional or generic placeholders. Live Score API is not affiliated with any sports league, club, broadcaster or data provider.
