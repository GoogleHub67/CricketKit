"""Derived batting and bowling scorecard rows."""

from dataclasses import dataclass

from cricketkit.scoring.delivery import Delivery


@dataclass(frozen=True, slots=True)
class BattingCard:
    player_id: str
    runs: int
    balls_faced: int
    fours: int
    sixes: int
    dismissal: str | None

    @property
    def strike_rate(self) -> float:
        return self.runs * 100 / self.balls_faced if self.balls_faced else 0.0


@dataclass(frozen=True, slots=True)
class BowlingCard:
    player_id: str
    legal_balls: int
    runs_conceded: int
    wickets: int
    maidens: int = 0
    wides: int = 0
    no_balls: int = 0

    @property
    def overs(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def economy(self) -> float:
        return self.runs_conceded * 6 / self.legal_balls if self.legal_balls else 0.0


def build_scorecard(deliveries: tuple[Delivery, ...]) -> tuple[tuple[BattingCard, ...], tuple[BowlingCard, ...]]:
    """Derive scorecard rows from recorded deliveries with player attribution."""
    batters: dict[str, dict[str, int | str | None]] = {}
    bowlers: dict[str, dict[str, int]] = {}
    over_bowlers: set[str] = set()
    over_runs = 0
    over_legal = 0
    maiden_bowlers: dict[str, int] = {}

    for ball in deliveries:
        striker = ball.striker_id
        if striker is not None:
            row = batters.setdefault(striker, {"runs": 0, "balls": 0, "fours": 0, "sixes": 0, "dismissal": None})
            row["runs"] = int(row["runs"]) + ball.credited_batter_runs
            if ball.extras.wides == 0:
                row["balls"] = int(row["balls"]) + 1
            if ball.credited_batter_runs == 4:
                row["fours"] = int(row["fours"]) + 1
            if ball.credited_batter_runs == 6:
                row["sixes"] = int(row["sixes"]) + 1
            if ball.dismissal is not None and ball.dismissal.player_id == striker:
                row["dismissal"] = ball.dismissal.kind.value

        bowler = ball.bowler_id
        if bowler is not None:
            row_b = bowlers.setdefault(bowler, {
                "balls": 0, "runs": 0, "wickets": 0, "wides": 0, "no_balls": 0, "maidens": 0
            })
            conceded = ball.credited_batter_runs + ball.extras.wides + ball.extras.no_balls + ((ball.running_runs or 0) if ball.extras.wides else 0) + (ball.running_runs or 0 if ball.extras.wides else 0)
            row_b["balls"] += int(ball.is_legal)
            row_b["runs"] += conceded
            row_b["wides"] += ball.extras.wides
            row_b["no_balls"] += ball.extras.no_balls
            if ball.dismissal is not None and ball.dismissal.counts_as_bowler_wicket:
                row_b["wickets"] += 1
            over_bowlers.add(bowler)
            over_runs += conceded
        over_legal += int(ball.is_legal)
        if over_legal == 6:
            if over_runs == 0 and len(over_bowlers) == 1:
                maiden_bowler = next(iter(over_bowlers))
                bowlers[maiden_bowler]["maidens"] += 1
            over_bowlers.clear()
            over_runs = over_legal = 0

    batting = tuple(
        BattingCard(pid, int(r["runs"]), int(r["balls"]), int(r["fours"]), int(r["sixes"]),
                    r["dismissal"] if isinstance(r["dismissal"], str) else None)
        for pid, r in batters.items()
    )
    bowling = tuple(
        BowlingCard(pid, r["balls"], r["runs"], r["wickets"],
                    r["maidens"], r["wides"], r["no_balls"])
        for pid, r in bowlers.items()
    )
    return batting, bowling
