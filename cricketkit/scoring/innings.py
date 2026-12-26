"""Innings-level aggregation for the CricketKit scoring engine."""

from dataclasses import dataclass, field

from cricketkit.scoring.delivery import Delivery
from cricketkit.scoring.over import Over
from cricketkit.scoring.scorecard import BattingCard, BowlingCard, build_scorecard


@dataclass(slots=True)
class Innings:
    """Accumulate deliveries and derive innings totals and scorecards."""

    max_overs: int | None = None
    max_wickets: int = 10
    striker_id: str | None = None
    non_striker_id: str | None = None
    _deliveries: list[Delivery] = field(default_factory=list, init=False, repr=False)
    _overs: list[Over] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.max_overs is not None and self.max_overs <= 0:
            raise ValueError("Maximum overs must be positive.")
        if not 1 <= self.max_wickets <= 10:
            raise ValueError("Maximum wickets must be between 1 and 10.")
        if self.striker_id is not None and self.striker_id == self.non_striker_id:
            raise ValueError("Striker and non-striker must be different players.")

    @property
    def deliveries(self) -> tuple[Delivery, ...]:
        return tuple(self._deliveries)

    @property
    def over_history(self) -> tuple[Over, ...]:
        return tuple(self._overs)

    @property
    def current_over(self) -> Over | None:
        return self._overs[-1] if self._overs and not self._overs[-1].is_complete else None

    @property
    def total_runs(self) -> int:
        return sum(delivery.total_runs for delivery in self._deliveries)

    @property
    def wickets(self) -> int:
        return sum(delivery.dismissal is not None or delivery.wicket for delivery in self._deliveries)

    @property
    def legal_balls(self) -> int:
        return sum(delivery.is_legal for delivery in self._deliveries)

    @property
    def overs(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def is_complete(self) -> bool:
        return self.wickets >= self.max_wickets or (
            self.max_overs is not None and self.legal_balls >= self.max_overs * 6
        )

    @property
    def batting_scorecard(self) -> tuple[BattingCard, ...]:
        return build_scorecard(self.deliveries)[0]

    @property
    def bowling_scorecard(self) -> tuple[BowlingCard, ...]:
        return build_scorecard(self.deliveries)[1]

    def replace_batter(self, player_id: str, *, end: str) -> None:
        """Place a new batter into a vacant striker or non-striker position."""
        if not player_id.strip():
            raise ValueError("Player ID cannot be empty.")
        if end not in ("striker", "non_striker"):
            raise ValueError("End must be 'striker' or 'non_striker'.")
        if player_id in (self.striker_id, self.non_striker_id):
            raise ValueError("Replacement batter is already active.")
        if end == "striker":
            if self.striker_id is not None:
                raise ValueError("The striker position is not vacant.")
            self.striker_id = player_id
        else:
            if self.non_striker_id is not None:
                raise ValueError("The non-striker position is not vacant.")
            self.non_striker_id = player_id

    def add_delivery(self, delivery: Delivery) -> None:
        if self.is_complete:
            raise ValueError("Cannot add a delivery to a completed innings.")
        striker = delivery.striker_id or self.striker_id
        non_striker = delivery.non_striker_id or self.non_striker_id
        if delivery.dismissal is not None and delivery.dismissal.player_id not in (striker, non_striker):
            raise ValueError("Dismissed player must be one of the active batters.")

        over = self.current_over
        if over is None:
            over = Over(number=len(self._overs) + 1, bowler_id=delivery.bowler_id)
            self._overs.append(over)
        over.add_delivery(delivery)
        self._deliveries.append(delivery)

        if striker is not None and non_striker is not None:
            if delivery.total_runs % 2:
                striker, non_striker = non_striker, striker
            if delivery.is_legal and over.is_complete:
                striker, non_striker = non_striker, striker
            if delivery.dismissal is not None:
                if delivery.dismissal.player_id == striker:
                    striker = None
                elif delivery.dismissal.player_id == non_striker:
                    non_striker = None
            self.striker_id, self.non_striker_id = striker, non_striker
