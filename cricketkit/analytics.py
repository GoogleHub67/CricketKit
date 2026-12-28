"""Partnership and fall-of-wicket analytics derived from delivery records."""

from dataclasses import dataclass

from cricketkit.scoring.delivery import Delivery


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
class InningsAnalytics:
    partnerships: tuple[Partnership, ...]
    fall_of_wickets: tuple[FallOfWicket, ...]
    highest_partnership: Partnership | None


def innings_analytics(deliveries: tuple[Delivery, ...] | list[Delivery]) -> InningsAnalytics:
    """Calculate partnerships and fall-of-wicket entries from ordered deliveries."""
    total = legal_balls = partnership_runs = partnership_balls = wicket = 0
    batter_a: str | None = None
    batter_b: str | None = None
    partnerships: list[Partnership] = []
    falls: list[FallOfWicket] = []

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
        if delivery.dismissal is not None:
            wicket += 1
            partnerships.append(Partnership(wicket, batter_a, batter_b, partnership_runs, partnership_balls))
            falls.append(FallOfWicket(wicket, total, f"{legal_balls // 6}.{legal_balls % 6}", delivery.dismissal.player_id))
            partnership_runs = partnership_balls = 0
            batter_a = batter_b = None

    if partnership_runs or partnership_balls or not partnerships:
        partnerships.append(Partnership(wicket + 1, batter_a, batter_b, partnership_runs, partnership_balls))
    highest = max(partnerships, key=lambda item: item.runs, default=None)
    return InningsAnalytics(tuple(partnerships), tuple(falls), highest)
