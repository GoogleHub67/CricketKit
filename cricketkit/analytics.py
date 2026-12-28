"""Partnership, fall-of-wicket and fielding analytics from delivery records."""

from dataclasses import dataclass

from cricketkit.scoring.delivery import Delivery
from cricketkit.scoring.dismissals import DismissalType


@dataclass(frozen=True, slots=True)
class Partnership:
    """Runs and legal balls added between successive dismissals."""
    wicket: int
    batter_a_id: str | None
    batter_b_id: str | None
    runs: int
    legal_balls: int


@dataclass(frozen=True, slots=True)
class FallOfWicket:
    """Score and over position when a batter was dismissed."""
    wicket: int
    score: int
    overs: str
    batter_id: str


@dataclass(frozen=True, slots=True)
class FielderFigures:
    """Dismissal contributions attributed to one fielder."""
    fielder_id: str
    catches: int = 0
    stumpings: int = 0
    run_outs: int = 0
    other_dismissals: int = 0

    @property
    def dismissals(self) -> int:
        return self.catches + self.stumpings + self.run_outs + self.other_dismissals


@dataclass(frozen=True, slots=True)
class InningsAnalytics:
    partnerships: tuple[Partnership, ...]
    fall_of_wickets: tuple[FallOfWicket, ...]
    highest_partnership: Partnership | None
    fielding_figures: tuple[FielderFigures, ...]


def innings_analytics(deliveries: tuple[Delivery, ...] | list[Delivery]) -> InningsAnalytics:
    """Calculate partnerships, fall-of-wicket entries and fielding figures."""
    total = legal_balls = partnership_runs = partnership_balls = wicket = 0
    batter_a: str | None = None
    batter_b: str | None = None
    partnerships: list[Partnership] = []
    falls: list[FallOfWicket] = []
    fielding: dict[str, list[int]] = {}

    for delivery in deliveries:
        if batter_a is None:
            batter_a = delivery.striker_id
        if batter_b is None:
            batter_b = delivery.non_striker_id
        total += delivery.total_runs
        partnership_runs += delivery.total_runs
        if delivery.is_legal:
            legal_balls += 1
            partnership_balls += 1
        dismissal = delivery.dismissal
        if dismissal is not None:
            wicket += 1
            partnerships.append(Partnership(wicket, batter_a, batter_b, partnership_runs, partnership_balls))
            falls.append(FallOfWicket(wicket, total, f"{legal_balls // 6}.{legal_balls % 6}", dismissal.player_id))
            if dismissal.fielder_id is not None:
                figures = fielding.setdefault(dismissal.fielder_id, [0, 0, 0, 0])
                category = {
                    DismissalType.CAUGHT: 0,
                    DismissalType.STUMPED: 1,
                    DismissalType.RUN_OUT: 2,
                }.get(dismissal.kind, 3)
                figures[category] += 1
            partnership_runs = partnership_balls = 0
            batter_a = batter_b = None

    if partnership_runs or partnership_balls or not partnerships:
        partnerships.append(Partnership(wicket + 1, batter_a, batter_b, partnership_runs, partnership_balls))
    highest = max(partnerships, key=lambda item: item.runs, default=None)
    fielding_figures = tuple(
        FielderFigures(fielder_id, *counts)
        for fielder_id, counts in sorted(fielding.items())
    )
    return InningsAnalytics(tuple(partnerships), tuple(falls), highest, fielding_figures)
