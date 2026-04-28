"""Central styling constants for the curses interface."""

from __future__ import annotations

import curses
from dataclasses import dataclass

from mlblive_app.colors import TEAM_COLORS


COLOR_DEFAULT = 1
COLOR_ACTIVE = 2
COLOR_MUTED = 3
TEAM_COLOR_PAIR_START = 20
TEAM_COLOR_START = 40
TEAM_COLOR_PAIRS: dict[str, int] = {}


@dataclass(frozen=True)
class BorderStyle:
    use_ncurses_lines: bool = True
    left: str = "|"
    right: str = "|"
    top: str = "-"
    bottom: str = "-"
    top_left: str = "+"
    top_right: str = "+"
    bottom_left: str = "+"
    bottom_right: str = "+"


@dataclass(frozen=True)
class LayoutStyle:
    header_rows: int = 2
    footer_rows: int = 1
    min_live_height: int = 8
    side_min_width: int = 32
    side_max_width: int = 44
    desktop_min_width: int = 100
    compact_list_row_height: int = 2
    live_scoreboard_height: int = 9


BORDER = BorderStyle()
LAYOUT = LayoutStyle()


def setup_colors() -> None:
    if not curses.has_colors():
        return
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(COLOR_DEFAULT, curses.COLOR_WHITE, -1)
    curses.init_pair(COLOR_ACTIVE, curses.COLOR_CYAN, -1)
    curses.init_pair(COLOR_MUTED, curses.COLOR_YELLOW, -1)
    setup_team_colors()


def color(pair: int) -> int:
    if not curses.has_colors():
        return 0
    return curses.color_pair(pair)


def team_color(abbreviation: str) -> int:
    pair = team_color_pair(abbreviation)
    if pair is None:
        return color(COLOR_DEFAULT)
    return color(pair)


def team_color_pair(abbreviation: str) -> int | None:
    abbreviation = abbreviation.upper()
    return TEAM_COLOR_PAIRS.get(abbreviation)


def setup_team_colors() -> None:
    TEAM_COLOR_PAIRS.clear()
    max_pairs = getattr(curses, "COLOR_PAIRS", 0)
    for index, (abbreviation, rgb) in enumerate(TEAM_COLORS.items()):
        pair_id = TEAM_COLOR_PAIR_START + index
        if max_pairs and pair_id >= max_pairs:
            break
        color_id = team_color_id(index)
        if curses.can_change_color() and color_id < curses.COLORS:
            curses.init_color(color_id, *rgb_to_curses(rgb))
            foreground = color_id
        else:
            foreground = fallback_curses_color(rgb)
        curses.init_pair(pair_id, foreground, -1)
        TEAM_COLOR_PAIRS[abbreviation] = pair_id


def team_color_id(index: int) -> int:
    if curses.COLORS > TEAM_COLOR_START + index:
        return TEAM_COLOR_START + index
    return index % max(1, curses.COLORS)


def rgb_to_curses(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    return tuple(round(channel / 255 * 1000) for channel in rgb)


def fallback_curses_color(rgb: tuple[int, int, int]) -> int:
    red, green, blue = rgb
    if red >= green and red >= blue:
        return curses.COLOR_RED
    if green >= red and green >= blue:
        return curses.COLOR_GREEN
    if blue >= red and blue >= green:
        return curses.COLOR_BLUE
    return curses.COLOR_WHITE
