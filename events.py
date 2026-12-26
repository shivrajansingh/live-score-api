"""HTTP routes for Live Score API.

The canonical API lives under ``/api/v1``. A small legacy blueprint under
``/events`` keeps the original endpoint paths working for existing clients.
"""

import re
from datetime import date, datetime, timezone
from functools import partial

from flask import Blueprint, current_app, jsonify, request

from article import build_article
from errors import BadRequestError, NotFoundError

events = Blueprint("events", __name__)
legacy_events = Blueprint("legacy_events", __name__)

SUBRESOURCES = (
    "incidents",
    "lineups",
    "statistics",
    "h2h",
    "best-players",
    "pregame-form",
    "managers",
    "highlights",
    "meta",
)
FULL_SECTIONS = (
    ("incidents", "incidents"),
    ("lineups", "lineups"),
    ("statistics", "statistics"),
    ("headToHead", "h2h"),
    ("bestPlayers", "best-players"),
    ("pregameForm", "pregame-form"),
    ("managers", "managers"),
    ("highlights", "highlights"),
    ("meta", "meta"),
)
ARTICLE_SECTIONS = ("incidents", "lineups", "h2h", "managers")

SPORT_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
EVENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _source():
    return current_app.extensions["live_score"]


def _suffix(resource):
    return resource.replace("-", "_")


def validate_sport(value):
    sport = (value or "").strip().lower()
    if not SPORT_PATTERN.match(sport):
        raise BadRequestError("Invalid sport. Use 1-32 lowercase letters, digits or hyphens.")
    return sport


def validate_date(value):
    text = (value or "").strip()
    if not DATE_PATTERN.match(text):
        raise BadRequestError("Invalid date. Use the YYYY-MM-DD format.")
    try:
        date.fromisoformat(text)
    except ValueError:
        raise BadRequestError(
            "Invalid date. Provide a real calendar date in YYYY-MM-DD format."
        ) from None
    return text


def validate_event_id(value):
    text = (value or "").strip()
    if not EVENT_ID_PATTERN.match(text):
        raise BadRequestError("Invalid event id. Use 1-32 letters, digits, hyphens or underscores.")
    return text


def _today():
    return datetime.now(timezone.utc).date().isoformat()


def sports_view():
    return jsonify(_source().sports())


def scheduled_events_by_query_view(sport):
    date_str = validate_date(request.args.get("date", _today()))
    return jsonify(_source().scheduled_events(validate_sport(sport), date_str))


def scheduled_events_view(sport, date_str):
    return jsonify(_source().scheduled_events(validate_sport(sport), validate_date(date_str)))


def event_details_view(event_id):
    return jsonify(_source().event(validate_event_id(event_id)))


def resource_view(resource, event_id):
    payload = _source().event_resource(validate_event_id(event_id), resource)
    return jsonify(payload)


def event_full_view(event_id):
    source = _source()
    event_id = validate_event_id(event_id)
    payload = {"eventId": event_id, "mode": source.mode, "details": source.event(event_id)}
    for key, resource in FULL_SECTIONS:
        try:
            payload[key] = source.event_resource(event_id, resource)
        except NotFoundError:
            continue
    return jsonify(payload)


def event_article_view(event_id):
    source = _source()
    event_id = validate_event_id(event_id)
    details = source.event(event_id)
    extras = {}
    for resource in ARTICLE_SECTIONS:
        try:
            extras[resource] = source.event_resource(event_id, resource)
        except NotFoundError:
            continue
    return jsonify(build_article(details, extras, event_id=event_id, mode=source.mode))


events.add_url_rule("/sports", "sports", sports_view)
events.add_url_rule(
    "/sports/<sport>/events", "scheduled_events_by_query", scheduled_events_by_query_view
)
events.add_url_rule(
    "/scheduled-events/<sport>/<date_str>", "scheduled_events", scheduled_events_view
)
events.add_url_rule("/events/<event_id>", "event_details", event_details_view)
events.add_url_rule("/events/<event_id>/full", "event_full", event_full_view)
events.add_url_rule("/events/<event_id>/article", "event_article", event_article_view)
for _resource in SUBRESOURCES:
    events.add_url_rule(
        f"/events/<event_id>/{_resource}",
        f"event_{_suffix(_resource)}",
        partial(resource_view, _resource),
    )

legacy_events.add_url_rule("/", "index", sports_view)
legacy_events.add_url_rule(
    "/scheduled-events/<sport>/<date_str>", "scheduled_events", scheduled_events_view
)
legacy_events.add_url_rule("/details/<event_id>", "details", event_details_view)
legacy_events.add_url_rule("/full-details/<event_id>", "full_details", event_full_view)
legacy_events.add_url_rule("/article/<event_id>", "article", event_article_view)
for _resource in SUBRESOURCES:
    legacy_events.add_url_rule(
        f"/{_resource}/<event_id>",
        f"event_{_suffix(_resource)}",
        partial(resource_view, _resource),
    )
