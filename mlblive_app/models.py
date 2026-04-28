"""Core data structures for MLB Live."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Game:
    game_pk: int
    game_date: datetime | None
    away: str
    away_abbr: str
    home: str
    home_abbr: str
    away_score: int | None
    home_score: int | None
    away_innings: tuple[int | None, ...]
    home_innings: tuple[int | None, ...]
    away_hits: int | None
    home_hits: int | None
    away_errors: int | None
    home_errors: int | None
    inning: int | None
    inning_state: str
    balls: int | None
    strikes: int | None
    outs: int | None
    bases: tuple[bool, bool, bool]
    status: str
    abstract_state: str


@dataclass(frozen=True)
class PlayerLine:
    name: str
    position: str
    batting: str = ""
    pitching: str = ""
    batting_stats: tuple[str, ...] = ()
    pitching_stats: tuple[str, ...] = ()


@dataclass(frozen=True)
class TeamDetail:
    name: str
    abbreviation: str
    batting_order: tuple[PlayerLine, ...]
    pitchers: tuple[PlayerLine, ...]
    batting_totals: str
    pitching_totals: str


@dataclass(frozen=True)
class GameDetail:
    game_pk: int
    title: str
    status: str
    venue: str
    weather: str
    away_abbr: str
    home_abbr: str
    away_score: int | None
    home_score: int | None
    away_innings: tuple[int | None, ...]
    home_innings: tuple[int | None, ...]
    away_hits: int | None
    home_hits: int | None
    away_errors: int | None
    home_errors: int | None
    inning: int | None
    abstract_state: str
    away: TeamDetail
    home: TeamDetail


@dataclass(frozen=True)
class Standing:
    team_id: int
    team_name: str
    abbreviation: str
    league: str
    division: str
    wins: int
    losses: int
    pct: str
    games_back: str
    streak: str


@dataclass(frozen=True)
class TeamSeason:
    team_id: int
    team_name: str
    abbreviation: str
    games: tuple[Game, ...]


@dataclass
class Section:
    title: str
    games: list[Game]
    cursor: int = 0
    scroll: int = 0
