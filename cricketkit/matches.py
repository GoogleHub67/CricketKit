"""Match, team, format, officials, and toss domain models."""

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
        """Return the scheduled overs per innings, or None for Test cricket."""
        return {
            MatchFormat.TEST: None,
            MatchFormat.ODI: 50,
            MatchFormat.T20: 20,
            MatchFormat.T10: 10,
        }[self]


class TossDecision(Enum):
    """The innings choice made by the team winning the toss."""

    BAT = "bat"
    BOWL = "bowl"


class MatchStatus(Enum):
    """High-level lifecycle state for a match."""

    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


@dataclass(frozen=True, slots=True)
class Team:
    """A team and its selected or registered players."""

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
class Toss:
    """The result of a match toss."""

    winner_team_id: str
    decision: TossDecision

    def __post_init__(self) -> None:
        if not self.winner_team_id.strip():
            raise ValueError("Toss winner team ID cannot be empty.")


@dataclass(frozen=True, slots=True)
class MatchOfficials:
    """Officials assigned to a match; unassigned roles remain None."""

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
class Match:
    """Immutable match metadata linking two teams and optional toss details."""

    match_id: str
    team_a: Team
    team_b: Team
    format: MatchFormat
    venue: str = ""
    scheduled_date: str | None = None
    toss: Toss | None = None
    status: MatchStatus = MatchStatus.SCHEDULED
    officials: MatchOfficials | None = None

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
        if self.toss is not None:
            team_ids = {self.team_a.team_id, self.team_b.team_id}
            if self.toss.winner_team_id not in team_ids:
                raise ValueError("Toss winner must be one of the match teams.")
