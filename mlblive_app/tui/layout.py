"""Terminal layout calculations."""

from __future__ import annotations

from dataclasses import dataclass

from mlblive_app.tui.style import LAYOUT


@dataclass(frozen=True)
class Bounds:
    y: int
    x: int
    height: int
    width: int


def section_layout(height: int, width: int) -> list[Bounds]:
    body_top = LAYOUT.header_rows
    body_height = max(5, height - LAYOUT.header_rows - LAYOUT.footer_rows)

    if width >= LAYOUT.desktop_min_width:
        side_width = max(LAYOUT.side_min_width, min(LAYOUT.side_max_width, width // 3))
        live_width = width - side_width
        side_height = body_height // 2
        return [
            Bounds(body_top, 0, body_height, live_width),
            Bounds(body_top, live_width, side_height, side_width),
            Bounds(body_top + side_height, live_width, body_height - side_height, side_width),
        ]

    live_height = max(LAYOUT.min_live_height, body_height // 2)
    side_height = max(5, (body_height - live_height) // 2)
    return [
        Bounds(body_top, 0, live_height, width),
        Bounds(body_top + live_height, 0, side_height, width),
        Bounds(body_top + live_height + side_height, 0, height - body_top - live_height - side_height - 1, width),
    ]


def detail_bounds(height: int, width: int) -> Bounds:
    return Bounds(
        LAYOUT.header_rows,
        0,
        max(5, height - LAYOUT.header_rows - LAYOUT.footer_rows),
        width,
    )
