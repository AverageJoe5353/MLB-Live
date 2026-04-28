"""Curses application loop."""

from __future__ import annotations

import curses
from time import monotonic

from mlblive_app.state import (
    AppState,
    close_detail,
    close_player_detail,
    close_team_season,
    initial_state,
    move_cursor,
    move_detail_cursor,
    move_detail_scroll,
    move_standings_cursor,
    move_team_season_scroll,
    open_selected_team_season,
    open_selected_player_detail,
    open_selected_detail,
    refresh_state,
    switch_tab,
)
from mlblive_app.tui.layout import detail_bounds, section_layout
from mlblive_app.tui.renderers import (
    draw_detail_view,
    draw_list_section,
    draw_live_section,
    draw_player_detail_view,
    draw_postseason_view,
    draw_standings_view,
    draw_status,
    draw_team_season_view,
)
from mlblive_app.tui.style import setup_colors


AUTO_REFRESH_SECONDS = 30


def run(screen: curses.window) -> None:
    curses.curs_set(0)
    setup_colors()
    screen.keypad(True)
    screen.timeout(250)

    state = initial_state()
    next_refresh = monotonic() + AUTO_REFRESH_SECONDS

    while True:
        render(screen, state)
        key = screen.getch()
        if key == -1:
            if monotonic() >= next_refresh:
                refresh_state(state, "Auto-refreshed game data")
                next_refresh = monotonic() + AUTO_REFRESH_SECONDS
            continue
        if handle_key(key, state):
            break
        if key in (ord("r"), ord("R")):
            next_refresh = monotonic() + AUTO_REFRESH_SECONDS


def render(screen: curses.window, state: AppState) -> None:
    screen.erase()
    height, width = screen.getmaxyx()
    draw_status(screen, state.message, state.active_tab)
    screen.noutrefresh()
    if state.player_detail is not None:
        draw_player_detail_view(screen, state.player_detail, detail_bounds(height, width))
        curses.doupdate()
        return
    if state.detail is not None:
        draw_detail_view(screen, state.detail, detail_bounds(height, width), state.detail_scroll, state.detail_cursor)
        curses.doupdate()
        return

    if state.active_tab == 1:
        if state.team_season is not None:
            draw_team_season_view(screen, state.team_season, detail_bounds(height, width), state.team_season_scroll)
        else:
            draw_standings_view(screen, state.standings, detail_bounds(height, width), state.standings_cursor, state.standings_scroll)
        curses.doupdate()
        return
    if state.active_tab == 2:
        draw_postseason_view(screen, detail_bounds(height, width))
        curses.doupdate()
        return

    bounds = section_layout(height, width)
    for index, section in enumerate(state.sections):
        active = index == state.active_index
        if index == 0:
            draw_live_section(screen, section, bounds[index], active)
        else:
            draw_list_section(screen, section, bounds[index], active)
    curses.doupdate()


def handle_key(key: int, state: AppState) -> bool:
    if key in (ord("q"), ord("Q")):
        return True
    if state.detail is not None:
        return handle_detail_key(key, state)
    if key == ord("\t"):
        switch_tab(state, 1)
        return False
    if state.active_tab == 1:
        return handle_standings_key(key, state)
    if state.active_tab == 2:
        return handle_postseason_key(key, state)
    if key == curses.KEY_RIGHT:
        state.active_index = (state.active_index + 1) % len(state.sections)
        return False
    if key == curses.KEY_LEFT:
        state.active_index = (state.active_index - 1) % len(state.sections)
        return False
    if key == curses.KEY_UP:
        move_cursor(state.active_section, -1)
        return False
    if key == curses.KEY_DOWN:
        move_cursor(state.active_section, 1)
        return False
    if key == curses.KEY_NPAGE:
        move_cursor(state.active_section, 5)
        return False
    if key == curses.KEY_PPAGE:
        move_cursor(state.active_section, -5)
        return False
    if key in (ord("r"), ord("R")):
        refresh_state(state, "Refreshed game data")
        return False
    if key in (curses.KEY_ENTER, ord("\n"), ord("\r")):
        open_selected_detail(state)
        return False
    return False


def handle_standings_key(key: int, state: AppState) -> bool:
    if state.team_season is not None:
        if key in (27, curses.KEY_BACKSPACE, 127, ord("\b")):
            close_team_season(state)
            return False
        if key == curses.KEY_UP:
            move_team_season_scroll(state, -1)
            return False
        if key == curses.KEY_DOWN:
            move_team_season_scroll(state, 1)
            return False
        if key == curses.KEY_NPAGE:
            move_team_season_scroll(state, 8)
            return False
        if key == curses.KEY_PPAGE:
            move_team_season_scroll(state, -8)
            return False
        return False
    if key == curses.KEY_UP:
        move_standings_cursor(state, -1, 20)
        return False
    if key == curses.KEY_DOWN:
        move_standings_cursor(state, 1, 20)
        return False
    if key == curses.KEY_NPAGE:
        move_standings_cursor(state, 10, 20)
        return False
    if key == curses.KEY_PPAGE:
        move_standings_cursor(state, -10, 20)
        return False
    if key in (ord("\n"), ord("\r"), curses.KEY_ENTER):
        open_selected_team_season(state)
        return False
    if key in (ord("r"), ord("R")):
        refresh_state(state, "Refreshed game data")
        return False
    return False


def handle_postseason_key(key: int, state: AppState) -> bool:
    if key in (ord("r"), ord("R")):
        refresh_state(state, "Refreshed game data")
    return False


def handle_detail_key(key: int, state: AppState) -> bool:
    if state.player_detail is not None:
        if key in (27, curses.KEY_BACKSPACE, 127, ord("\b"), ord("\n"), ord("\r"), curses.KEY_ENTER):
            close_player_detail(state)
        return False
    if key in (ord("r"), ord("R")):
        refresh_state(state, "Refreshed game data")
        return False
    if key in (27, curses.KEY_BACKSPACE, 127, ord("\b")):
        close_detail(state)
        return False
    if key in (ord("\n"), ord("\r"), curses.KEY_ENTER):
        open_selected_player_detail(state)
        return False
    if key == curses.KEY_UP:
        move_detail_cursor(state, -1, 12)
        return False
    if key == curses.KEY_DOWN:
        move_detail_cursor(state, 1, 12)
        return False
    if key == curses.KEY_NPAGE:
        move_detail_scroll(state, 8)
        return False
    if key == curses.KEY_PPAGE:
        move_detail_scroll(state, -8)
        return False
    return False


def main() -> None:
    try:
        curses.wrapper(run)
    except KeyboardInterrupt:
        pass
