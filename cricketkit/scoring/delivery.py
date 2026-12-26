"""Models for individual cricket deliveries and extras."""

from dataclasses import dataclass

from cricketkit.scoring.dismissals import Dismissal


@dataclass(frozen=True, slots=True)
class Extras:
    """Runs not credited to the batter."""

    wides: int = 0
    no_balls: int = 0
    byes: int = 0
    leg_byes: int = 0
    penalty_runs: int = 0

    def __post_init__(self) -> None:
        values = (self.wides, self.no_balls, self.byes, self.leg_byes, self.penalty_runs)
        if any(value < 0 for value in values):
            raise ValueError("Extras cannot be negative.")
        if self.wides and (self.no_balls or self.byes or self.leg_byes):
            raise ValueError("Wides cannot be combined with no-balls, byes, or leg-byes.")

    @property
    def total(self) -> int:
        return self.wides + self.no_balls + self.byes + self.leg_byes + self.penalty_runs


@dataclass(frozen=True, slots=True)
class Delivery:
    """A recorded delivery with optional player and dismissal attribution."""

    batter_runs: int = 0
    extras: Extras = Extras()
    wicket: bool = False
    striker_id: str | None = None
    non_striker_id: str | None = None
    bowler_id: str | None = None
    dismissal: Dismissal | None = None

    def __post_init__(self) -> None:
        if self.batter_runs < 0:
            raise ValueError("Batter runs cannot be negative.")
        for value in (self.striker_id, self.non_striker_id, self.bowler_id):
            if value is not None and not value.strip():
                raise ValueError("Player IDs cannot be empty.")
        if self.striker_id is not None and self.striker_id == self.non_striker_id:
            raise ValueError("Striker and non-striker must be different players.")
        if self.dismissal is not None and not self.wicket:
            object.__setattr__(self, "wicket", True)

    @property
    def total_runs(self) -> int:
        return self.batter_runs + self.extras.total

    @property
    def is_legal(self) -> bool:
        return self.extras.wides == 0 and self.extras.no_balls == 0
