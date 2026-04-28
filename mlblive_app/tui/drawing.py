"""Low-level curses drawing helpers."""

from __future__ import annotations

import curses

from mlblive_app.tui.style import BORDER


def safe_addstr(window: curses.window, y: int, x: int, text: str, attr: int = 0) -> None:
    height, width = window.getmaxyx()
    if y < 0 or y >= height or x >= width:
        return
    clipped = text[: max(0, width - x - 1)]
    try:
        window.addstr(y, x, clipped, attr)
    except curses.error:
        pass


def draw_border(window: curses.window, attr: int = 0) -> None:
    window.attron(attr)
    if BORDER.use_ncurses_lines:
        window.border()
    else:
        window.border(
            BORDER.left,
            BORDER.right,
            BORDER.top,
            BORDER.bottom,
            BORDER.top_left,
            BORDER.top_right,
            BORDER.bottom_left,
            BORDER.bottom_right,
        )
    window.attroff(attr)
