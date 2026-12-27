"""Match, team, venue, line-up, result, officials, and toss domain models."""

from dataclasses import dataclass, field
from enum import Enum

from cricketkit.players import Player


class MatchFormat(Enum):
    """Common cricket match formats and their scheduled over limits."""

    TEST = "test"
    ODI = "odi"
    T20 = "t20"
    T10 = "t10"

    @property
    def scheduled_overs(self) -> int | None:
        return {
            MatchFormat.TEST: None,
            MatchFormat.ODI: 50,
            MatchFormat.T20: 20,
            MatchFormat.T10: 10,
        }[self]


class TossDecision(Enum):
    BAT = "bat"
    BOWL = "bowl"


class MatchStatus(Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class MatchResultType(Enum):
    WIN = "win"
    TIE = "tie"
    DRAW = "draw"
    NO_RESULT = "no_result"


@dataclass(frozen=True, slots=True)
class Venue:
    """Structured ground identity and location."""

    name: str
    city: str
    country: str
    venue_id: str | None = None

    def __post_init__(self) -> None:
        for field_name, value in (("Venue name", self.name), ("Venue city", self.city), ("Venue country", self.country)):
            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty.")
        if self.venue_id is not None and not self.venue_id.strip():
            raise ValueError("Venue ID cannot be empty when provided.")


@dataclass(frozen=True, slots=True)
class Player:
    """This alias is intentionally not defined here; import from cricketkit.players."""


@dataclass(frozen=True, slots=True)
class Team:
    """A team and its registered players."""

    team_id: str
    name: str
    players: tuple[Player, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.team_id.strip():
            raise ValueError("Team ID cannot be empty.")
        if not self.name.strip():
            raise ValueError("Team name cannot be empty.")
        player_ids = [player.player_id for player in self.players]
        if len(player_ids) != len(set(player_ids)):
            raise ValueError("A team cannot contain duplicate player IDs.")


@dataclass(frozen=True, slots=True)
class PlayingXI:
    """A team's selected eleven, including captain and wicketkeeper."""

    team_id: str
    player_ids: tuple[str, ...]
    captain_id: str
    wicketkeeper_id: str

    def __post_init__(self) -> None:
        if not self.team_id.strip():
            raise ValueError("Line-up team ID cannot be empty.")
        if len(self.player_ids) != 11:
            raise ValueError("A playing XI must contain exactly 11 players.")
        if any(not player_id.strip() for player_id in self.player_ids):
            raise ValueError("Line-up player IDs cannot be empty.")
        if len(set(self.player_ids)) != 11:
            raise ValueError("A playing XI cannot contain duplicate players.")
        if self.captain_id not in self.player_ids:
            raise ValueError("Captain must be included in the playing XI.")
        if self.wicketkeeper_id not in self.player_ids:
            raise ValueError("Wicketkeeper must be included in the playing XI.")


@dataclass(frozen=True, slots=True)
class Toss:
    winner_team_id: str
    decision: TossDecision

    def __post_init__(self) -> None:
        if not self.winner_team_id.strip():
            raise ValueError("Toss winner team ID cannot be empty.")


@dataclass(frozen=True, slots=True)
class MatchOfficials:
    on_field_umpire_1: str | None = None
    on_field_umpire_2: str | None = None
    third_umpire: str | None = None
    reserve_umpire: str | None = None
    match_referee: str | None = None

    def __post_init__(self) -> None:
        for role, name in (
            ("On-field umpire 1", self.on_field_umpire_1),
            ("On-field umpire 2", self.on_field_umpire_2),
            ("Third umpire", self.third_umpire),
            ("Reserve umpire", self.reserve_umpire),
            ("Match referee", self.match_referee),
        ):
            if name is not None and not name.strip():
                raise ValueError(f"{role} must be non-empty when provided.")


@dataclass(frozen=True, slots=True)
class MatchResult:
    """Final result. Margins are expressed as runs or wickets for a win."""

    result_type: MatchResultType
    winner_team_id: str | None = None
    margin_runs: int = 0
    margin_wickets: int = 0
    description: str | None = None

    def __post_init__(self) -> None:
        if self.margin_runs < 0 or self.margin_wickets < 0:
            raise ValueError("Result margins cannot be negative.")
        if self.margin_runs and self.margin_wickets:
            raise ValueError("A result cannot have both run and wicket margins.")
        if self.result_type is MatchResultType.WIN:
            if self.winner_team_id is None or not self.winner_team_id.strip():
                raise ValueError("A win must identify its winning team.")
            if (self.margin_runs > 0) == (self.margin_wickets > 0):
                raise ValueError("A win must specify exactly one positive margin.")
        elif self.winner_team_id is not None or self.margin_runs or self.margin_wickets:
            raise ValueError("Tie, draw, and no-result outcomes cannot have a winner or margin.")
        if self.description is not None and not self.description.strip():
            raise ValueError("Result description cannot be blank when provided.")


@dataclass(frozen=True, slots=True)
class Match:
    """Immutable match metadata linking two teams and optional match details."""

    match_id: str
    team_a: Team
    team_b: Team
    format: MatchFormat
    venue: str = ""
    scheduled_date: str | None = None
    toss: Toss | None = None
    status: MatchStatus = MatchStatus.SCHEDULED
    officials: MatchOfficials | None = None
    venue_details: Venue | None = None
    lineups: tuple[PlayingXI, ...] = ()
    result: MatchResult | None = None

    def __post_init__(self) -> None:
        if not self.match_id.strip():
            raise ValueError("Match ID cannot be empty.")
        if self.team_a.team_id == self.team_b.team_id:
            raise ValueError("A match must have two different teams.")
        if self.team_a.name.casefold() == self.team_b.name.casefold():
            raise ValueError("A match must have two differently named teams.")
        if self.venue and not self.venue.strip():
            raise ValueError("Venue must be non-empty when provided.")
        if self.scheduled_date is not None and not self.scheduled_date.strip():
            raise ValueError("Scheduled date must be non-empty when provided.")
        team_ids = {self.team_a.team_id, self.team_b.team_id}
        if self.toss is not None and self.toss.winner_team_id not in team_ids:
            raise ValueError("Toss winner must be one of the match teams.")
        if self.lineups:
            lineup_teams = [lineup.team_id for lineup in self.lineups]
            if len(lineup_teams) != 2 or set(lineup_teams) != team_ids:
                raise ValueError("A complete match line-up must contain one XI for each match team.")
            players_by_team = {
                self.team_a.team_id: {player.player_id for player in self.team_a.players},
                self.team_b.team_id: {player.player_id for player in self.team_b.players},
            }
            for lineup in self.lineups:
                registered = players_by_team[lineup.team_id]
                if registered and not set(lineup.player_ids).issubset(registered):
                    raise ValueError("Every selected player must belong to that team's roster.")
        if self.result is not None:
            if self.status is not MatchStatus.COMPLETED:
                raise ValueError("A match result requires completed match status.")
            if self.result.winner_team_id is not None and self.result.winner_team_id not in team_ids:
                raise ValueError("Winning team must be one of the match teams.")
        if self.status is MatchStatus.COMPLETED and self.result is None:
            raise ValueError("A completed match must have a result.")
