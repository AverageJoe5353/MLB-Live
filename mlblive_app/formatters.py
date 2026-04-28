"""Display-focused formatting helpers."""

from __future__ import annotations

from mlblive_app.models import Game, GameDetail, PlayerLine, Standing, TeamDetail


DetailRow = tuple[str, PlayerLine | None]


# Shared game and scoreboard labels used by the main lists and detail panels.
def format_score(away_score: int | None, home_score: int | None) -> str:
    if away_score is None or home_score is None:
        return ""
    return f"{away_score} - {home_score}"


def format_stat(value: int | None) -> str:
    return "-" if value is None else str(value)


def matchup(game: Game) -> str:
    score = format_score(game.away_score, game.home_score)
    if score:
        return f"{game.away_abbr} {score} {game.home_abbr}"
    return f"{game.away_abbr} @ {game.home_abbr}"


def inning_label(game: Game) -> str:
    if game.inning is None:
        return game.status
    state = game.inning_state or "Inning"
    if state.lower().startswith("top"):
        return f"Top {game.inning}"
    if state.lower().startswith("bottom"):
        return f"Bot {game.inning}"
    if state.lower().startswith("middle"):
        return f"Mid {game.inning}"
    if state.lower().startswith("end"):
        return f"End {game.inning}"
    return f"{state} {game.inning}"


def count_label(game: Game) -> str:
    balls = 0 if game.balls is None else game.balls
    strikes = 0 if game.strikes is None else game.strikes
    return f"Count {balls}-{strikes}"


def outs_indicator(game: Game) -> str:
    outs = 0 if game.outs is None else min(max(game.outs, 0), 3)
    filled = "●" * outs
    empty = "○" * (3 - outs)
    return f"Outs {filled}{empty}"


def bases_indicator_lines(game: Game) -> str:
    first, second, third = game.bases
    loaded = "◆"
    empty = "◇"
    second_marker = loaded if second else empty
    third_marker = loaded if third else empty
    first_marker = loaded if first else empty
    return f"1B{first_marker} 2B{second_marker} 3B{third_marker}"


def time_label(game: Game) -> str:
    if game.game_date is None:
        return game.status
    local_time = game.game_date.astimezone()
    return local_time.strftime("%a %b %-d, %-I:%M %p")


def scoreboard_summary(game: Game, max_width: int) -> str:
    score = format_score(game.away_score, game.home_score) or "0 - 0"
    text = f"> {game.away_abbr} {score} {game.home_abbr} | {inning_label(game)}"
    return text[:max_width]


def box_score_header() -> str:
    innings = " ".join(f"{inning:>2}" for inning in range(1, 10))
    return f"{'TEAM':<5} {innings}  R  H  E"


def scoreboard_line(
    team: str,
    innings: tuple[int | None, ...],
    runs: int | None,
    hits: int | None,
    errors: int | None,
) -> str:
    inning_runs = " ".join(f"{format_stat(run):>2}" for run in innings[:9])
    return f"{team:<5} {inning_runs} {format_stat(runs):>2} {format_stat(hits):>2} {format_stat(errors):>2}"


# Standings and team-season menu text.
def game_details(game: Game) -> str:
    score = format_score(game.away_score, game.home_score) or "No score yet"
    return (
        f"Selected: {game.away_abbr} at {game.home_abbr} | {score} | "
        f"{inning_label(game)} | {game.status} | gamePk {game.game_pk}"
    )


def standing_line(standing: Standing) -> str:
    record = f"{standing.wins}-{standing.losses}"
    return (
        f"{standing.abbreviation:<4} {standing.team_name:<24} "
        f"{standing.division:<8} {record:>7} {standing.pct:>5} "
        f"GB {standing.games_back:>5}  {standing.streak:>4}"
    )


def league_label(league: str) -> str:
    if league in {"AL", "American League"}:
        return "American League"
    if league in {"NL", "National League"}:
        return "National League"
    return league or "League"


def season_game_line(game: Game) -> str:
    score = format_score(game.away_score, game.home_score)
    matchup_text = f"{game.away_abbr} {score} {game.home_abbr}" if score else f"{game.away_abbr} @ {game.home_abbr}"
    return f"{time_label(game):<20} {matchup_text:<18} {game.status}"


# Game detail view rows. Player rows keep the PlayerLine beside the text so the
# renderer can highlight and open the selected player's stat card.
def detail_lines(detail: GameDetail) -> list[str]:
    return [line for line, _player in detail_rows(detail)]


def detail_rows(detail: GameDetail) -> list[DetailRow]:
    rows: list[DetailRow] = [
        (f"{detail.title}  |  {detail.status}", None),
        (f"Venue: {detail.venue}", None),
        (f"Weather: {detail.weather}", None),
        ("", None),
    ]
    rows.extend(team_detail_rows(detail.away))
    rows.append(("", None))
    rows.extend(team_detail_rows(detail.home))
    return rows


def team_detail_lines(team: TeamDetail) -> list[str]:
    return [line for line, _player in team_detail_rows(team)]


def team_detail_rows(team: TeamDetail) -> list[DetailRow]:
    rows: list[DetailRow] = [
        (f"{team.abbreviation} - {team.name}", None),
        (f"Batting:  {team.batting_totals}", None),
        (f"Pitching: {team.pitching_totals}", None),
        ("Batting Order", None),
    ]
    rows.extend(player_rows(team.batting_order, include_batting=True))
    rows.append(("Pitchers", None))
    rows.extend(player_rows(team.pitchers, include_pitching=True))
    return rows


def player_lines(
    players: tuple[PlayerLine, ...],
    *,
    include_batting: bool = False,
    include_pitching: bool = False,
) -> list[str]:
    if not players:
        return ["  No players listed"]
    return [line for line, _player in player_rows(players, include_batting=include_batting, include_pitching=include_pitching)]


def player_rows(
    players: tuple[PlayerLine, ...],
    *,
    include_batting: bool = False,
    include_pitching: bool = False,
) -> list[DetailRow]:
    if not players:
        return [("  No players listed", None)]
    lines: list[str] = []
    rows: list[DetailRow] = []
    for index, player in enumerate(players, start=1):
        stat = ""
        if include_batting:
            stat = player.batting
        elif include_pitching:
            stat = player.pitching
        position = f" {player.position}" if player.position else ""
        rows.append((f"  {index:>2}. {player.name}{position:<4} {stat}".rstrip(), player))
    return rows


def selectable_players(detail: GameDetail) -> list[PlayerLine]:
    return [player for _line, player in detail_rows(detail) if player is not None]


def selected_player_row_index(detail: GameDetail, selected_player: PlayerLine | None) -> int | None:
    if selected_player is None:
        return None
    for index, (_line, player) in enumerate(detail_rows(detail)):
        if player is selected_player:
            return index
    return None


# Player stat card text.
def player_stat_lines(player: PlayerLine) -> list[str]:
    lines = [f"{player.name} {player.position}".rstrip(), ""]
    if player.batting_stats:
        lines.append("Batting")
        lines.extend(f"  {line}" for line in player.batting_stats)
    if player.pitching_stats:
        if len(lines) > 2:
            lines.append("")
        lines.append("Pitching")
        lines.extend(f"  {line}" for line in player.pitching_stats)
    if not player.batting_stats and not player.pitching_stats:
        lines.append("No game stats available")
    return lines
