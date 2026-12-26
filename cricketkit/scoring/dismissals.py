"""Dismissal types and their scorekeeping attribution rules."""

from dataclasses import dataclass
from enum import Enum


class DismissalType(str, Enum):
    BOWLED = "bowled"
    CAUGHT = "caught"
    LBW = "lbw"
    RUN_OUT = "run_out"
    STUMPED = "stumped"
    HIT_WICKET = "hit_wicket"
    HIT_BALL_TWICE = "hit_ball_twice"
    OBSTRUCTING_FIELD = "obstructing_field"
    TIMED_OUT = "timed_out"
    RETIRED_OUT = "retired_out"


_BOWLER_CREDITED = {
    DismissalType.BOWLED,
    DismissalType.CAUGHT,
    DismissalType.LBW,
    DismissalType.STUMPED,
    DismissalType.HIT_WICKET,
}


@dataclass(frozen=True, slots=True)
class Dismissal:
    """A batter's dismissal and optional assisting fielder."""

    kind: DismissalType
    player_id: str
    fielder_id: str | None = None

    def __post_init__(self) -> None:
        if not self.player_id.strip():
            raise ValueError("Dismissed player ID cannot be empty.")
        if self.fielder_id is not None and not self.fielder_id.strip():
            raise ValueError("Fielder ID cannot be empty.")

    @property
    def counts_as_bowler_wicket(self) -> bool:
        """Whether the dismissal is credited to the bowler."""
        return self.kind in _BOWLER_CREDITED
