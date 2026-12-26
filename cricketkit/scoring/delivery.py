"""Models for individual cricket deliveries and extras."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Extras:
    """Runs not credited to the batter.

    A no-ball may include byes or leg-byes. Wides cannot be combined
    with no-balls, byes, or leg-byes.
    """

    wides: int = 0
    no_balls: int = 0
    byes: int = 0
    leg_byes: int = 0
    penalty_runs: int = 0

    def __post_init__(self) -> None:
        values = (
            self.wides,
            self.no_balls,
            self.byes,
            self.leg_byes,
            self.penalty_runs,
        )
        if any(value < 0 for value in values):
            raise ValueError("Extras cannot be negative.")
        if self.wides and (self.no_balls or self.byes or self.leg_byes):
            raise ValueError("Wides cannot be combined with no-balls, byes, or leg-byes.")

    @property
    def total(self) -> int:
        """Return all extra runs."""
        return (
            self.wides
            + self.no_balls
            + self.byes
            + self.leg_byes
            + self.penalty_runs
        )


@dataclass(frozen=True, slots=True)
class Delivery:
    """A recorded delivery, including batter runs and any extras."""

    batter_runs: int = 0
    extras: Extras = Extras()
    wicket: bool = False

    def __post_init__(self) -> None:
        if self.batter_runs < 0:
            raise ValueError("Batter runs cannot be negative.")

    @property
    def total_runs(self) -> int:
        """Return batter runs plus extras."""
        return self.batter_runs + self.extras.total

    @property
    def is_legal(self) -> bool:
        """Wides and no-balls do not count as legal balls."""
        return self.extras.wides == 0 and self.extras.no_balls == 0
