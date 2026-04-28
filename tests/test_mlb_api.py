from __future__ import annotations

import unittest

from mlblive_app import mlb_api


class MlbApiParserTests(unittest.TestCase):
    def test_starting_batting_order_uses_posted_starter_slots(self) -> None:
        payload = {"batters": [42, 7, 99, 12]}
        players = {
            "ID42": {"battingOrder": "300"},
            "ID7": {"battingOrder": "100"},
            "ID99": {"battingOrder": "201"},
            "ID12": {"battingOrder": "200"},
        }

        self.assertEqual(mlb_api.starting_batting_order(payload, players), (7, 12, 42))

    def test_game_from_payload_reads_linescore_totals(self) -> None:
        game = mlb_api.game_from_payload(
            {
                "gamePk": 123,
                "gameDate": "2026-04-28T23:07:00Z",
                "status": {
                    "detailedState": "In Progress",
                    "abstractGameState": "Live",
                },
                "teams": {
                    "away": {"score": 4, "team": {"id": 141, "name": "Toronto Blue Jays"}},
                    "home": {"score": 3, "team": {"id": 147, "name": "New York Yankees"}},
                },
                "linescore": {
                    "currentInning": 6,
                    "inningState": "Bottom",
                    "balls": 1,
                    "strikes": 2,
                    "outs": 1,
                    "teams": {
                        "away": {"runs": 4, "hits": 8, "errors": 0},
                        "home": {"runs": 3, "hits": 6, "errors": 1},
                    },
                    "innings": [
                        {"away": {"runs": 1}, "home": {"runs": 0}},
                        {"away": {"runs": 0}, "home": {"runs": 2}},
                        {"away": {"runs": 3}, "home": {"runs": 1}},
                    ],
                    "offense": {"first": {"id": 1}, "third": {"id": 3}},
                },
            }
        )

        self.assertEqual(game.away_abbr, "TOR")
        self.assertEqual(game.home_abbr, "NYY")
        self.assertEqual(game.away_innings[:4], (1, 0, 3, None))
        self.assertEqual(game.home_hits, 6)
        self.assertEqual(game.bases, (True, False, True))


if __name__ == "__main__":
    unittest.main()
