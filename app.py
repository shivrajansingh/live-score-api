"""Live Score API application entrypoint.

Exposes a Flask WSGI application named ``app`` at module level, which is the
entrypoint used by Vercel's Python runtime and by WSGI servers such as
Gunicorn. Run ``python app.py`` for local development.
"""

import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from data_source import DataSource, normalize_upstream_url
from errors import ApiError
from events import events, legacy_events

APP_NAME = "Live Score API"
APP_VERSION = "1.0.0"

DEFAULT_TIMEOUT = 8.0
DEFAULT_PORT = 5000

ENDPOINTS = {
    "health": "/health",
    "sports": "/api/v1/sports",
    "scheduledEvents": "/api/v1/sports/{sport}/events?date=YYYY-MM-DD",
    "scheduledEventsByDate": "/api/v1/scheduled-events/{sport}/{date}",
    "event": "/api/v1/events/{eventId}",
    "eventIncidents": "/api/v1/events/{eventId}/incidents",
    "eventLineups": "/api/v1/events/{eventId}/lineups",
    "eventStatistics": "/api/v1/events/{eventId}/statistics",
    "eventHeadToHead": "/api/v1/events/{eventId}/h2h",
    "eventBestPlayers": "/api/v1/events/{eventId}/best-players",
    "eventPregameForm": "/api/v1/events/{eventId}/pregame-form",
    "eventManagers": "/api/v1/events/{eventId}/managers",
    "eventHighlights": "/api/v1/events/{eventId}/highlights",
    "eventMeta": "/api/v1/events/{eventId}/meta",
    "eventFull": "/api/v1/events/{eventId}/full",
    "eventArticle": "/api/v1/events/{eventId}/article",
    "legacy": "/events",
}


def _env_bool(value, default=False):
    if value is None or str(value).strip() == "":
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(value):
    if not value or str(value).strip() == "*":
        return ["*"]
    origins = [item.strip().rstrip("/") for item in str(value).split(",") if item.strip()]
    return origins or ["*"]


def _parse_timeout(value):
    if value is None or str(value).strip() == "":
        return DEFAULT_TIMEOUT
    try:
        timeout = float(value)
    except (TypeError, ValueError):
        raise ValueError("LIVE_SCORE_UPSTREAM_TIMEOUT must be a number of seconds.") from None
    if timeout <= 0:
        raise ValueError("LIVE_SCORE_UPSTREAM_TIMEOUT must be greater than zero.")
    return timeout


def _parse_port(value):
    if value is None or str(value).strip() == "":
        return DEFAULT_PORT
    try:
        port = int(value)
    except (TypeError, ValueError):
        raise ValueError("PORT must be an integer.") from None
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be between 1 and 65535.")
    return port


def load_config(env=None):
    """Read configuration from environment variables (or a dict-like mapping)."""
    env = os.environ if env is None else env
    return {
        "UPSTREAM_URL": normalize_upstream_url(env.get("LIVE_SCORE_UPSTREAM_URL", "")),
        "UPSTREAM_TOKEN": (env.get("LIVE_SCORE_UPSTREAM_TOKEN") or "").strip(),
        "UPSTREAM_TIMEOUT": _parse_timeout(env.get("LIVE_SCORE_UPSTREAM_TIMEOUT")),
        "CORS_ALLOWED_ORIGINS": _parse_origins(env.get("CORS_ALLOWED_ORIGINS")),
        "DEBUG": _env_bool(env.get("FLASK_DEBUG"), False),
        "HOST": (env.get("HOST") or "0.0.0.0").strip(),
        "PORT": _parse_port(env.get("PORT")),
    }


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(load_config())
    if config:
        app.config.update(config)

    app.config["UPSTREAM_URL"] = normalize_upstream_url(app.config.get("UPSTREAM_URL", ""))
    origins = app.config.get("CORS_ALLOWED_ORIGINS", ["*"])
    if isinstance(origins, str):
        origins = _parse_origins(origins)
    app.config["CORS_ALLOWED_ORIGINS"] = [
        str(item).strip().rstrip("/") for item in origins if str(item).strip()
    ] or ["*"]

    source = DataSource(
        upstream_url=app.config["UPSTREAM_URL"],
        upstream_token=app.config.get("UPSTREAM_TOKEN", ""),
        timeout=float(app.config.get("UPSTREAM_TIMEOUT", DEFAULT_TIMEOUT)),
    )
    app.extensions["live_score"] = source

    app.register_blueprint(events, url_prefix="/api/v1")
    app.register_blueprint(legacy_events, url_prefix="/events")

    @app.after_request
    def add_api_headers(response):
        allowed = app.config["CORS_ALLOWED_ORIGINS"]
        origin = request.headers.get("Origin")
        if "*" in allowed:
            response.headers["Access-Control-Allow-Origin"] = "*"
        elif origin and origin.rstrip("/") in allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            vary = response.headers.get("Vary")
            response.headers["Vary"] = f"{vary}, Origin" if vary else "Origin"
        if request.method == "OPTIONS":
            response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            response.headers["Access-Control-Max-Age"] = "600"
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        payload = {
            "error": {
                "code": error.status_code,
                "type": error.error_type,
                "message": error.message,
            }
        }
        return jsonify(payload), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        messages = {
            400: ("bad_request", "The request could not be understood."),
            404: ("not_found", "The requested resource was not found."),
            405: ("method_not_allowed", "Method not allowed for this endpoint."),
        }
        error_type, message = messages.get(
            error.code, ("http_error", error.description or "Request failed.")
        )
        payload = {"error": {"code": error.code, "type": error_type, "message": message}}
        response = jsonify(payload)
        response.status_code = error.code
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return handle_http_exception(error)
        app.logger.exception("Unhandled error while processing %s %s", request.method, request.path)
        payload = {
            "error": {
                "code": 500,
                "type": "internal_error",
                "message": "An unexpected error occurred.",
            }
        }
        return jsonify(payload), 500

    @app.route("/", methods=["GET"])
    def home():
        source = app.extensions["live_score"]
        return jsonify(
            {
                "status": "ok",
                "name": APP_NAME,
                "version": APP_VERSION,
                "description": (
                    "A lightweight REST API for live sports scores, match details and match recaps."
                ),
                "mode": source.mode,
                "demoData": source.mode == "demo",
                "endpoints": ENDPOINTS,
            }
        )

    @app.route("/health", methods=["GET"])
    def health():
        source = app.extensions["live_score"]
        return jsonify(
            {
                "status": "ok",
                "name": APP_NAME,
                "version": APP_VERSION,
                "mode": source.mode,
            }
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=app.config["DEBUG"])
