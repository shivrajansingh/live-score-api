"""Local, template-based match recap generator.

Recaps are assembled from the API's own match data. No external AI or text
generation service is called, and no credentials are required.
"""

import html
import re

HIGHLIGHT_PHRASES = {
    "goal": "Goal",
    "yellow-card": "Yellow card",
    "red-card": "Red card",
    "three-pointer": "Three-pointer",
    "dunk": "Dunk",
    "buzzer-beater": "Buzzer-beater",
}


def _clean(value, default=""):
    if value is None:
        return default
    text = str(value).strip()
    return text or default


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def _as_list(value):
    return value if isinstance(value, list) else []


def _escape(value):
    return html.escape(_clean(value), quote=True)


def _team_name(team, default):
    return _clean(_as_dict(team).get("name"), default)


def _score(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value) if float(value).is_integer() else value
    text = _clean(value)
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        pass
    try:
        number = float(text)
    except ValueError:
        return text
    return int(number) if number.is_integer() else number


def _format_start(value):
    text = _clean(value)
    if len(text) >= 16 and text[10] == "T":
        return f"{text[:10]} {text[11:16]} UTC"
    return text


def _unwrap_event(details):
    if isinstance(details, dict) and isinstance(details.get("event"), dict):
        return details["event"]
    return _as_dict(details)


def _incident_text(incident, home_name, away_name):
    description = _clean(_as_dict(incident).get("description"))
    if description:
        return description
    side = _clean(incident.get("teamSide")).lower()
    team = home_name if side == "home" else away_name if side == "away" else ""
    label = HIGHLIGHT_PHRASES.get(_clean(incident.get("type")), "Incident")
    player = _clean(incident.get("player"))
    parts = [part for part in (label, player, f"({team})" if team else "") if part]
    return " ".join(parts)


def _incident_prefix(incident):
    minute = incident.get("minute")
    if minute is not None:
        return f"{_clean(minute)}'"
    return _clean(incident.get("clock"))


def _build_headline(home, away, scoreline, status_type):
    if status_type == "finished":
        label = "Match Report"
        if scoreline:
            return f"{home} {scoreline} {away}: {label}"
        return f"{home} vs {away}: {label}"
    if status_type == "inprogress":
        label = "Live Match Update"
        if scoreline:
            return f"{home} {scoreline} {away}: {label}"
        return f"{home} vs {away}: {label}"
    if status_type == "postponed":
        return f"{home} vs {away}: Match Postponed"
    return f"{home} vs {away}: Match Preview"


def _build_lead(context):
    home = context["home"]
    away = context["away"]
    tournament = context["tournament"]
    venue = context["venue"]
    tiny_bits = context["tiny_bits"]
    tiny = f" {tiny_bits}" if tiny_bits else ""
    status_type = context["status_type"]
    scoreline = context["scoreline"]
    home_score = context["home_score"]
    away_score = context["away_score"]
    comparable = isinstance(home_score, (int, float)) and isinstance(away_score, (int, float))
    where = f" at {venue}" if venue else ""

    if status_type == "finished" and scoreline:
        if comparable and home_score != away_score:
            if home_score > away_score:
                winner, loser, margin = home, away, scoreline
            else:
                winner, loser, margin = away, home, f"{away_score}-{home_score}"
            result = f"{winner} defeated {loser} {margin}{where}{tiny}"
        else:
            result = f"{home} and {away} played out a {scoreline} draw{where}{tiny}"
        return f"<strong>{_escape(tournament)}</strong> &mdash; {_escape(result)}."

    if status_type == "inprogress":
        if scoreline and comparable and home_score != away_score:
            if home_score > away_score:
                state = f"{home} lead {away} {home_score}-{away_score}"
            else:
                state = f"{away} lead {home} {away_score}-{home_score}"
        elif scoreline:
            state = f"{home} and {away} are level at {scoreline}"
        else:
            state = f"{home} and {away} are in action"
        detail = (
            f" ({context['status_description'].lower()})" if context["status_description"] else ""
        )
        return (
            f"<strong>{_escape(tournament)}</strong> &mdash; {_escape(state)}{detail} "
            f"in this live match at {_escape(venue or 'the venue')}."
        )

    if status_type == "postponed":
        reason = context["status_reason"]
        reason_text = f" The stated reason is: {_escape(reason)}" if reason else ""
        return (
            f"<strong>{_escape(tournament)}</strong> &mdash; the fixture between "
            f"{_escape(home)} and {_escape(away)} has been postponed.{reason_text}"
        )

    kickoff = (
        f" Kick-off is scheduled for {_escape(context['kickoff'])}." if context["kickoff"] else ""
    )
    round_text = f" {_escape(tiny_bits)}" if tiny_bits else ""
    return (
        f"<strong>{_escape(tournament)}</strong> &mdash; {_escape(home)} host "
        f"{_escape(away)}{round_text}.{kickoff}"
    )


def _overview_items(context):
    items = [
        f"<strong>Competition:</strong> {_escape(context['tournament'])}"
        + (f" ({_escape(context['category'])})" if context["category"] else ""),
        f"<strong>Status:</strong> {_escape(context['status_description'])}",
    ]
    if context["kickoff"]:
        items.append(f"<strong>Kick-off:</strong> {_escape(context['kickoff'])}")
    if context["venue"]:
        items.append(f"<strong>Venue:</strong> {_escape(context['venue'])}")
    if context["round"] is not None:
        items.append(f"<strong>Round:</strong> {_escape(context['round'])}")
    rows = "\n".join(f"  <li>{item}</li>" for item in items)
    return f"<h2>Match overview</h2>\n<ul>\n{rows}\n</ul>"


def _incidents_section(incidents, home, away):
    if not incidents:
        return ""
    rows = []
    for incident in incidents:
        incident = _as_dict(incident)
        if not incident:
            continue
        prefix = _incident_prefix(incident)
        text = _incident_text(incident, home, away)
        if prefix:
            rows.append(f"  <li><strong>{_escape(prefix)}</strong> {_escape(text)}</li>")
        else:
            rows.append(f"  <li>{_escape(text)}</li>")
    if not rows:
        return ""
    return "<h2>Key incidents</h2>\n<ul>\n" + "\n".join(rows) + "\n</ul>"


def _lineups_section(lineups):
    lineups = _as_dict(lineups)
    if not lineups.get("confirmed"):
        return ""
    rows = []
    for side, label in (("home", "Home"), ("away", "Away")):
        team = _as_dict(lineups.get(side))
        starters = [
            player for player in _as_list(team.get("starters")) if _as_dict(player).get("name")
        ]
        if not starters:
            continue
        names = ", ".join(_clean(player.get("name")) for player in starters)
        formation = _clean(team.get("formation"))
        formation_text = f" ({_escape(formation)})" if formation else ""
        rows.append(f"  <li><strong>{label}{formation_text}:</strong> {_escape(names)}</li>")
    if not rows:
        return ""
    return "<h2>Line-ups</h2>\n<ul>\n" + "\n".join(rows) + "\n</ul>"


def _managers_section(managers):
    managers = _as_dict(managers)
    rows = []
    for side, label in (("home", "Home"), ("away", "Away")):
        name = _clean(_as_dict(managers.get(side)).get("name"))
        if name:
            rows.append(f"  <li><strong>{label}:</strong> {_escape(name)}</li>")
    if not rows:
        return ""
    return "<h2>Managers</h2>\n<ul>\n" + "\n".join(rows) + "\n</ul>"


def _head_to_head_section(h2h, home, away):
    h2h = _as_dict(h2h)
    matches = _as_list(h2h.get("events"))
    if not matches:
        return ""
    duel = _as_dict(h2h.get("teamDuel"))
    home_wins = _clean(duel.get("homeWins"), "0")
    away_wins = _clean(duel.get("awayWins"), "0")
    draws = _clean(duel.get("draws"), "0")
    draws_text = ""
    if _clean(duel.get("draws"), "0") not in {"0", ""}:
        draws_text = f" and {_escape(draws)} were drawn"
    summary = (
        f"Across the last {len(matches)} meetings, {_escape(home)} recorded "
        f"{_escape(home_wins)} win(s), {_escape(away)} recorded {_escape(away_wins)} win(s)"
        f"{draws_text}."
    )
    rows = []
    for match in matches:
        match = _as_dict(match)
        host = _clean(_as_dict(match.get("homeTeam")).get("name"), "Home")
        visitor = _clean(_as_dict(match.get("awayTeam")).get("name"), "Away")
        host_score = _clean(match.get("homeScore"), "?")
        visitor_score = _clean(match.get("awayScore"), "?")
        played_on = _clean(match.get("date"))
        date_text = f" ({_escape(played_on)})" if played_on else ""
        rows.append(
            f"  <li>{_escape(host)} {_escape(host_score)}-{_escape(visitor_score)} "
            f"{_escape(visitor)}{date_text}</li>"
        )
    return f"<h2>Head-to-head</h2>\n<p>{summary}</p>\n<ul>\n" + "\n".join(rows) + "\n</ul>"


def _word_count(content):
    text = html.unescape(re.sub(r"<[^>]+>", " ", content))
    return len(re.findall(r"[A-Za-z0-9']+", text))


def build_article(details, extras=None, event_id=None, mode="demo"):
    """Build a recap payload from event details and optional sub-resources."""
    event = _unwrap_event(details)
    extras = _as_dict(extras)

    home = _team_name(event.get("homeTeam"), "Home Team")
    away = _team_name(event.get("awayTeam"), "Away Team")
    home_score = _score(event.get("homeScore"))
    away_score = _score(event.get("awayScore"))
    scoreline = (
        f"{home_score}-{away_score}" if home_score is not None and away_score is not None else None
    )

    status = _as_dict(event.get("status"))
    status_type = _clean(status.get("type")).lower()
    status_description = _clean(status.get("description"), "Unknown")
    if not isinstance(event.get("status"), dict) and _clean(event.get("status")):
        status_description = _clean(event.get("status"))

    tournament_obj = _as_dict(event.get("tournament"))
    tournament = _clean(tournament_obj.get("name"), "Unknown competition")
    category = _clean(_as_dict(tournament_obj.get("category")).get("name"))
    venue_obj = _as_dict(event.get("venue"))
    venue = ", ".join(
        part for part in (_clean(venue_obj.get("name")), _clean(venue_obj.get("city"))) if part
    )
    round_value = _as_dict(event.get("roundInfo")).get("round")
    if not isinstance(round_value, (int, str)) or not _clean(round_value):
        round_value = None
    tiny_bits = f"in round {_clean(round_value)}" if round_value is not None else ""

    incident_list = _as_list(_as_dict(extras.get("incidents")).get("incidents"))
    context = {
        "home": home,
        "away": away,
        "home_score": home_score,
        "away_score": away_score,
        "scoreline": scoreline,
        "status_type": status_type,
        "status_description": status_description,
        "status_reason": _clean(event.get("statusReason")),
        "tournament": tournament,
        "category": category,
        "venue": venue,
        "kickoff": _format_start(event.get("startTime")),
        "round": round_value,
        "tiny_bits": tiny_bits,
    }

    headline = _build_headline(home, away, scoreline, status_type)
    sections = [
        f"<h1>{_escape(headline)}</h1>",
        f"<p>{_build_lead(context)}</p>",
        _overview_items(context),
        _incidents_section(incident_list, home, away),
        _lineups_section(extras.get("lineups")),
        _managers_section(extras.get("managers")),
        _head_to_head_section(extras.get("h2h"), home, away),
    ]
    data_label = "bundled demo data" if mode == "demo" else "upstream match data"
    sections.append(
        "<p><em>This recap was generated automatically by Live Score API from "
        f"{data_label} using a local template. It is illustrative sample content, "
        "not editorial coverage.</em></p>"
    )
    content = "\n".join(section for section in sections if section)

    resolved_id = event_id if event_id is not None else event.get("id")
    return {
        "eventId": resolved_id,
        "title": headline,
        "format": "html",
        "content": content,
        "wordCount": _word_count(content),
        "generatedBy": "template",
    }
