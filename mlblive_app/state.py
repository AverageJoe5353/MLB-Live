"""Application state and section navigation."""

from __future__ import annotations

import json
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable

from mlblive_app.mlb_api import fetch_game_detail, fetch_games, fetch_standings, fetch_team_season
from mlblive_app import formatters
from mlblive_app.models import Game, GameDetail, PlayerLine, Section, Standing, TeamSeason


SECTION_TITLES = ("Live Games", "Upcoming Games", "Latest Final Scores")
TAB_TITLES = ("Games", "Standings", "Postseason")


@dataclass
class AppState:
    sections: list[Section]
    message: str
    active_tab: int = 0
    active_index: int = 0
    detail: GameDetail | None = None
    detail_scroll: int = 0
    detail_cursor: int = 0
    player_detail: PlayerLine | None = None
    standings: list[Standing] | None = None
    standings_cursor: int = 0
    standings_scroll: int = 0
    team_season: TeamSeason | None = None
    team_season_scroll: int = 0
    detail_cache: dict[int, GameDetail] = field(default_factory=dict)

    @property
    def active_section(self) -> Section:
        return self.sections[self.active_index]


def initial_state() -> AppState:
    sections, message = refresh_sections()
    return AppState(sections=sections, message=message)


# Top-level menu and refresh state.
def switch_tab(state: AppState, delta: int) -> None:
    close_detail(state)
    close_team_season(state)
    state.active_tab = (state.active_tab + delta) % len(TAB_TITLES)
    if state.active_tab == 1 and state.standings is None:
        load_standings(state)


def refresh_sections(message: str = "") -> tuple[list[Section], str]:
    try:
        upcoming, live, finals = fetch_games()
    except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return empty_sections(), f"Could not load MLB data: {exc}"

    loaded_at = datetime.now().strftime("%-I:%M:%S %p")
    return [
        Section(SECTION_TITLES[0], live),
        Section(SECTION_TITLES[1], upcoming),
        Section(SECTION_TITLES[2], finals),
    ], message or f"Loaded game data at {loaded_at}"


def refresh_state(state: AppState, message: str) -> None:
    # Keep current selections stable while fresh API data replaces each section.
    selected_pks = [selected.game_pk if (selected := selected_section_game(section)) else None for section in state.sections]
    sections, refresh_message = refresh_sections(message)
    for section, game_pk in zip(sections, selected_pks):
        restore_section_cursor(section, game_pk)
    state.sections = sections
    state.active_index = min(state.active_index, len(state.sections) - 1)
    state.message = refresh_message
    if state.detail is not None:
        player_name = state.player_detail.name if state.player_detail is not None else None
        try:
            state.detail = fetch_game_detail(state.detail.game_pk)
            state.detail_cache[state.detail.game_pk] = state.detail
            clamp_detail_cursor(state)
            if player_name is not None:
                state.player_detail = find_player_by_name(state.detail, player_name)
        except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            state.message = f"Could not refresh game details: {exc}"
    if state.standings is not None:
        load_standings(state, message=state.message, preserve_cursor=True)
    if state.team_season is not None:
        try:
            state.team_season = fetch_team_season(state.team_season.team_id)
        except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            state.message = f"Could not refresh team season: {exc}"


def empty_sections() -> list[Section]:
    return [Section(title, []) for title in SECTION_TITLES]


# Cursor movement helpers for game lists, standings, team seasons, and details.
def keep_cursor_visible(section: Section, visible_rows: int) -> None:
    if not section.games:
        section.cursor = 0
        section.scroll = 0
        return

    max_cursor = len(section.games) - 1
    section.cursor = min(max(section.cursor, 0), max_cursor)
    if section.cursor < section.scroll:
        section.scroll = section.cursor
    elif section.cursor >= section.scroll + visible_rows:
        section.scroll = section.cursor - visible_rows + 1
    section.scroll = max(section.scroll, 0)


def move_cursor(section: Section, delta: int) -> None:
    if not section.games:
        return
    section.cursor = min(max(section.cursor + delta, 0), len(section.games) - 1)


def move_standings_cursor(state: AppState, delta: int, visible_rows: int) -> None:
    if not state.standings:
        return
    state.standings_cursor = min(max(state.standings_cursor + delta, 0), len(state.standings) - 1)
    if state.standings_cursor < state.standings_scroll:
        state.standings_scroll = state.standings_cursor
    elif state.standings_cursor >= state.standings_scroll + visible_rows:
        state.standings_scroll = state.standings_cursor - visible_rows + 1


def move_team_season_scroll(state: AppState, delta: int) -> None:
    state.team_season_scroll = max(0, state.team_season_scroll + delta)


def move_detail_scroll(state: AppState, delta: int) -> None:
    state.detail_scroll = max(0, state.detail_scroll + delta)


def move_detail_cursor(state: AppState, delta: int, visible_rows: int) -> None:
    if state.detail is None:
        return
    players = formatters.selectable_players(state.detail)
    if not players:
        state.detail_cursor = 0
        return
    state.detail_cursor = min(max(state.detail_cursor + delta, 0), len(players) - 1)
    keep_detail_cursor_visible(state, visible_rows)


def keep_detail_cursor_visible(state: AppState, visible_rows: int) -> None:
    row_index = selected_detail_row_index(state)
    if row_index is None:
        return
    if row_index < state.detail_scroll:
        state.detail_scroll = row_index
    elif row_index >= state.detail_scroll + visible_rows:
        state.detail_scroll = row_index - visible_rows + 1
    state.detail_scroll = max(0, state.detail_scroll)


def close_detail(state: AppState) -> None:
    state.detail = None
    state.detail_scroll = 0
    state.detail_cursor = 0
    state.player_detail = None


# Overlay open/close actions.
def close_team_season(state: AppState) -> None:
    state.team_season = None
    state.team_season_scroll = 0


def close_player_detail(state: AppState) -> None:
    state.player_detail = None


def open_selected_detail(state: AppState) -> None:
    game = selected_game(state.sections, state.active_index)
    if game is None:
        return
    if game.game_pk in state.detail_cache:
        state.detail = state.detail_cache[game.game_pk]
    else:
        try:
            state.detail = fetch_game_detail(game.game_pk)
            state.detail_cache[game.game_pk] = state.detail
        except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            state.message = f"Could not load game details: {exc}"
            return
    state.detail_scroll = 0
    state.detail_cursor = 0
    state.player_detail = None
    state.message = f"Loaded details for {state.detail.title}"


def open_selected_player_detail(state: AppState) -> None:
    player = selected_detail_player(state)
    if player is None:
        return
    state.player_detail = player
    state.message = f"Viewing stats for {player.name}"


def load_standings(state: AppState, message: str = "", preserve_cursor: bool = False) -> None:
    selected_team_id = selected_standing(state).team_id if preserve_cursor and selected_standing(state) else None
    try:
        state.standings = sorted(fetch_standings(), key=standing_sort_key)
    except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        state.message = f"Could not load standings: {exc}"
        state.standings = []
        return
    if selected_team_id is not None:
        for index, standing in enumerate(state.standings):
            if standing.team_id == selected_team_id:
                state.standings_cursor = index
                break
    state.message = message or "Loaded current standings"


def standing_sort_key(standing: Standing) -> tuple[int, int, int, int]:
    league_rank = 0 if standing.league in {"AL", "American League"} else 1
    return (league_rank, division_rank(standing.division), -standing.wins, standing.losses)


def division_rank(division: str) -> int:
    if "East" in division:
        return 0
    if "Central" in division:
        return 1
    if "West" in division:
        return 2
    return 3


# Selection helpers used by renderers and key handlers.
def selected_standing(state: AppState) -> Standing | None:
    if not state.standings:
        return None
    return state.standings[min(state.standings_cursor, len(state.standings) - 1)]


def open_selected_team_season(state: AppState) -> None:
    standing = selected_standing(state)
    if standing is None:
        return
    try:
        state.team_season = fetch_team_season(standing.team_id)
    except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        state.message = f"Could not load {standing.abbreviation} season: {exc}"
        return
    state.team_season_scroll = 0
    state.message = f"Loaded {state.team_season.abbreviation} season games"


def selected_detail_player(state: AppState) -> PlayerLine | None:
    if state.detail is None:
        return None
    players = formatters.selectable_players(state.detail)
    if not players:
        return None
    return players[min(state.detail_cursor, len(players) - 1)]


def selected_detail_row_index(state: AppState) -> int | None:
    if state.detail is None:
        return None
    return formatters.selected_player_row_index(state.detail, selected_detail_player(state))


def clamp_detail_cursor(state: AppState) -> None:
    if state.detail is None:
        state.detail_cursor = 0
        state.player_detail = None
        return
    players = formatters.selectable_players(state.detail)
    if not players:
        state.detail_cursor = 0
        state.player_detail = None
        return
    state.detail_cursor = min(state.detail_cursor, len(players) - 1)


def find_player_by_name(detail: GameDetail, name: str) -> PlayerLine | None:
    for player in formatters.selectable_players(detail):
        if player.name == name:
            return player
    return None


def selected_section_game(section: Section) -> Game | None:
    if not section.games:
        return None
    return section.games[min(section.cursor, len(section.games) - 1)]


def restore_section_cursor(section: Section, game_pk: int | None) -> None:
    if game_pk is None:
        return
    for index, game in enumerate(section.games):
        if game.game_pk == game_pk:
            section.cursor = index
            keep_cursor_visible(section, 1)
            return


def selected_game(sections: Iterable[Section], active_index: int) -> Game | None:
    section = list(sections)[active_index]
    if not section.games:
        return None
    return section.games[section.cursor]
