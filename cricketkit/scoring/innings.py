"""Innings-level aggregation and batter lifecycle management."""

from dataclasses import dataclass, field, replace

from cricketkit.scoring.delivery import Delivery, PreDeliveryRunOut
from cricketkit.scoring.over import Over
from cricketkit.scoring.scorecard import BattingCard, BowlingCard, build_scorecard


@dataclass(slots=True)
class Innings:
    """Accumulate deliveries, track batter availability, and derive scorecards."""

    max_overs: int | None = None
    max_wickets: int = 10
    striker_id: str | None = None
    non_striker_id: str | None = None
    enforce_bowler_limit: bool = True
    _deliveries: list[Delivery] = field(default_factory=list, init=False, repr=False)
    _overs: list[Over] = field(default_factory=list, init=False, repr=False)
    _retired_hurt: set[str] = field(default_factory=set, init=False, repr=False)
    _retired_out: set[str] = field(default_factory=set, init=False, repr=False)
    _pre_delivery_wickets: list[str] = field(default_factory=list, init=False, repr=False)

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
    def pre_delivery_wickets(self) -> tuple[str, ...]:
        return tuple(self._pre_delivery_wickets)

    @property
    def retired_hurt(self) -> tuple[str, ...]:
        return tuple(sorted(self._retired_hurt))

    @property
    def retired_out(self) -> tuple[str, ...]:
        return tuple(sorted(self._retired_out))

    @property
    def total_runs(self) -> int:
        return sum(delivery.total_runs for delivery in self._deliveries)

    @property
    def wickets(self) -> int:
        delivery_wickets = sum(
            delivery.dismissal is not None or delivery.wicket for delivery in self._deliveries
        )
        return delivery_wickets + len(self._retired_out) + len(self._pre_delivery_wickets)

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
    def max_bowler_overs(self) -> int | None:
        """Maximum overs per bowler for limited-overs innings (one-fifth rule)."""
        return (
            None
            if not self.enforce_bowler_limit or self.max_overs is None
            else max(1, (self.max_overs + 4) // 5)
        )

    @property
    def batting_scorecard(self) -> tuple[BattingCard, ...]:
        rows = {row.player_id: row for row in build_scorecard(self.deliveries)[0]}
        for player_id in self._pre_delivery_wickets:
            existing = rows.get(player_id)
            if existing is None:
                rows[player_id] = BattingCard(player_id, 0, 0, 0, 0, "run_out")
            else:
                rows[player_id] = replace(existing, dismissal="run_out")
        return tuple(rows.values())

    @property
    def bowling_scorecard(self) -> tuple[BowlingCard, ...]:
        return build_scorecard(self.deliveries)[1]

    def _validate_vacant_end(self, end: str) -> None:
        if end not in ("striker", "non_striker"):
            raise ValueError("End must be 'striker' or 'non_striker'.")
        if end == "striker" and self.striker_id is not None:
            raise ValueError("The striker position is not vacant.")
        if end == "non_striker" and self.non_striker_id is not None:
            raise ValueError("The non-striker position is not vacant.")

    def replace_batter(self, player_id: str, *, end: str) -> None:
        """Place a new batter in a vacant position after a dismissal."""
        if not player_id.strip():
            raise ValueError("Player ID cannot be empty.")
        if self.is_complete:
            raise ValueError("Cannot replace a batter in a completed innings.")
        self._validate_vacant_end(end)
        if player_id in (self.striker_id, self.non_striker_id):
            raise ValueError("Replacement batter is already active.")
        if player_id in self._retired_hurt or player_id in self._retired_out:
            raise ValueError("A retired batter must use the return process, if eligible.")
        if end == "striker":
            self.striker_id = player_id
        else:
            self.non_striker_id = player_id

    def retire_batter(self, player_id: str, *, retired_out: bool = False) -> None:
        """Record a batter retiring hurt or retiring out and vacate their position."""
        if self.is_complete:
            raise ValueError("Cannot retire a batter in a completed innings.")
        if player_id not in (self.striker_id, self.non_striker_id):
            raise ValueError("Only an active batter can retire.")
        if retired_out:
            self._retired_out.add(player_id)
        else:
            self._retired_hurt.add(player_id)
        if self.striker_id == player_id:
            self.striker_id = None
        else:
            self.non_striker_id = None

    def return_batter(self, player_id: str, *, end: str) -> None:
        """Allow a batter who retired hurt to resume in a vacant position."""
        if self.is_complete:
            raise ValueError("Cannot return a batter to a completed innings.")
        if player_id not in self._retired_hurt:
            raise ValueError("Only a batter who retired hurt can return.")
        self._validate_vacant_end(end)
        if end == "striker":
            self.striker_id = player_id
        else:
            self.non_striker_id = player_id
        self._retired_hurt.remove(player_id)

    def add_delivery(self, delivery: Delivery) -> None:
        if self.is_complete:
            raise ValueError("Cannot add a delivery to a completed innings.")
        striker = delivery.striker_id or self.striker_id
        non_striker = delivery.non_striker_id or self.non_striker_id
        if (striker is None) != (non_striker is None):
            raise ValueError("Both batting positions must be filled before recording a delivery.")
        if delivery.dismissal is not None and delivery.dismissal.player_id not in (striker, non_striker):
            raise ValueError("Dismissed player must be one of the active batters.")
        striker_only = {
            "bowled", "caught", "lbw", "stumped", "hit_wicket", "hit_ball_twice"
        }
        if delivery.dismissal is not None and delivery.dismissal.kind.value in striker_only:
            if delivery.dismissal.player_id != striker:
                raise ValueError("This dismissal type can only dismiss the striker.")

        over = self.current_over
        if delivery.bowler_id is not None:
            limit = self.max_bowler_overs
            bowled = sum(
                ball.is_legal for ball in self._deliveries
                if ball.bowler_id == delivery.bowler_id
            )
            if limit is not None and bowled >= limit * 6:
                raise ValueError(
                    f"Bowler has reached the maximum allocation of {limit} overs."
                )
        if over is None:
            if self._overs and delivery.bowler_id is not None:
                previous_bowler = self._overs[-1].bowler_id
                if previous_bowler == delivery.bowler_id:
                    raise ValueError("A bowler cannot bowl consecutive overs.")
            over = Over(number=len(self._overs) + 1, bowler_id=delivery.bowler_id)
            self._overs.append(over)
        over.add_delivery(delivery)
        self._deliveries.append(delivery)

        if striker is not None and non_striker is not None:
            running = delivery.completed_running_runs
            if running % 2:
                striker, non_striker = non_striker, striker
            crossed = (
                delivery.run_out.crossed_at_dismissal
                if delivery.run_out is not None
                else delivery.batters_crossed
            )
            if crossed and delivery.dismissal is not None and delivery.dismissal.kind.value in {"run_out", "obstructing_field"} and not delivery.obstruction_prevented_catch:
                striker, non_striker = non_striker, striker
            if delivery.is_legal and over.is_complete:
                striker, non_striker = non_striker, striker
            if delivery.dismissal is not None:
                dismissed = delivery.dismissal.player_id
                survivor = non_striker if dismissed == striker else striker
                if delivery.dismissal.kind.value == "obstructing_field" and delivery.obstruction_prevented_catch:
                    striker = survivor if delivery.obstruction_not_out_end == "striker" else None
                    non_striker = survivor if delivery.obstruction_not_out_end == "non_striker" else None
                else:
                    if dismissed == striker:
                        striker = None
                    elif dismissed == non_striker:
                        non_striker = None
            self.striker_id, self.non_striker_id = striker, non_striker

    def record_pre_delivery_run_out(self, event: PreDeliveryRunOut) -> None:
        """Apply a valid Law 38.3 dismissal; it never consumes a ball in the over."""
        if self.is_complete:
            raise ValueError("Cannot record a dismissal in a completed innings.")
        if event.non_striker_id != self.non_striker_id:
            raise ValueError("Law 38.3 applies to the active non-striker only.")
        self._pre_delivery_wickets.append(event.non_striker_id)
        self.non_striker_id = None
