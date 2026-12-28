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
        over_batter_runs += delivery.credited_batter_runs
        over_extras += delivery.extras.total + (delivery.running_runs or 0)
        if delivery.credited_batter_runs in (4, 6):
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


@dataclass(frozen=True, slots=True)
class ChaseProgress:
    """Live limited-overs chase requirements derived from the current innings."""
    target: int
    score: int
    legal_balls: int
    balls_remaining: int
    runs_required: int
    current_run_rate: float
    required_run_rate: float | None
    status: str


def chase_progress(
    *, target: int, score: int, legal_balls: int, overs_limit: int
) -> ChaseProgress:
    """Calculate chase rates and completion state for a limited-overs innings."""
    values = (target, score, legal_balls, overs_limit)
    if any(not isinstance(value, int) or isinstance(value, bool) for value in values):
        raise ValueError("Chase values must be integers.")
    if target < 1 or score < 0 or legal_balls < 0 or overs_limit < 1:
        raise ValueError("Target and overs must be positive; score and balls cannot be negative.")

    total_balls = overs_limit * 6
    balls_remaining = max(0, total_balls - legal_balls)
    runs_required = max(0, target - score)
    current_rate = score * 6 / legal_balls if legal_balls else 0.0
    required_rate = (
        runs_required * 6 / balls_remaining
        if balls_remaining and runs_required else
        0.0 if not runs_required else None
    )
    status = "won" if runs_required == 0 else "lost" if balls_remaining == 0 else "in_progress"
    return ChaseProgress(
        target, score, legal_balls, balls_remaining, runs_required,
        current_rate, required_rate, status,
    )


@dataclass(frozen=True, slots=True)
class BatterFigures:
    """One batter's innings contribution."""
    batter_id: str
    runs: int
    balls_faced: int
    fours: int
    sixes: int
    dismissed: bool
    dismissal_type: DismissalType | None

    @property
    def strike_rate(self) -> float:
        return self.runs * 100 / self.balls_faced if self.balls_faced else 0.0


@dataclass(frozen=True, slots=True)
class BowlerFigures:
    """One bowler's innings figures, using legal-ball and conceded-run rules."""
    bowler_id: str
    legal_balls: int
    runs_conceded: int
    wickets: int

    @property
    def overs(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def economy(self) -> float:
        return self.runs_conceded * 6 / self.legal_balls if self.legal_balls else 0.0


@dataclass(frozen=True, slots=True)
class PlayerInningsFigures:
    """Batting and bowling contributions for the players in an innings."""
    batting: tuple[BatterFigures, ...]
    bowling: tuple[BowlerFigures, ...]


def player_innings_figures(
    deliveries: tuple[Delivery, ...] | list[Delivery],
) -> PlayerInningsFigures:
    """Calculate batter and bowler figures from a sequence of deliveries.

    Wides do not count as balls faced; no-balls do. Byes and leg-byes are
    excluded from the bowler's conceded runs. Only bowler-credited dismissals
    contribute to bowling wickets.
    """
    batting: dict[str, list[object]] = {}
    bowling: dict[str, list[int]] = {}

    for delivery in deliveries:
        striker = delivery.striker_id
        if striker is not None:
            values = batting.setdefault(striker, [0, 0, 0, 0, False, None])
            values[0] += delivery.credited_batter_runs
            if not delivery.extras.wides:
                values[1] += 1
            if delivery.credited_batter_runs == 4:
                values[2] += 1
            elif delivery.credited_batter_runs == 6:
                values[3] += 1
            if delivery.dismissal is not None and delivery.dismissal.player_id == striker:
                values[4] = True
                values[5] = delivery.dismissal.kind

        bowler = delivery.bowler_id
        if bowler is not None:
            values = bowling.setdefault(bowler, [0, 0, 0])
            if delivery.is_legal:
                values[0] += 1
            values[1] += delivery.credited_batter_runs + delivery.extras.wides + delivery.extras.no_balls + (delivery.running_runs or 0 if delivery.extras.wides else 0)
            if delivery.dismissal is not None and delivery.dismissal.counts_as_bowler_wicket:
                values[2] += 1

    batting_figures = tuple(
        BatterFigures(player_id, int(values[0]), int(values[1]), int(values[2]),
                      int(values[3]), bool(values[4]), values[5])
        for player_id, values in sorted(batting.items())
    )
    bowling_figures = tuple(
        BowlerFigures(player_id, *values)
        for player_id, values in sorted(bowling.items())
    )
    return PlayerInningsFigures(batting_figures, bowling_figures)

@dataclass(frozen=True, slots=True)
class BowlingSpell:
    """A continuous bowling spell, ending when another bowler takes over."""
    bowler_id: str
    spell_number: int
    start_over: int
    end_over: int
    legal_balls: int
    runs_conceded: int
    wickets: int

    @property
    def overs(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def economy(self) -> float:
        return self.runs_conceded * 6 / self.legal_balls if self.legal_balls else 0.0


def bowling_spells(deliveries: tuple[Delivery, ...] | list[Delivery]) -> tuple[BowlingSpell, ...]:
    """Split bowling spells whenever the bowler changes; a returning bowler starts a new spell."""
    result: list[BowlingSpell] = []
    counts: dict[str, int] = {}
    active = None
    legal = runs = wickets = 0
    start_over = end_over = innings_legal = 1
    def finish() -> None:
        nonlocal active, legal, runs, wickets
        if active is not None:
            result.append(BowlingSpell(active, counts[active], start_over, max(start_over, end_over), legal, runs, wickets))
        active = None
        legal = runs = wickets = 0
    innings_legal = 0
    for delivery in deliveries:
        bowler = delivery.bowler_id
        if bowler != active:
            finish()
            if bowler is not None:
                counts[bowler] = counts.get(bowler, 0) + 1
                active = bowler
                start_over = innings_legal // 6 + 1
        if bowler is not None:
            end_over = innings_legal // 6 + 1
            legal += int(delivery.is_legal)
            runs += delivery.credited_batter_runs + delivery.extras.wides + delivery.extras.no_balls + ((delivery.running_runs or 0) if delivery.extras.wides else 0)
            wickets += int(delivery.dismissal is not None and delivery.dismissal.counts_as_bowler_wicket)
        if delivery.is_legal:
            innings_legal += 1
    finish()
    return tuple(result)


@dataclass(frozen=True, slots=True)
class InningsComparison:
    first_runs: int
    first_wickets: int
    first_legal_balls: int
    second_runs: int
    second_wickets: int
    second_legal_balls: int
    run_difference: int
    run_rate_difference: float

    @property
    def leader(self) -> str:
        return "first" if self.run_difference > 0 else "second" if self.run_difference < 0 else "level"


def compare_innings(first: tuple[Delivery, ...] | list[Delivery], second: tuple[Delivery, ...] | list[Delivery]) -> InningsComparison:
    """Compare innings totals, wickets, legal balls and run rates."""
    def totals(items):
        return (sum(d.total_runs for d in items), sum(d.dismissal is not None or d.wicket for d in items), sum(d.is_legal for d in items))
    ar, aw, ab = totals(first)
    br, bw, bb = totals(second)
    rate_a = ar * 6 / ab if ab else 0.0
    rate_b = br * 6 / bb if bb else 0.0
    return InningsComparison(ar, aw, ab, br, bw, bb, ar - br, rate_a - rate_b)


@dataclass(frozen=True, slots=True)
class PlayerOfMatchCandidate:
    """Explainable shortlist score, not an official award decision."""
    player_id: str
    batting_runs: int
    wickets: int
    fielding_dismissals: int
    points: int


def player_of_match_candidates(innings_deliveries: tuple[tuple[Delivery, ...] | list[Delivery], ...]) -> tuple[PlayerOfMatchCandidate, ...]:
    """Rank players: runs + 20 per bowler wicket + 10 per fielding dismissal."""
    totals: dict[str, list[int]] = {}
    for deliveries in innings_deliveries:
        figures = player_innings_figures(deliveries)
        for item in figures.batting:
            totals.setdefault(item.batter_id, [0, 0, 0])[0] += item.runs
        for item in figures.bowling:
            totals.setdefault(item.bowler_id, [0, 0, 0])[1] += item.wickets
        for item in innings_analytics(deliveries).fielding_figures:
            totals.setdefault(item.fielder_id, [0, 0, 0])[2] += item.dismissals
    candidates = [PlayerOfMatchCandidate(pid, v[0], v[1], v[2], v[0] + 20 * v[1] + 10 * v[2]) for pid, v in totals.items()]
    return tuple(sorted(candidates, key=lambda item: (-item.points, item.player_id)))
