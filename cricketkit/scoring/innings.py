"""Innings-level aggregation for the CricketKit scoring engine."""

from dataclasses import dataclass, field

from cricketkit.scoring.delivery import Delivery


@dataclass(slots=True)
class Innings:
    """Accumulate deliveries and derive the current innings state.

    This first version tracks team totals only. Batter/bowler attribution,
    strike rotation, and dismissal types are planned follow-up features.
    """

    max_overs: int | None = None
    max_wickets: int = 10
    _deliveries: list[Delivery] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.max_overs is not None and self.max_overs <= 0:
            raise ValueError("Maximum overs must be positive.")
        if not 1 <= self.max_wickets <= 10:
            raise ValueError("Maximum wickets must be between 1 and 10.")

    @property
    def deliveries(self) -> tuple[Delivery, ...]:
        """Return an immutable snapshot of recorded deliveries."""
        return tuple(self._deliveries)

    @property
    def total_runs(self) -> int:
        return sum(delivery.total_runs for delivery in self._deliveries)

    @property
    def wickets(self) -> int:
        return sum(delivery.wicket for delivery in self._deliveries)

    @property
    def legal_balls(self) -> int:
        return sum(delivery.is_legal for delivery in self._deliveries)

    @property
    def overs(self) -> str:
        """Format legal balls as cricket overs, for example 12.3."""
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def is_complete(self) -> bool:
        """Whether the innings has reached its over or wicket limit."""
        all_out = self.wickets >= self.max_wickets
        overs_finished = (
            self.max_overs is not None
            and self.legal_balls >= self.max_overs * 6
        )
        return all_out or overs_finished

    def add_delivery(self, delivery: Delivery) -> None:
        """Record a delivery unless the innings is already complete."""
        if self.is_complete:
            raise ValueError("Cannot add a delivery to a completed innings.")
        self._deliveries.append(delivery)
