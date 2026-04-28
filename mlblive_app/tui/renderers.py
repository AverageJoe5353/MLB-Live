"""Curses renderers for app sections."""

from __future__ import annotations

import curses

from mlblive_app import formatters
from mlblive_app.models import Game, GameDetail, PlayerLine, Section, Standing, TeamSeason
from mlblive_app.state import keep_cursor_visible
from mlblive_app.tui.drawing import draw_border, safe_addstr
from mlblive_app.tui.layout import Bounds
from mlblive_app.tui.style import COLOR_ACTIVE, COLOR_DEFAULT, COLOR_MUTED, LAYOUT, color, team_color


HELP_TEXT = "Tab: menu  Left/Right: section  Arrows: scroll/select  Enter: open  Esc: back  r: refresh  q: quit"
TAB_TITLES = ("Games", "Standings", "Postseason")


# Top status bar and high-level menu sections.
def draw_status(screen: curses.window, message: str, active_tab: int = 0) -> None:
    height, width = screen.getmaxyx()
    safe_addstr(screen, 0, 1, "MLB Live", curses.A_BOLD | color(COLOR_ACTIVE))
    cursor = 12
    for index, title in enumerate(TAB_TITLES):
        attr = curses.A_REVERSE | curses.A_BOLD if index == active_tab else curses.A_BOLD
        safe_addstr(screen, 0, cursor, f" {title} ", attr | color(COLOR_ACTIVE if index == active_tab else COLOR_DEFAULT))
        cursor += len(title) + 3
    safe_addstr(screen, 1, 1, HELP_TEXT, color(COLOR_MUTED))
    safe_addstr(screen, height - 1, 1, message.ljust(max(0, width - 2)), color(COLOR_MUTED))


def draw_list_section(
    screen: curses.window,
    section: Section,
    bounds: Bounds,
    active: bool,
) -> None:
    if bounds.height < 4 or bounds.width < 12:
        return

    window = curses.newwin(bounds.height, bounds.width, bounds.y, bounds.x)
    title_attr = curses.A_BOLD | color(COLOR_ACTIVE if active else COLOR_DEFAULT)
    border_attr = color(COLOR_ACTIVE if active else COLOR_DEFAULT)
    draw_border(window, border_attr)
    safe_addstr(window, 0, 2, f" {section.title} ", title_attr)

    visible_slots = max(1, (bounds.height - 3) // LAYOUT.compact_list_row_height)
    keep_cursor_visible(section, visible_slots)

    if not section.games:
        safe_addstr(window, 2, 2, "No games found", color(COLOR_MUTED))
        window.noutrefresh()
        return

    visible_games = section.games[section.scroll : section.scroll + visible_slots]
    for row, game in enumerate(visible_games):
        index = section.scroll + row
        is_selected = active and index == section.cursor
        attr = curses.A_REVERSE if is_selected else curses.A_NORMAL
        line = 1 + row * LAYOUT.compact_list_row_height
        draw_matchup(window, line, 2, game, attr)
        safe_addstr(window, line + 1, 4, formatters.time_label(game), color(COLOR_MUTED))

    draw_footer(window, section)
    window.noutrefresh()


def draw_matchup(window: curses.window, y: int, x: int, game: Game, attr: int = 0) -> None:
    score = formatters.format_score(game.away_score, game.home_score)
    safe_addstr(window, y, x, game.away_abbr, attr | curses.A_BOLD | team_color(game.away_abbr))
    cursor = x + len(game.away_abbr) + 1
    if score:
        safe_addstr(window, y, cursor, score, attr)
        cursor += len(score) + 1
    else:
        safe_addstr(window, y, cursor, "@", attr)
        cursor += 2
    safe_addstr(window, y, cursor, game.home_abbr, attr | curses.A_BOLD | team_color(game.home_abbr))
    cursor += len(game.home_abbr) + 2
    safe_addstr(window, y, cursor, game.status, attr)


def draw_live_section(
    screen: curses.window,
    section: Section,
    bounds: Bounds,
    active: bool,
) -> None:
    if bounds.height < 6 or bounds.width < 24:
        return

    window = curses.newwin(bounds.height, bounds.width, bounds.y, bounds.x)
    title_attr = curses.A_BOLD | color(COLOR_ACTIVE if active else COLOR_DEFAULT)
    border_attr = color(COLOR_ACTIVE if active else COLOR_DEFAULT)
    draw_border(window, border_attr)
    safe_addstr(window, 0, 2, f" {section.title} ", title_attr)

    visible_slots = max(1, (bounds.height - 4) // LAYOUT.live_scoreboard_height)
    keep_cursor_visible(section, visible_slots)

    if not section.games:
        safe_addstr(window, 3, 3, "No games live right now", color(COLOR_MUTED))
        window.noutrefresh()
        return

    visible_games = section.games[section.scroll : section.scroll + visible_slots]
    for row, game in enumerate(visible_games):
        index = section.scroll + row
        top = 2 + row * LAYOUT.live_scoreboard_height
        is_selected = active and index == section.cursor
        header_attr = curses.A_BOLD | color(COLOR_ACTIVE)
        if is_selected:
            header_attr |= curses.A_REVERSE
        safe_addstr(window, top, 2, " " * max(0, bounds.width - 4), header_attr)
        safe_addstr(window, top, 3, formatters.scoreboard_summary(game, bounds.width - 6), header_attr)
        draw_box_score(window, game, top + 1, 4)
        safe_addstr(window, top + 6, 4, f"{formatters.count_label(game)}   {formatters.outs_indicator(game)}", color(COLOR_MUTED))
        safe_addstr(window, top + 7, 4, f"{formatters.bases_indicator_lines(game)}   {game.status}", color(COLOR_MUTED))
        if top + 8 < bounds.height - 1:
            draw_horizontal_rule(window, top + 8, 2, max(0, bounds.width - 4), color(COLOR_DEFAULT))

    draw_footer(window, section)
    window.noutrefresh()


def draw_box_score(window: curses.window, game: Game | GameDetail, y: int, x: int) -> None:
    if window.getmaxyx()[1] < x + 45:
        safe_addstr(window, y, x, formatters.scoreboard_line(game.away_abbr, game.away_innings, game.away_score, game.away_hits, game.away_errors))
        safe_addstr(window, y + 1, x, formatters.scoreboard_line(game.home_abbr, game.home_innings, game.home_score, game.home_hits, game.home_errors))
        return

    team_width = 5
    inning_width = 3
    totals_width = 3
    box_width = 1 + team_width + 1 + inning_width * 9 + 1 + totals_width * 3 + 1
    active_inning = game.inning if game.abstract_state == "Live" else None

    draw_box(window, y, x, 5, box_width, color(COLOR_DEFAULT))
    divider_one = x + 1 + team_width
    divider_two = divider_one + 1 + inning_width * 9
    draw_vertical_rule(window, y, divider_one, 5, color(COLOR_DEFAULT))
    draw_vertical_rule(window, y, divider_two, 5, color(COLOR_DEFAULT))

    safe_addstr(window, y + 1, x + 1, "   ", curses.A_BOLD)
    for inning in range(1, 10):
        attr = curses.A_BOLD
        if inning == active_inning:
            attr |= curses.A_REVERSE | color(COLOR_ACTIVE)
        safe_addstr(window, y + 1, divider_one + 1 + (inning - 1) * inning_width, f"{inning:>2}", attr)
    for index, label in enumerate(("R", "H", "E")):
        safe_addstr(window, y + 1, divider_two + 1 + index * totals_width, f"{label:>2}", curses.A_BOLD)

    draw_box_score_team_row(window, game.away_abbr, game.away_innings, game.away_score, game.away_hits, game.away_errors, y + 2, x, divider_one, divider_two, active_inning)
    draw_box_score_team_row(window, game.home_abbr, game.home_innings, game.home_score, game.home_hits, game.home_errors, y + 3, x, divider_one, divider_two, active_inning)


def draw_box_score_team_row(
    window: curses.window,
    team: str,
    innings: tuple[int | None, ...],
    runs: int | None,
    hits: int | None,
    errors: int | None,
    y: int,
    x: int,
    innings_x: int,
    totals_x: int,
    active_inning: int | None,
) -> None:
    inning_width = 3
    totals_width = 3
    safe_addstr(window, y, x + 1, f"{team:<5}", curses.A_BOLD | team_color(team))
    for index, run in enumerate(innings[:9], start=1):
        attr = curses.A_NORMAL
        if index == active_inning:
            attr |= curses.A_REVERSE | color(COLOR_ACTIVE)
        safe_addstr(window, y, innings_x + 1 + (index - 1) * inning_width, f"{formatters.format_stat(run):>2}", attr)
    for index, stat in enumerate((runs, hits, errors)):
        safe_addstr(window, y, totals_x + 1 + index * totals_width, f"{formatters.format_stat(stat):>2}", curses.A_BOLD)


def draw_box(window: curses.window, y: int, x: int, height: int, width: int, attr: int = 0) -> None:
    try:
        window.attron(attr)
        window.hline(y, x + 1, curses.ACS_HLINE, width - 2)
        window.hline(y + height - 1, x + 1, curses.ACS_HLINE, width - 2)
        window.vline(y + 1, x, curses.ACS_VLINE, height - 2)
        window.vline(y + 1, x + width - 1, curses.ACS_VLINE, height - 2)
        window.addch(y, x, curses.ACS_ULCORNER)
        window.addch(y, x + width - 1, curses.ACS_URCORNER)
        window.addch(y + height - 1, x, curses.ACS_LLCORNER)
        window.addch(y + height - 1, x + width - 1, curses.ACS_LRCORNER)
        window.attroff(attr)
    except curses.error:
        pass


def draw_horizontal_rule(window: curses.window, y: int, x: int, width: int, attr: int = 0) -> None:
    try:
        window.hline(y, x, curses.ACS_HLINE, width, attr)
    except curses.error:
        pass


def draw_vertical_rule(window: curses.window, y: int, x: int, height: int, attr: int = 0) -> None:
    try:
        window.vline(y + 1, x, curses.ACS_VLINE, height - 2, attr)
    except curses.error:
        pass


# Game detail and player detail overlays.
def draw_detail_view(
    screen: curses.window,
    detail: GameDetail,
    bounds: Bounds,
    scroll: int,
    cursor: int,
) -> None:
    if bounds.height < 5 or bounds.width < 24:
        return

    window = curses.newwin(bounds.height, bounds.width, bounds.y, bounds.x)
    draw_border(window, color(COLOR_ACTIVE))
    safe_addstr(window, 0, 2, f" {detail.title} Details ", curses.A_BOLD | color(COLOR_ACTIVE))

    draw_box_score(window, detail, 2, 2)

    rows = formatters.detail_rows(detail)
    players = [player for _line, player in rows if player is not None]
    selected_player = players[cursor] if players else None
    selected_row = next((index for index, (_line, player) in enumerate(rows) if player is selected_player), None)
    content_top = 7
    visible_count = max(1, bounds.height - content_top - 1)
    if selected_row is not None:
        if selected_row < scroll:
            scroll = selected_row
        elif selected_row >= scroll + visible_count:
            scroll = selected_row - visible_count + 1
    max_scroll = max(0, len(rows) - visible_count)
    scroll = min(max(scroll, 0), max_scroll)
    visible_rows = rows[scroll : scroll + visible_count]

    for row, (line, player) in enumerate(visible_rows, start=content_top):
        attr = detail_line_attr(line)
        if player is not None:
            attr |= color(COLOR_MUTED)
        if player is selected_player:
            attr |= curses.A_REVERSE | curses.A_BOLD
        safe_addstr(window, row, 2, line, attr)

    footer = f"Enter: player stats  Esc: close  Up/Down: select  {scroll + 1}-{scroll + len(visible_rows)}/{len(rows)}"
    safe_addstr(window, bounds.height - 1, 2, footer, color(COLOR_MUTED))
    window.noutrefresh()


def draw_player_detail_view(
    screen: curses.window,
    player: PlayerLine,
    bounds: Bounds,
) -> None:
    if bounds.height < 5 or bounds.width < 24:
        return

    window = curses.newwin(bounds.height, bounds.width, bounds.y, bounds.x)
    draw_border(window, color(COLOR_ACTIVE))
    safe_addstr(window, 0, 2, f" {player.name} Stats ", curses.A_BOLD | color(COLOR_ACTIVE))

    lines = formatters.player_stat_lines(player)
    visible_lines = lines[: max(1, bounds.height - 3)]
    for row, line in enumerate(visible_lines, start=1):
        attr = curses.A_BOLD | color(COLOR_ACTIVE) if line in {"Batting", "Pitching"} else curses.A_NORMAL
        safe_addstr(window, row, 2, line, attr)

    safe_addstr(window, bounds.height - 1, 2, "Esc: back to game details", color(COLOR_MUTED))
    window.noutrefresh()


# Standings table and selected-team season view.
def draw_standings_view(
    screen: curses.window,
    standings: list[Standing] | None,
    bounds: Bounds,
    cursor: int,
    scroll: int,
) -> None:
    window = curses.newwin(bounds.height, bounds.width, bounds.y, bounds.x)
    draw_border(window, color(COLOR_ACTIVE))
    safe_addstr(window, 0, 2, " Standings ", curses.A_BOLD | color(COLOR_ACTIVE))

    if standings is None:
        safe_addstr(window, 3, 2, "Loading standings...", color(COLOR_MUTED))
        window.noutrefresh()
        return
    if not standings:
        safe_addstr(window, 3, 2, "No standings available", color(COLOR_MUTED))
        window.noutrefresh()
        return

    league_blocks = standings_league_blocks(standings, bounds.height - 1, bounds.width - 4)
    for league_name, league_standings, top, left, height, width in league_blocks:
        draw_standings_league_box(window, league_name, league_standings, standings, cursor, top, left, height, width)

    window.noutrefresh()


def standings_league_blocks(
    standings: list[Standing],
    available_height: int,
    available_width: int,
) -> list[tuple[str, list[Standing], int, int, int, int]]:
    leagues: list[tuple[str, list[Standing]]] = []
    for league in ("American League", "National League"):
        teams = [standing for standing in standings if formatters.league_label(standing.league) == league]
        if teams:
            leagues.append((league, teams))
    for standing in standings:
        league = formatters.league_label(standing.league)
        if league not in {name for name, _teams in leagues}:
            leagues.append((league, [item for item in standings if formatters.league_label(item.league) == league]))

    blocks: list[tuple[str, list[Standing], int, int, int, int]] = []
    if len(leagues) > 1 and available_width >= 90:
        block_width = available_width // len(leagues)
        for index, (league, teams) in enumerate(leagues):
            left = 2 + index * block_width
            width = block_width if index < len(leagues) - 1 else available_width - block_width * index
            blocks.append((league, teams, 1, left, available_height, width))
        return blocks

    block_count = max(1, len(leagues))
    block_height = max(7, available_height // block_count)
    top = 1
    for index, (league, teams) in enumerate(leagues):
        height = block_height if index < len(leagues) - 1 else max(7, available_height - block_height * index)
        blocks.append((league, teams, top, 2, height, available_width))
        top += height
    return blocks


def draw_standings_league_box(
    window: curses.window,
    league_name: str,
    league_standings: list[Standing],
    all_standings: list[Standing],
    cursor: int,
    y: int,
    x: int,
    height: int,
    width: int,
) -> None:
    if height < 5 or width < 40:
        return
    draw_box(window, y, x, height, width, color(COLOR_DEFAULT))
    safe_addstr(window, y, x + 2, f" {league_name} ", curses.A_BOLD | color(COLOR_ACTIVE))
    columns = standings_columns(width)
    header_y = y + 1
    for label, key in (("TM", "team"), ("CLUB", "club"), ("W", "wins"), ("L", "losses"), ("PCT", "pct"), ("GB", "gb"), ("STRK", "streak")):
        safe_addstr(window, header_y, x + columns[key], label, curses.A_BOLD)

    row_y = y + 2
    last_division = ""
    max_y = y + height - 1
    for standing in sorted(league_standings, key=standings_sort_key):
        if row_y >= max_y:
            break
        if standing.division != last_division:
            if last_division:
                draw_horizontal_rule(window, row_y, x + 1, width - 2, color(COLOR_DEFAULT))
                row_y += 1
                if row_y >= max_y:
                    break
            last_division = standing.division
        index = all_standings.index(standing)
        attr = curses.A_REVERSE if index == cursor else curses.A_NORMAL
        draw_standing_row(window, standing, x, row_y, width, attr)
        row_y += 1


def standings_columns(width: int) -> dict[str, int]:
    streak = max(32, width - 6)
    gb = streak - 6
    pct = gb - 7
    losses = pct - 5
    wins = losses - 4
    return {
        "team": 2,
        "club": 7,
        "wins": wins,
        "losses": losses,
        "pct": pct,
        "gb": gb,
        "streak": streak,
    }


def draw_standing_row(window: curses.window, standing: Standing, x: int, y: int, width: int, attr: int) -> None:
    columns = standings_columns(width)
    club_width = max(4, columns["wins"] - columns["club"] - 1)
    safe_addstr(window, y, x + columns["team"], standing.abbreviation, attr | curses.A_BOLD | team_color(standing.abbreviation))
    safe_addstr(window, y, x + columns["club"], standing.team_name[:club_width], attr)
    safe_addstr(window, y, x + columns["wins"], f"{standing.wins:>3}", attr)
    safe_addstr(window, y, x + columns["losses"], f"{standing.losses:>3}", attr)
    safe_addstr(window, y, x + columns["pct"], f"{standing.pct:>5}", attr)
    safe_addstr(window, y, x + columns["gb"], f"{standing.games_back:>5}", attr)
    safe_addstr(window, y, x + columns["streak"], f"{standing.streak:>4}", attr)


def standings_sort_key(standing: Standing) -> tuple[int, int, int]:
    return (division_rank(standing.division), -standing.wins, standing.losses)


def division_rank(division: str) -> int:
    if "East" in division:
        return 0
    if "Central" in division:
        return 1
    if "West" in division:
        return 2
    return 3


def draw_team_season_view(screen: curses.window, season: TeamSeason, bounds: Bounds, scroll: int) -> None:
    window = curses.newwin(bounds.height, bounds.width, bounds.y, bounds.x)
    draw_border(window, color(COLOR_ACTIVE))
    safe_addstr(window, 0, 2, f" {season.abbreviation} Season Games ", curses.A_BOLD | team_color(season.abbreviation))
    safe_addstr(window, 1, 2, season.team_name, curses.A_BOLD)

    past_games = [game for game in season.games if game.abstract_state == "Final"]
    upcoming_games = [game for game in season.games if game.abstract_state != "Final"]
    visible_count = max(1, bounds.height - 5)
    max_scroll = max(0, max(len(past_games), len(upcoming_games)) - visible_count)
    scroll = min(max(scroll, 0), max_scroll)
    column_gap = 2
    column_width = max(8, (bounds.width - 6 - column_gap) // 2)
    upcoming_x = 2 + column_width + column_gap

    safe_addstr(window, 2, 2, "Past", curses.A_BOLD | color(COLOR_ACTIVE))
    safe_addstr(window, 2, upcoming_x, "Upcoming", curses.A_BOLD | color(COLOR_ACTIVE))
    visible_past = past_games[scroll : scroll + visible_count]
    visible_upcoming = upcoming_games[scroll : scroll + visible_count]
    for offset in range(visible_count):
        row = 3 + offset
        if offset < len(visible_past):
            safe_addstr(window, row, 2, formatters.season_game_line(visible_past[offset])[:column_width])
        if offset < len(visible_upcoming):
            safe_addstr(window, row, upcoming_x, formatters.season_game_line(visible_upcoming[offset])[:column_width])

    total_rows = max(len(past_games), len(upcoming_games))
    footer = f"Esc: back to standings  {min(scroll + 1, total_rows or 1)}-{min(scroll + visible_count, total_rows)}/{total_rows}"
    safe_addstr(window, bounds.height - 1, 2, footer, color(COLOR_MUTED))
    window.noutrefresh()


def draw_postseason_view(screen: curses.window, bounds: Bounds) -> None:
    window = curses.newwin(bounds.height, bounds.width, bounds.y, bounds.x)
    draw_border(window, color(COLOR_ACTIVE))
    safe_addstr(window, 0, 2, " Postseason Bracket ", curses.A_BOLD | color(COLOR_ACTIVE))
    safe_addstr(window, 2, 4, "ALDS", curses.A_BOLD)
    safe_addstr(window, 2, max(18, bounds.width // 3), "ALCS", curses.A_BOLD)
    safe_addstr(window, 2, max(32, bounds.width * 2 // 3), "World Series", curses.A_BOLD)
    safe_addstr(window, 4, 4, "Bracket data will appear here when postseason games are available.", color(COLOR_MUTED))
    draw_empty_bracket_column(window, 6, 4)
    draw_empty_bracket_column(window, 6, max(18, bounds.width // 3))
    draw_empty_bracket_column(window, 6, max(32, bounds.width * 2 // 3))
    window.noutrefresh()


def draw_empty_bracket_column(window: curses.window, y: int, x: int) -> None:
    for offset in (0, 4, 8, 12):
        safe_addstr(window, y + offset, x, "┌────────────┐", color(COLOR_DEFAULT))
        safe_addstr(window, y + offset + 1, x, "│            │", color(COLOR_DEFAULT))
        safe_addstr(window, y + offset + 2, x, "└────────────┘", color(COLOR_DEFAULT))


def detail_line_attr(line: str) -> int:
    if not line:
        return curses.A_NORMAL
    if line.endswith("Order") or line == "Pitchers":
        return curses.A_BOLD | color(COLOR_ACTIVE)
    if " - " in line or " | " in line:
        return curses.A_BOLD
    return curses.A_NORMAL


def draw_footer(window: curses.window, section: Section) -> None:
    if not section.games:
        return
    height, width = window.getmaxyx()
    footer = f"{section.cursor + 1}/{len(section.games)}"
    safe_addstr(window, height - 1, max(2, width - len(footer) - 3), footer, color(COLOR_MUTED))
