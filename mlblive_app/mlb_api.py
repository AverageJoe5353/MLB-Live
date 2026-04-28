"""MLB Stats API access and payload parsing."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

from mlblive_app.models import Game, GameDetail, PlayerLine, Standing, TeamDetail, TeamSeason


API_BASE = "https://statsapi.mlb.com/api/v1"
LIVE_API_BASE = "https://statsapi.mlb.com/api/v1.1"
SPORT_ID = 1
SCHEDULE_HYDRATE = "team,linescore,probablePitcher"
TEAM_ABBR_BY_ID = {
    108: "LAA",
    109: "ARI",
    110: "BAL",
    111: "BOS",
    112: "CHC",
    113: "CIN",
    114: "CLE",
    115: "COL",
    116: "DET",
    117: "HOU",
    118: "KC",
    119: "LAD",
    120: "WSH",
    121: "NYM",
    133: "OAK",
    134: "PIT",
    135: "SD",
    136: "SEA",
    137: "SF",
    138: "STL",
    139: "TB",
    140: "TEX",
    141: "TOR",
    142: "MIN",
    143: "PHI",
    144: "ATL",
    145: "CWS",
    146: "MIA",
    147: "NYY",
    158: "MIL",
}
TEAM_DIVISION_BY_ID = {
    108: "AL West",
    109: "NL West",
    110: "AL East",
    111: "AL East",
    112: "NL Central",
    113: "NL Central",
    114: "AL Central",
    115: "NL West",
    116: "AL Central",
    117: "AL West",
    118: "AL Central",
    119: "NL West",
    120: "NL East",
    121: "NL East",
    133: "AL West",
    134: "NL Central",
    135: "NL West",
    136: "AL West",
    137: "NL West",
    138: "NL Central",
    139: "AL East",
    140: "AL West",
    141: "AL East",
    142: "AL Central",
    143: "NL East",
    144: "NL East",
    145: "AL Central",
    146: "NL East",
    147: "AL East",
    158: "NL Central",
}


# Public fetchers used by app state. Keep these small so UI code never needs to
# know the shape of raw MLB Stats API payloads.
def fetch_games(center: date | None = None) -> tuple[list[Game], list[Game], list[Game]]:
    today = center or date.today()
    start = today - timedelta(days=7)
    end = today + timedelta(days=14)
    data = request_json(
        "/schedule",
        {
            "sportId": SPORT_ID,
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "hydrate": SCHEDULE_HYDRATE,
        },
    )

    games = [
        game_from_payload(game)
        for day in data.get("dates", [])
        for game in day.get("games", [])
    ]

    upcoming = sorted(
        (game for game in games if game.abstract_state in {"Preview", "Pre-Game"}),
        key=game_sort_key,
    )[:20]
    live = sorted(
        (game for game in games if game.abstract_state == "Live"),
        key=game_sort_key,
    )
    finals = sorted(
        (game for game in games if game.abstract_state == "Final"),
        key=game_sort_key,
        reverse=True,
    )[:20]
    return upcoming, live, finals


def fetch_game_detail(game_pk: int) -> GameDetail:
    data = request_url_json(f"{LIVE_API_BASE}/game/{game_pk}/feed/live")
    game_data = data.get("gameData", {})
    live_data = data.get("liveData", {})
    boxscore = live_data.get("boxscore", {})
    linescore = live_data.get("linescore", {})
    line_teams = linescore.get("teams", {})
    boxscore_teams = boxscore.get("teams", {})
    game_teams = game_data.get("teams", {})
    away = parse_team_detail(boxscore_teams.get("away", {}), game_teams.get("away", {}), "AWY")
    home = parse_team_detail(boxscore_teams.get("home", {}), game_teams.get("home", {}), "HME")
    venue = game_data.get("venue", {}).get("name", "Unknown venue")
    weather = format_weather(game_data.get("weather", {}))
    status_data = game_data.get("status", {})
    status = status_data.get("detailedState", "Unknown")
    return GameDetail(
        game_pk=game_pk,
        title=f"{away.abbreviation} at {home.abbreviation}",
        status=status,
        venue=venue,
        weather=weather,
        away_abbr=away.abbreviation,
        home_abbr=home.abbreviation,
        away_score=line_teams.get("away", {}).get("runs"),
        home_score=line_teams.get("home", {}).get("runs"),
        away_innings=inning_runs(linescore.get("innings", []), "away"),
        home_innings=inning_runs(linescore.get("innings", []), "home"),
        away_hits=line_teams.get("away", {}).get("hits"),
        home_hits=line_teams.get("home", {}).get("hits"),
        away_errors=line_teams.get("away", {}).get("errors"),
        home_errors=line_teams.get("home", {}).get("errors"),
        inning=linescore.get("currentInning"),
        abstract_state=status_data.get("abstractGameState", "Unknown"),
        away=away,
        home=home,
    )


def fetch_standings(season: int | None = None) -> tuple[Standing, ...]:
    data = request_json(
        "/standings",
        {
            "leagueId": "103,104",
            "season": season or date.today().year,
            "standingsTypes": "regularSeason",
        },
    )
    standings: list[Standing] = []
    for record in data.get("records", []):
        division = record.get("division", {}).get("nameShort") or record.get("division", {}).get("name", "")
        league = record.get("league", {}).get("name", "")
        for team_record in record.get("teamRecords", []):
            team = team_record.get("team", {})
            team_id = team.get("id", 0)
            standings.append(
                Standing(
                    team_id=team_id,
                    team_name=team.get("name", "Unknown Team"),
                    abbreviation=team_abbreviation(team, "TBD"),
                    league=league or TEAM_DIVISION_BY_ID.get(team_id, "")[:2],
                    division=division or TEAM_DIVISION_BY_ID.get(team_id, ""),
                    wins=team_record.get("wins", 0),
                    losses=team_record.get("losses", 0),
                    pct=team_record.get("winningPercentage", ".000"),
                    games_back=team_record.get("divisionGamesBack", "-"),
                    streak=team_record.get("streak", {}).get("streakCode", "-"),
                )
            )
    return tuple(standings)


def fetch_team_season(team_id: int, season: int | None = None) -> TeamSeason:
    year = season or date.today().year
    data = request_json(
        "/schedule",
        {
            "sportId": SPORT_ID,
            "teamId": team_id,
            "season": year,
            "hydrate": SCHEDULE_HYDRATE,
        },
    )
    raw_games = [game for day in data.get("dates", []) for game in day.get("games", [])]
    games = tuple(game_from_payload(game) for game in raw_games)
    team_name, abbreviation = team_identity_from_schedule(raw_games, team_id)
    return TeamSeason(team_id=team_id, team_name=team_name, abbreviation=abbreviation, games=games)


# HTTP helpers.
def request_json(path: str, params: dict[str, str | int]) -> dict:
    query = urllib.parse.urlencode(params)
    url = f"{API_BASE}{path}?{query}"
    return request_url_json(url)


def request_url_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "mlblive-v2/0.1"})
    with urllib.request.urlopen(request, timeout=12) as response:
        return json.loads(response.read().decode("utf-8"))


# Schedule and linescore parsing.
def game_from_payload(payload: dict) -> Game:
    teams = payload.get("teams", {})
    away = teams.get("away", {})
    home = teams.get("home", {})
    away_team = away.get("team", {})
    home_team = home.get("team", {})
    linescore = payload.get("linescore", {})
    line_teams = linescore.get("teams", {})
    away_line = line_teams.get("away", {})
    home_line = line_teams.get("home", {})
    status = payload.get("status", {})
    return Game(
        game_pk=payload.get("gamePk", 0),
        game_date=parse_game_date(payload.get("gameDate")),
        away=away_team.get("name", "Away"),
        away_abbr=team_abbreviation(away_team, "AWY"),
        home=home_team.get("name", "Home"),
        home_abbr=team_abbreviation(home_team, "HME"),
        away_score=away.get("score"),
        home_score=home.get("score"),
        away_innings=inning_runs(linescore.get("innings", []), "away"),
        home_innings=inning_runs(linescore.get("innings", []), "home"),
        away_hits=away_line.get("hits"),
        home_hits=home_line.get("hits"),
        away_errors=away_line.get("errors"),
        home_errors=home_line.get("errors"),
        inning=linescore.get("currentInning"),
        inning_state=linescore.get("inningState", ""),
        balls=linescore.get("balls"),
        strikes=linescore.get("strikes"),
        outs=linescore.get("outs"),
        bases=base_occupancy(linescore),
        status=status.get("detailedState", "Unknown"),
        abstract_state=status.get("abstractGameState", "Unknown"),
    )


def parse_game_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def team_abbreviation(team: dict, fallback: str) -> str:
    team_id = team.get("id")
    if team_id in TEAM_ABBR_BY_ID:
        return TEAM_ABBR_BY_ID[team_id]
    for key in ("abbreviation", "teamCode", "fileCode"):
        value = team.get(key)
        if value:
            return str(value).upper()
    name = team.get("name")
    if not name:
        return fallback
    return "".join(word[0] for word in str(name).split()[:3]).upper() or fallback


def team_identity_from_schedule(games: list[dict], team_id: int) -> tuple[str, str]:
    for game in games:
        for side in ("away", "home"):
            team = game.get("teams", {}).get(side, {}).get("team", {})
            if team.get("id") == team_id:
                return (team.get("name", f"Team {team_id}"), team_abbreviation(team, "TBD"))
    return (f"Team {team_id}", "TBD")


def inning_runs(innings: list[dict], side: str) -> tuple[int | None, ...]:
    runs: list[int | None] = []
    for inning in innings[:9]:
        team_line = inning.get(side, {})
        runs.append(team_line.get("runs"))
    while len(runs) < 9:
        runs.append(None)
    return tuple(runs)


def base_occupancy(linescore: dict) -> tuple[bool, bool, bool]:
    offense = linescore.get("offense", {})
    return (
        bool(offense.get("first")),
        bool(offense.get("second")),
        bool(offense.get("third")),
    )


# Boxscore parsing for game detail, player lines, and stat cards.
def parse_team_detail(payload: dict, team_meta: dict, fallback: str) -> TeamDetail:
    team = team_meta or payload.get("team", {})
    players = payload.get("players", {})
    return TeamDetail(
        name=team.get("name", fallback),
        abbreviation=team_abbreviation(team, fallback),
        batting_order=tuple(parse_player(players, player_id) for player_id in starting_batting_order(payload, players)),
        pitchers=tuple(parse_player(players, player_id) for player_id in payload.get("pitchers", [])),
        batting_totals=format_team_batting(payload.get("teamStats", {}).get("batting", {})),
        pitching_totals=format_team_pitching(payload.get("teamStats", {}).get("pitching", {})),
    )


def starting_batting_order(payload: dict, players: dict) -> tuple[int | str, ...]:
    if payload.get("battingOrder"):
        return tuple(payload.get("battingOrder", ()))

    starters: list[tuple[int, int]] = []
    for player_id in payload.get("batters", []):
        player = players.get(f"ID{player_id}", {})
        order = player.get("battingOrder")
        if isinstance(order, str) and order.isdigit():
            order = int(order)
        if isinstance(order, int) and order % 100 == 0:
            starters.append((order, player_id))
    return tuple(player_id for _order, player_id in sorted(starters))


def parse_player(players: dict, player_id: int) -> PlayerLine:
    player = players.get(f"ID{player_id}", {})
    person = player.get("person", {})
    position = player.get("position", {})
    stats = player.get("stats", {})
    return PlayerLine(
        name=person.get("fullName", f"Player {player_id}"),
        position=position.get("abbreviation", ""),
        batting=format_batting_line(stats.get("batting", {})),
        pitching=format_pitching_line(stats.get("pitching", {})),
        batting_stats=batting_stat_lines(stats.get("batting", {})),
        pitching_stats=pitching_stat_lines(stats.get("pitching", {})),
    )


def format_batting_line(stats: dict) -> str:
    if not stats:
        return ""
    summary = stats.get("summary")
    if summary:
        return str(summary)
    return (
        f"{stats.get('hits', 0)}-{stats.get('atBats', 0)}, "
        f"R {stats.get('runs', 0)}, RBI {stats.get('rbi', 0)}"
    )


def format_pitching_line(stats: dict) -> str:
    if not stats:
        return ""
    summary = stats.get("summary")
    if summary:
        return str(summary)
    innings = stats.get("inningsPitched", "0.0")
    earned = stats.get("earnedRuns", 0)
    strikeouts = stats.get("strikeOuts", 0)
    walks = stats.get("baseOnBalls", 0)
    return f"{innings} IP, {earned} ER, {strikeouts} K, {walks} BB"


def format_team_batting(stats: dict) -> str:
    if not stats:
        return "Batting totals unavailable"
    return (
        f"R {stats.get('runs', 0)}  H {stats.get('hits', 0)}  "
        f"HR {stats.get('homeRuns', 0)}  BB {stats.get('baseOnBalls', 0)}  "
        f"K {stats.get('strikeOuts', 0)}  LOB {stats.get('leftOnBase', 0)}"
    )


def format_team_pitching(stats: dict) -> str:
    if not stats:
        return "Pitching totals unavailable"
    return (
        f"IP {stats.get('inningsPitched', '0.0')}  ER {stats.get('earnedRuns', 0)}  "
        f"H {stats.get('hits', 0)}  BB {stats.get('baseOnBalls', 0)}  "
        f"K {stats.get('strikeOuts', 0)}  P {stats.get('numberOfPitches', stats.get('pitchesThrown', 0))}"
    )


def batting_stat_lines(stats: dict) -> tuple[str, ...]:
    if not stats:
        return ()
    fields = (
        ("Summary", stats.get("summary")),
        ("AB", stats.get("atBats")),
        ("H", stats.get("hits")),
        ("R", stats.get("runs")),
        ("RBI", stats.get("rbi")),
        ("BB", stats.get("baseOnBalls")),
        ("K", stats.get("strikeOuts")),
        ("2B", stats.get("doubles")),
        ("3B", stats.get("triples")),
        ("HR", stats.get("homeRuns")),
        ("SB", stats.get("stolenBases")),
        ("LOB", stats.get("leftOnBase")),
    )
    return stat_lines(fields)


def pitching_stat_lines(stats: dict) -> tuple[str, ...]:
    if not stats:
        return ()
    fields = (
        ("Summary", stats.get("summary")),
        ("IP", stats.get("inningsPitched")),
        ("Pitches", stats.get("numberOfPitches", stats.get("pitchesThrown"))),
        ("Strikes", stats.get("strikes")),
        ("Balls", stats.get("balls")),
        ("H", stats.get("hits")),
        ("R", stats.get("runs")),
        ("ER", stats.get("earnedRuns")),
        ("BB", stats.get("baseOnBalls")),
        ("K", stats.get("strikeOuts")),
        ("HR", stats.get("homeRuns")),
        ("BF", stats.get("battersFaced")),
    )
    return stat_lines(fields)


def stat_lines(fields: tuple[tuple[str, object], ...]) -> tuple[str, ...]:
    return tuple(f"{label}: {value}" for label, value in fields if value not in (None, ""))


def format_weather(weather: dict) -> str:
    if not weather:
        return "Weather unavailable"
    parts = [
        str(weather.get("condition", "")).strip(),
        str(weather.get("temp", "")).strip(),
        str(weather.get("wind", "")).strip(),
    ]
    return " | ".join(part for part in parts if part) or "Weather unavailable"


def game_sort_key(game: Game) -> datetime:
    return game.game_date or datetime.min.replace(tzinfo=timezone.utc)
