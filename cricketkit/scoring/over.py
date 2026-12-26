"""Over-level delivery tracking and bowler consistency."""

from dataclasses import dataclass, field

from cricketkit.scoring.delivery import Delivery


@dataclass(slots=True)
class Over:
    """A single over, containing up to six legal deliveries."""

    number: int
    bowler_id: str | None = None
    _deliveries: list[Delivery] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.number < 1:
            raise ValueError("Over numbers start at 1.")
        if self.bowler_id is not None and not self.bowler_id.strip():
            raise ValueError("Bowler ID cannot be empty.")

    @property
    def deliveries(self) -> tuple[Delivery, ...]:
        return tuple(self._deliveries)

    @property
    def legal_balls(self) -> int:
        return sum(delivery.is_legal for delivery in self._deliveries)

    @property
    def is_complete(self) -> bool:
        return self.legal_balls == 6

    @property
    def total_runs(self) -> int:
        return sum(delivery.total_runs for delivery in self._deliveries)

    @property
    def wickets(self) -> int:
        return sum(delivery.dismissal is not None or delivery.wicket for delivery in self._deliveries)

    def add_delivery(self, delivery: Delivery) -> None:
        if self.is_complete:
            raise ValueError("Cannot add a delivery to a completed over.")
        if self.bowler_id is not None and delivery.bowler_id not in (None, self.bowler_id):
            raise ValueError("A bowler cannot change during an over.")
        if self.bowler_id is None and delivery.bowler_id is not None:
            self.bowler_id = delivery.bowler_id
        if self.legal_balls >= 6 and delivery.is_legal:
            raise ValueError("An over cannot contain more than six legal deliveries.")
        self._deliveries.append(delivery)
