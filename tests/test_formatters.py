from __future__ import annotations

import unittest
from datetime import datetime, timezone

from mlblive_app import formatters
from mlblive_app.models import Game


def sample_game(**overrides: object) -> Game:
    values = {
        "game_pk": 1,
        "game_date": datetime(2026, 4, 28, 23, 5, tzinfo=timezone.utc),
        "away": "Away Team",
        "away_abbr": "AWY",
        "home": "Home Team",
        "home_abbr": "HME",
        "away_score": 3,
        "home_score": 2,
        "away_innings": (1, 0, 0, 2, None, None, None, None, None),
        "home_innings": (0, 1, 1, 0, None, None, None, None, None),
        "away_hits": 7,
        "home_hits": 5,
        "away_errors": 1,
        "home_errors": 0,
        "inning": 4,
        "inning_state": "Top",
        "balls": 2,
        "strikes": 1,
        "outs": 2,
        "bases": (True, False, True),
        "status": "In Progress",
        "abstract_state": "Live",
    }
    values.update(overrides)
    return Game(**values)


class FormatterTests(unittest.TestCase):
    def test_format_score_requires_both_scores(self) -> None:
        self.assertEqual(formatters.format_score(5, 4), "5 - 4")
        self.assertEqual(formatters.format_score(None, 4), "")

    def test_scoreboard_line_keeps_nine_innings_and_totals(self) -> None:
        game = sample_game()
        line = formatters.scoreboard_line(
            game.away_abbr,
            game.away_innings,
            game.away_score,
            game.away_hits,
            game.away_errors,
        )

        self.assertEqual(line, "AWY    1  0  0  2  -  -  -  -  -  3  7  1")

    def test_matchup_uses_at_symbol_before_scores_exist(self) -> None:
        game = sample_game(away_score=None, home_score=None)
        self.assertEqual(formatters.matchup(game), "AWY @ HME")


if __name__ == "__main__":
    unittest.main()
