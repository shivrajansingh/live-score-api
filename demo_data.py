"""Bundled demo fixtures for Live Score API.

Every team, player, coach, venue and result in this module is fictional. The
fixtures let the API run anywhere (including Vercel) without credentials or a
third-party data source.
"""

import copy
import random
from datetime import date, datetime, time, timedelta, timezone

from errors import NotFoundError

SOURCE = "demo"

PLAYER_NAMES = [
    "Jordan Lee",
    "Casey Taylor",
    "Riley Bennett",
    "Morgan Ellis",
    "Avery Brooks",
    "Quinn Harper",
    "Rowan Blake",
    "Skyler Reed",
    "Jamie Collins",
    "Drew Foster",
    "Parker Hayes",
    "Emerson Gray",
    "Finley Ward",
    "Sage Mitchell",
    "Taylor Brooks",
    "Jordan Patel",
    "Casey Nguyen",
    "Riley Okafor",
    "Morgan Silva",
    "Avery Chen",
    "Quinn Martinez",
    "Rowan Kim",
    "Skyler Johnson",
    "Jamie Rivera",
    "Drew Osei",
    "Parker Novak",
    "Emerson Diaz",
    "Finley Costa",
    "Sage Turner",
    "Taylor Ito",
]

COACH_NAMES = [
    "Alex Carter",
    "Jamie Hughes",
    "Robin Whitfield",
    "Dana Lawson",
    "Terry Okafor",
    "Sam Bennett",
]

TEAMS = {
    101: {
        "id": 101,
        "name": "Northbridge FC",
        "shortName": "NBR",
        "country": {"name": "Exampleland"},
    },
    102: {
        "id": 102,
        "name": "Riverside United",
        "shortName": "RIV",
        "country": {"name": "Exampleland"},
    },
    103: {
        "id": 103,
        "name": "Lakeside Athletic",
        "shortName": "LAK",
        "country": {"name": "Sampleland"},
    },
    104: {
        "id": 104,
        "name": "Hillcrest Rovers",
        "shortName": "HIL",
        "country": {"name": "Sampleland"},
    },
    201: {
        "id": 201,
        "name": "Harbor City Hawks",
        "shortName": "HCH",
        "country": {"name": "Exampleland"},
    },
    202: {
        "id": 202,
        "name": "Meadowbrook Bears",
        "shortName": "MBB",
        "country": {"name": "Exampleland"},
    },
    203: {
        "id": 203,
        "name": "Summit Peak",
        "shortName": "SUM",
        "country": {"name": "Sampleland"},
    },
    204: {
        "id": 204,
        "name": "Valley Vipers",
        "shortName": "VAL",
        "country": {"name": "Sampleland"},
    },
}

TOURNAMENTS = {
    10: {
        "id": 10,
        "name": "Example Premier League",
        "category": {"name": "Exampleland"},
    },
    20: {
        "id": 20,
        "name": "Sampleland Championship",
        "category": {"name": "Sampleland"},
    },
    30: {
        "id": 30,
        "name": "Example Basketball League",
        "category": {"name": "Exampleland"},
    },
}

SPORTS = [
    {"id": 1, "slug": "football", "name": "Football", "eventCount": 4},
    {"id": 2, "slug": "basketball", "name": "Basketball", "eventCount": 2},
]

EVENT_TEMPLATES = [
    {
        "id": 1001,
        "sport": "football",
        "homeTeam": 101,
        "awayTeam": 102,
        "homeScore": 2,
        "awayScore": 1,
        "status": {"code": 100, "type": "finished", "description": "Ended"},
        "winnerCode": 1,
        "kickoff": "14:00",
        "roundInfo": {"round": 12},
        "tournament": 10,
        "venue": {"name": "Example Arena", "city": "Sample City"},
    },
    {
        "id": 1002,
        "sport": "football",
        "homeTeam": 103,
        "awayTeam": 104,
        "homeScore": 0,
        "awayScore": 0,
        "status": {"code": 0, "type": "notstarted", "description": "Not started"},
        "winnerCode": 0,
        "kickoff": "17:30",
        "roundInfo": {"round": 12},
        "tournament": 10,
        "venue": {"name": "Lakeside Park", "city": "Sample City"},
    },
    {
        "id": 1003,
        "sport": "football",
        "homeTeam": 102,
        "awayTeam": 103,
        "homeScore": 1,
        "awayScore": 0,
        "status": {"code": 6, "type": "inprogress", "description": "1st half"},
        "winnerCode": 0,
        "kickoff": "19:45",
        "roundInfo": {"round": 13},
        "tournament": 20,
        "venue": {"name": "Riverside Stadium", "city": "Sample City"},
        "time": {"minute": 34},
    },
    {
        "id": 1004,
        "sport": "football",
        "homeTeam": 104,
        "awayTeam": 101,
        "homeScore": 0,
        "awayScore": 0,
        "status": {"code": 70, "type": "postponed", "description": "Postponed"},
        "statusReason": "Postponed due to a waterlogged pitch.",
        "winnerCode": 0,
        "kickoff": "20:00",
        "roundInfo": {"round": 13},
        "tournament": 20,
        "venue": {"name": "Hillcrest Ground", "city": "Example City"},
    },
    {
        "id": 2001,
        "sport": "basketball",
        "homeTeam": 201,
        "awayTeam": 202,
        "homeScore": 58,
        "awayScore": 54,
        "status": {"code": 28, "type": "inprogress", "description": "3rd quarter"},
        "winnerCode": 0,
        "kickoff": "19:00",
        "roundInfo": {"round": 18},
        "tournament": 30,
        "venue": {"name": "Harbor Arena", "city": "Sample City"},
    },
    {
        "id": 2002,
        "sport": "basketball",
        "homeTeam": 203,
        "awayTeam": 204,
        "homeScore": 101,
        "awayScore": 97,
        "status": {"code": 100, "type": "finished", "description": "Ended"},
        "winnerCode": 1,
        "kickoff": "20:30",
        "roundInfo": {"round": 18},
        "tournament": 30,
        "venue": {"name": "Summit Hall", "city": "Example City"},
    },
]

INCIDENTS = {
    1001: [
        {
            "id": 1,
            "type": "goal",
            "minute": 12,
            "teamSide": "home",
            "player": "Jordan Lee",
            "assist": "Casey Taylor",
            "description": "Goal! Jordan Lee opens the scoring for Northbridge FC.",
        },
        {
            "id": 2,
            "type": "yellow-card",
            "minute": 27,
            "teamSide": "away",
            "player": "Avery Brooks",
            "description": "Yellow card for Avery Brooks (Riverside United).",
        },
        {
            "id": 3,
            "type": "goal",
            "minute": 41,
            "teamSide": "away",
            "player": "Quinn Harper",
            "description": "Goal! Quinn Harper equalises for Riverside United.",
        },
        {
            "id": 4,
            "type": "goal",
            "minute": 63,
            "teamSide": "home",
            "player": "Rowan Blake",
            "assist": "Jordan Lee",
            "description": "Goal! Rowan Blake restores the lead for Northbridge FC.",
        },
    ],
    1002: [],
    1003: [
        {
            "id": 1,
            "type": "goal",
            "minute": 22,
            "teamSide": "home",
            "player": "Quinn Harper",
            "assist": "Avery Brooks",
            "description": "Goal! Quinn Harper gives Riverside United the lead.",
        },
        {
            "id": 2,
            "type": "yellow-card",
            "minute": 30,
            "teamSide": "away",
            "player": "Jamie Collins",
            "description": "Yellow card for Jamie Collins (Lakeside Athletic).",
        },
    ],
    1004: [],
    2001: [
        {
            "id": 1,
            "type": "three-pointer",
            "clock": "Q1 08:42",
            "teamSide": "home",
            "player": "Jordan Lee",
            "description": "Jordan Lee knocks down a three-pointer for Harbor City Hawks.",
        },
        {
            "id": 2,
            "type": "dunk",
            "clock": "Q2 03:15",
            "teamSide": "away",
            "player": "Parker Hayes",
            "description": "Parker Hayes finishes a fast break with a dunk for Meadowbrook Bears.",
        },
    ],
    2002: [
        {
            "id": 1,
            "type": "three-pointer",
            "clock": "Q4 01:02",
            "teamSide": "home",
            "player": "Finley Ward",
            "description": "Finley Ward hits a three-pointer for Summit Peak.",
        },
        {
            "id": 2,
            "type": "buzzer-beater",
            "clock": "Q4 00:00",
            "teamSide": "home",
            "player": "Sage Mitchell",
            "description": "Sage Mitchell beats the buzzer for Summit Peak.",
        },
    ],
}

EVENTS_BY_ID = {event["id"]: event for event in EVENT_TEMPLATES}
SPORT_BY_SLUG = {sport["slug"]: sport for sport in SPORTS}
EVENT_IDS_BY_SPORT = {
    sport["slug"]: [event["id"] for event in EVENT_TEMPLATES if event["sport"] == sport["slug"]]
    for sport in SPORTS
}
TEAM_IDS_BY_SPORT = {
    "football": [101, 102, 103, 104],
    "basketball": [201, 202, 203, 204],
}

HIGHLIGHT_TYPES = {"goal", "three-pointer", "dunk", "buzzer-beater"}
INCIDENT_LABELS = {
    "goal": "Goal",
    "yellow-card": "Yellow card",
    "red-card": "Red card",
    "three-pointer": "Three-pointer",
    "dunk": "Dunk",
    "buzzer-beater": "Buzzer-beater",
}


def _iso_z(value):
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today():
    return datetime.now(timezone.utc).date()


def _start_datetime(event, day=None):
    hours, minutes = (int(part) for part in event["kickoff"].split(":"))
    return datetime.combine(day or _today(), time(hour=hours, minute=minutes), tzinfo=timezone.utc)


def _has_started(event):
    return event["status"]["type"] in {"finished", "inprogress"}


def _coach_for(team_id):
    rng = random.Random(team_id * 17 + 3)
    return COACH_NAMES[rng.randrange(len(COACH_NAMES))]


def _coaches_for(home_id, away_id):
    home_coach = _coach_for(home_id)
    away_coach = _coach_for(away_id)
    if away_coach == home_coach:
        index = COACH_NAMES.index(away_coach)
        away_coach = COACH_NAMES[(index + 1) % len(COACH_NAMES)]
    return home_coach, away_coach


def _lineup_for(team_id, sport):
    team = TEAMS[team_id]
    rng = random.Random(team_id * 131 + 7)
    if sport == "basketball":
        positions = ["G", "G", "F", "F", "C"]
        sub_positions = ["G", "G", "F", "F", "C"]
        formations = ["Starting five"]
        squad_size = 10
    else:
        positions = ["GK", "DF", "DF", "DF", "DF", "MF", "MF", "MF", "FW", "FW", "FW"]
        sub_positions = ["GK", "DF", "MF", "FW", "FW"]
        formations = ["4-3-3", "4-2-3-1", "3-5-2"]
        squad_size = 16
    names = rng.sample(PLAYER_NAMES, squad_size)
    starters = [
        {
            "id": team_id * 100 + index + 1,
            "name": names[index],
            "position": position,
            "shirtNumber": index + 1,
        }
        for index, position in enumerate(positions)
    ]
    substitutes = [
        {
            "id": team_id * 100 + len(positions) + index + 1,
            "name": names[len(positions) + index],
            "position": sub_positions[index],
            "shirtNumber": len(positions) + index + 1,
        }
        for index in range(len(sub_positions))
    ]
    return {
        "team": team["name"],
        "formation": rng.choice(formations),
        "coach": _coach_for(team_id),
        "starters": starters,
        "substitutes": substitutes,
    }


def _incidents(event):
    return copy.deepcopy(INCIDENTS.get(event["id"], []))


def _lineups(event):
    started = _has_started(event)
    home = _lineup_for(event["homeTeam"], event["sport"])
    away = _lineup_for(event["awayTeam"], event["sport"])
    home["coach"], away["coach"] = _coaches_for(event["homeTeam"], event["awayTeam"])
    if not started:
        for side in (home, away):
            side["starters"] = []
            side["substitutes"] = []
    return {"confirmed": started, "home": home, "away": away}


def _statistics(event):
    if not _has_started(event):
        return []
    rng = random.Random(event["id"] * 71)
    if event["sport"] == "basketball":
        group_name = "Team statistics"
        items = [
            {
                "name": "Field goal percentage",
                "home": f"{rng.randint(42, 53)}%",
                "away": f"{rng.randint(40, 52)}%",
            },
            {
                "name": "Three-pointers made",
                "home": rng.randint(6, 16),
                "away": rng.randint(5, 15),
            },
            {"name": "Rebounds", "home": rng.randint(34, 52), "away": rng.randint(32, 50)},
            {"name": "Assists", "home": rng.randint(18, 30), "away": rng.randint(16, 28)},
            {"name": "Turnovers", "home": rng.randint(8, 17), "away": rng.randint(8, 17)},
        ]
    else:
        group_name = "Match statistics"
        possession_home = rng.randint(42, 58)
        shots_home = rng.randint(9, 17)
        shots_away = rng.randint(7, 16)
        items = [
            {
                "name": "Ball possession",
                "home": f"{possession_home}%",
                "away": f"{100 - possession_home}%",
            },
            {"name": "Total shots", "home": shots_home, "away": shots_away},
            {
                "name": "Shots on target",
                "home": rng.randint(2, min(shots_home, 8)),
                "away": rng.randint(2, min(shots_away, 8)),
            },
            {"name": "Corners", "home": rng.randint(2, 9), "away": rng.randint(1, 8)},
            {"name": "Fouls", "home": rng.randint(6, 15), "away": rng.randint(6, 15)},
            {"name": "Offsides", "home": rng.randint(0, 4), "away": rng.randint(0, 4)},
        ]
    return [{"period": "ALL", "groups": [{"groupName": group_name, "statisticsItems": items}]}]


def _best_players(event):
    result = {"home": [], "away": []}
    if not _has_started(event):
        return result
    for side_index, side in enumerate(("home", "away")):
        lineup = _lineup_for(event[f"{side}Team"], event["sport"])
        rng = random.Random(event["id"] * 31 + side_index)
        starters = lineup["starters"]
        picks = rng.sample(starters, k=min(3, len(starters)))
        players = [
            {
                "player": {
                    "id": player["id"],
                    "name": player["name"],
                    "position": player["position"],
                    "teamSide": side,
                },
                "rating": round(rng.uniform(6.8, 9.4), 1),
            }
            for player in picks
        ]
        players.sort(key=lambda item: item["rating"], reverse=True)
        result[side] = players
    return result


def _head_to_head(event):
    home_team = TEAMS[event["homeTeam"]]
    away_team = TEAMS[event["awayTeam"]]
    tournament_name = TOURNAMENTS[event["tournament"]]["name"]
    rng = random.Random(event["homeTeam"] * 1009 + event["awayTeam"])
    today = _today()
    basketball = event["sport"] == "basketball"
    duel = {"homeWins": 0, "draws": 0, "awayWins": 0}
    matches = []
    for index in range(4):
        day = today - timedelta(days=60 * (index + 1) + rng.randint(0, 20))
        home_score = rng.randint(84, 118) if basketball else rng.randint(0, 3)
        away_score = rng.randint(84, 118) if basketball else rng.randint(0, 3)
        while basketball and away_score == home_score:
            away_score = rng.randint(84, 118)
        if home_score > away_score:
            duel["homeWins"] += 1
        elif home_score < away_score:
            duel["awayWins"] += 1
        else:
            duel["draws"] += 1
        if index % 2 == 0:
            host, visitor = home_team, away_team
            host_score, visitor_score = home_score, away_score
        else:
            host, visitor = away_team, home_team
            host_score, visitor_score = away_score, home_score
        matches.append(
            {
                "id": 9000 + index,
                "date": day.isoformat(),
                "homeTeam": {"id": host["id"], "name": host["name"]},
                "awayTeam": {"id": visitor["id"], "name": visitor["name"]},
                "homeScore": host_score,
                "awayScore": visitor_score,
                "tournament": {"name": tournament_name},
            }
        )
    return {"teamDuel": duel, "events": matches}


def _form(team_id, sport, event_id):
    rng = random.Random(team_id * 37 + event_id)
    pool = [candidate for candidate in TEAM_IDS_BY_SPORT[sport] if candidate != team_id]
    today = _today()
    form = []
    for index in range(5):
        opponent = TEAMS[rng.choice(pool)]
        if sport == "basketball":
            goals_for = rng.randint(84, 120)
            goals_against = rng.randint(84, 120)
            if goals_for == goals_against:
                goals_for += 2
        else:
            goals_for = rng.randint(0, 4)
            goals_against = rng.randint(0, 4)
        if goals_for > goals_against:
            result = "W"
        elif goals_for < goals_against:
            result = "L"
        else:
            result = "D"
        played_on = today - timedelta(days=7 * (index + 1) + rng.randint(0, 2))
        form.append(
            {
                "date": played_on.isoformat(),
                "opponent": opponent["name"],
                "home": index % 2 == 0,
                "score": f"{goals_for}-{goals_against}",
                "result": result,
            }
        )
    return form


def _pregame_form(event):
    return {
        "home": _form(event["homeTeam"], event["sport"], event["id"]),
        "away": _form(event["awayTeam"], event["sport"], event["id"]),
    }


def _managers(event):
    home = TEAMS[event["homeTeam"]]
    away = TEAMS[event["awayTeam"]]
    home_coach, away_coach = _coaches_for(home["id"], away["id"])
    return {
        "home": {"name": home_coach, "nationality": home["country"]["name"]},
        "away": {"name": away_coach, "nationality": away["country"]["name"]},
    }


def _highlights(event):
    items = []
    for incident in INCIDENTS.get(event["id"], []):
        if incident.get("type") not in HIGHLIGHT_TYPES:
            continue
        entry = {
            "id": f"hl-{event['id']}-{incident['id']}",
            "type": incident["type"],
            "title": incident.get("description")
            or INCIDENT_LABELS.get(incident["type"], "Highlight"),
            "teamSide": incident.get("teamSide"),
            "player": incident.get("player"),
            "url": None,
        }
        if "minute" in incident:
            entry["minute"] = incident["minute"]
        if "clock" in incident:
            entry["clock"] = incident["clock"]
        items.append(entry)
    return items


def _meta(event):
    rng = random.Random(event["id"] * 13)
    started = _has_started(event)
    updated_at = _start_datetime(event) + timedelta(hours=2 if started else 0)
    return {
        "eventId": event["id"],
        "sport": event["sport"],
        "venue": copy.deepcopy(event["venue"]),
        "attendance": rng.randint(8000, 26000) if started else None,
        "updatedAt": _iso_z(updated_at),
        "dataSource": "bundled-demo-fixtures",
    }


RESOURCE_BUILDERS = {
    "incidents": lambda event: {"incidents": _incidents(event)},
    "lineups": _lineups,
    "statistics": lambda event: {"statistics": _statistics(event)},
    "h2h": _head_to_head,
    "best-players": lambda event: {"bestPlayers": _best_players(event)},
    "pregame-form": _pregame_form,
    "managers": _managers,
    "highlights": lambda event: {"highlights": _highlights(event)},
    "meta": _meta,
}


def _get_event(event_id):
    try:
        key = int(event_id)
    except (TypeError, ValueError):
        raise NotFoundError(f"Event '{event_id}' was not found.") from None
    event = EVENTS_BY_ID.get(key)
    if event is None:
        raise NotFoundError(f"Event '{event_id}' was not found.")
    return event


def _resolve_sport(sport):
    key = str(sport).strip().lower()
    for item in SPORTS:
        if key in {item["slug"], str(item["id"])}:
            return item
    available = ", ".join(item["slug"] for item in SPORTS)
    raise NotFoundError(f"Sport '{sport}' was not found. Demo sports: {available}.")


def list_sports():
    return [copy.deepcopy(item) for item in SPORTS]


def _summary(event, day):
    start = _start_datetime(event, day)
    tournament = TOURNAMENTS[event["tournament"]]
    home = TEAMS[event["homeTeam"]]
    away = TEAMS[event["awayTeam"]]
    item = {
        "id": event["id"],
        "startTimestamp": int(start.timestamp()),
        "startTime": _iso_z(start),
        "status": event["status"]["description"],
        "statusCode": event["status"]["code"],
        "statusType": event["status"]["type"],
        "winnerCode": event["winnerCode"],
        "homeTeam": {
            "id": home["id"],
            "name": home["name"],
            "shortName": home["shortName"],
            "countryName": home["country"]["name"],
        },
        "awayTeam": {
            "id": away["id"],
            "name": away["name"],
            "shortName": away["shortName"],
            "countryName": away["country"]["name"],
        },
        "homeScore": event["homeScore"],
        "awayScore": event["awayScore"],
        "roundInfo": copy.deepcopy(event["roundInfo"]),
        "tournament": {
            "id": tournament["id"],
            "name": tournament["name"],
            "categoryName": tournament["category"]["name"],
        },
    }
    if "time" in event:
        item["time"] = copy.deepcopy(event["time"])
    if "statusReason" in event:
        item["statusReason"] = event["statusReason"]
    return item


def scheduled_events(sport, date_str):
    info = _resolve_sport(sport)
    day = date.fromisoformat(date_str)
    events = [
        _summary(EVENTS_BY_ID[event_id], day) for event_id in EVENT_IDS_BY_SPORT[info["slug"]]
    ]
    return {
        "source": SOURCE,
        "sport": {"id": info["id"], "slug": info["slug"], "name": info["name"]},
        "date": day.isoformat(),
        "events": events,
    }


def event_details(event_id):
    event = _get_event(event_id)
    start = _start_datetime(event)
    sport = SPORT_BY_SLUG[event["sport"]]
    details = {
        "id": event["id"],
        "sport": {"id": sport["id"], "slug": sport["slug"], "name": sport["name"]},
        "startTimestamp": int(start.timestamp()),
        "startTime": _iso_z(start),
        "status": copy.deepcopy(event["status"]),
        "winnerCode": event["winnerCode"],
        "homeTeam": copy.deepcopy(TEAMS[event["homeTeam"]]),
        "awayTeam": copy.deepcopy(TEAMS[event["awayTeam"]]),
        "homeScore": event["homeScore"],
        "awayScore": event["awayScore"],
        "roundInfo": copy.deepcopy(event["roundInfo"]),
        "tournament": copy.deepcopy(TOURNAMENTS[event["tournament"]]),
        "venue": copy.deepcopy(event["venue"]),
    }
    if "time" in event:
        details["time"] = copy.deepcopy(event["time"])
    if "statusReason" in event:
        details["statusReason"] = event["statusReason"]
    return {"source": SOURCE, "event": details}


def event_resource(event_id, resource):
    builder = RESOURCE_BUILDERS.get(resource)
    if builder is None:
        raise NotFoundError("The requested event resource was not found.")
    event = _get_event(event_id)
    payload = builder(event)
    return {"source": SOURCE, "eventId": event["id"], **payload}
