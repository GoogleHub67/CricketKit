"""Pure cricket statistics calculations."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BattingStats:
    runs: int
    balls_faced: int
    fours: int = 0
    sixes: int = 0

    def __post_init__(self) -> None:
        values = (self.runs, self.balls_faced, self.fours, self.sixes)
        if any(value < 0 for value in values):
            raise ValueError("Batting statistics cannot be negative.")
        if self.fours * 4 + self.sixes * 6 > self.runs:
            raise ValueError("Boundary runs cannot exceed total runs.")

    @property
    def strike_rate(self) -> float:
        """Runs scored per 100 balls, or 0 when no balls were faced."""
        if self.balls_faced == 0:
            return 0.0
        return self.runs * 100 / self.balls_faced


@dataclass(frozen=True, slots=True)
class BowlingStats:
    balls_bowled: int
    runs_conceded: int
    wickets: int = 0
    maidens: int = 0

    def __post_init__(self) -> None:
        if min(self.balls_bowled, self.runs_conceded, self.wickets, self.maidens) < 0:
            raise ValueError("Bowling statistics cannot be negative.")
        if self.maidens * 6 > self.balls_bowled:
            raise ValueError("Maidens cannot exceed completed overs.")

    @property
    def overs(self) -> str:
        """Format completed overs and remaining legal balls (e.g. 12.3)."""
        return f"{self.balls_bowled // 6}.{self.balls_bowled % 6}"

    @property
    def economy(self) -> float:
        """Runs conceded per six legal balls."""
        if self.balls_bowled == 0:
            return 0.0
        return self.runs_conceded * 6 / self.balls_bowled


def run_rate(runs: int, legal_balls: int) -> float:
    """Calculate runs per over from legal balls faced."""
    if runs < 0 or legal_balls < 0:
        raise ValueError("Runs and legal balls cannot be negative.")
    if legal_balls == 0:
        return 0.0
    return runs * 6 / legal_balls
