"""Partnership, fall-of-wicket, fielding and over analytics from delivery records."""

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
class OverSummary:
    """Aggregate scoring and batting events for one completed or partial over."""
    over_number: int
    runs: int
    wickets: int
    legal_balls: int
    batter_runs: int
    extras: int
    boundaries: int
    dot_balls: int

    @property
    def run_rate(self) -> float:
        return self.runs * 6 / self.legal_balls if self.legal_balls else 0.0


@dataclass(frozen=True, slots=True)
class InningsAnalytics:
    partnerships: tuple[Partnership, ...]
    fall_of_wickets: tuple[FallOfWicket, ...]
    highest_partnership: Partnership | None
    fielding_figures: tuple[FielderFigures, ...]
    overs: tuple[OverSummary, ...]


def innings_analytics(deliveries: tuple[Delivery, ...] | list[Delivery]) -> InningsAnalytics:
    """Calculate partnerships, fall-of-wicket entries, fielding and over figures."""
    total = legal_balls = partnership_runs = partnership_balls = wicket = 0
    batter_a: str | None = None
    batter_b: str | None = None
    partnerships: list[Partnership] = []
    falls: list[FallOfWicket] = []
    fielding: dict[str, list[int]] = {}
    overs: list[OverSummary] = []
    over_runs = over_wickets = over_legal = over_batter_runs = 0
    over_extras = over_boundaries = over_dots = 0

    for delivery in deliveries:
        if batter_a is None:
            batter_a = delivery.striker_id
        if batter_b is None:
            batter_b = delivery.non_striker_id
        total += delivery.total_runs
        partnership_runs += delivery.total_runs
        over_runs += delivery.total_runs
        over_batter_runs += delivery.batter_runs
        over_extras += delivery.extras.total
        if delivery.batter_runs in (4, 6):
            over_boundaries += 1
        if delivery.total_runs == 0:
            over_dots += 1
        if delivery.is_legal:
            legal_balls += 1
            partnership_balls += 1
            over_legal += 1
        dismissal = delivery.dismissal
        if dismissal is not None:
            wicket += 1
            over_wickets += 1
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

        if over_legal == 6:
            overs.append(OverSummary(
                len(overs) + 1, over_runs, over_wickets, over_legal,
                over_batter_runs, over_extras, over_boundaries, over_dots,
            ))
            over_runs = over_wickets = over_legal = over_batter_runs = 0
            over_extras = over_boundaries = over_dots = 0

    if over_runs or over_wickets or over_legal or over_extras:
        overs.append(OverSummary(
            len(overs) + 1, over_runs, over_wickets, over_legal,
            over_batter_runs, over_extras, over_boundaries, over_dots,
        ))
    if partnership_runs or partnership_balls or not partnerships:
        partnerships.append(Partnership(wicket + 1, batter_a, batter_b, partnership_runs, partnership_balls))
    highest = max(partnerships, key=lambda item: item.runs, default=None)
    fielding_figures = tuple(
        FielderFigures(fielder_id, *counts)
        for fielder_id, counts in sorted(fielding.items())
    )
    return InningsAnalytics(
        tuple(partnerships), tuple(falls), highest, fielding_figures, tuple(overs)
    )
