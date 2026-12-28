"""Models for individual cricket deliveries and extras."""

from dataclasses import dataclass

from cricketkit.scoring.dismissals import Dismissal


@dataclass(frozen=True, slots=True)
class Extras:
    """Runs not credited to the batter on a delivery."""

    wides: int = 0
    no_balls: int = 0
    byes: int = 0
    leg_byes: int = 0
    penalty_runs: int = 0

    def __post_init__(self) -> None:
        values = (self.wides, self.no_balls, self.byes, self.leg_byes, self.penalty_runs)
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in values):
            raise ValueError("Extras must be non-negative integers.")
        if self.wides and (self.no_balls or self.byes or self.leg_byes):
            raise ValueError("Wides cannot be combined with no-balls, byes, or leg-byes.")
        if self.byes and self.leg_byes:
            raise ValueError("Byes and leg-byes cannot be awarded together.")

    @property
    def total(self) -> int:
        return self.wides + self.no_balls + self.byes + self.leg_byes + self.penalty_runs


@dataclass(frozen=True, slots=True)
class RunOutDetails:
    """Adjudication facts needed for Laws 18 and 38."""

    completed_runs: int
    crossed_at_dismissal: bool
    ball_touched_fielder: bool = True
    striker_attempting_run: bool = True
    wicketkeeper_only: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.completed_runs, int) or isinstance(self.completed_runs, bool) or self.completed_runs < 0:
            raise ValueError("Completed runs must be a non-negative integer.")
        if not all(isinstance(v, bool) for v in (
            self.crossed_at_dismissal, self.ball_touched_fielder,
            self.striker_attempting_run, self.wicketkeeper_only
        )):
            raise ValueError("Run-out adjudication flags must be booleans.")


@dataclass(frozen=True, slots=True)
class PreDeliveryRunOut:
    """Law 38.3 non-striker dismissal in the pre-delivery window."""

    non_striker_id: str
    left_before_arm_high_point: bool
    wicket_broken_by_bowler: bool
    ball_delivered: bool
    wicket_broken_before_arm_high_point: bool = True
    appealed: bool = True

    def __post_init__(self) -> None:
        if not self.non_striker_id.strip():
            raise ValueError("Non-striker ID cannot be empty.")
        if not all(isinstance(v, bool) for v in (
            self.left_before_arm_high_point, self.wicket_broken_by_bowler,
            self.ball_delivered, self.wicket_broken_before_arm_high_point, self.appealed
        )):
            raise ValueError("Pre-delivery run-out flags must be booleans.")
        if not self.left_before_arm_high_point or not self.wicket_broken_by_bowler or not self.wicket_broken_before_arm_high_point or not self.appealed:
            raise ValueError("The facts do not establish a Law 38.3 dismissal.")


@dataclass(frozen=True, slots=True)
class Delivery:
    """A recorded delivery with validated extras and dismissal attribution."""

    batter_runs: int = 0
    extras: Extras = Extras()
    wicket: bool = False
    striker_id: str | None = None
    non_striker_id: str | None = None
    bowler_id: str | None = None
    dismissal: Dismissal | None = None
    batters_crossed: bool = False
    run_out: RunOutDetails | None = None
    obstruction_prevented_catch: bool = False
    obstruction_not_out_end: str | None = None
    running_runs: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.batter_runs, int) or isinstance(self.batter_runs, bool) or self.batter_runs < 0:
            raise ValueError("Batter runs must be a non-negative integer.")
        for value in (self.striker_id, self.non_striker_id, self.bowler_id):
            if value is not None and not value.strip():
                raise ValueError("Player IDs cannot be empty.")
        if self.striker_id is not None and self.striker_id == self.non_striker_id:
            raise ValueError("Striker and non-striker must be different players.")
        if (self.extras.byes or self.extras.leg_byes) and self.batter_runs:
            raise ValueError("Byes and leg-byes cannot be combined with batter runs.")
        if self.extras.wides and self.batter_runs:
            raise ValueError("Wides cannot be combined with batter runs.")
        if self.running_runs is not None and (not isinstance(self.running_runs, int) or isinstance(self.running_runs, bool) or self.running_runs < 0):
            raise ValueError("Running runs must be a non-negative integer.")
        if not isinstance(self.obstruction_prevented_catch, bool):
            raise ValueError("obstruction_prevented_catch must be a boolean.")
        if self.obstruction_not_out_end not in (None, "striker", "non_striker"):
            raise ValueError("obstruction_not_out_end must be 'striker' or 'non_striker'.")
        if self.dismissal is not None and self.dismissal.kind.value == "obstructing_field" and self.obstruction_prevented_catch and self.obstruction_not_out_end is None:
            raise ValueError("The fielding captain's selected end is required when obstruction prevents a catch.")
        if self.run_out is not None and (self.dismissal is None or self.dismissal.kind.value != "run_out"):
            raise ValueError("Run-out details require a Run out dismissal.")
        if self.dismissal is not None and self.dismissal.kind.value == "run_out" and self.run_out is not None:
            if not self.run_out.ball_touched_fielder:
                raise ValueError("A run-out is not valid if the delivered ball had not contacted a fielder.")
            if self.extras.no_balls and self.run_out.wicketkeeper_only and not self.run_out.striker_attempting_run:
                if self.striker_id is None:
                    raise ValueError("Striker identity is required to apply the No-ball wicketkeeper-only exception.")
                if self.dismissal.player_id == self.striker_id:
                    raise ValueError("The striker is not out Run out on this No-ball wicketkeeper-only exception.")
            if self.run_out.completed_runs != self.batter_runs + self.extras.byes + self.extras.leg_byes + (self.running_runs or 0):
                raise ValueError("Completed runs must equal batter runs plus completed byes/leg-byes.")
        if not isinstance(self.batters_crossed, bool):
            raise ValueError("batters_crossed must be a boolean.")
        if self.batters_crossed and (self.dismissal is None or self.dismissal.kind.value not in {"run_out", "obstructing_field"}):
            raise ValueError("Crossing at dismissal can only be recorded for Run out or Obstructing the field.")
        if self.dismissal is not None:
            if not self.dismissal.is_valid_on(
                is_wide=bool(self.extras.wides),
                is_no_ball=bool(self.extras.no_balls),
            ):
                raise ValueError("This dismissal is not valid for the delivery type.")
            if not self.wicket:
                object.__setattr__(self, "wicket", True)

    @property
    def total_runs(self) -> int:
        penalties = self.extras.wides + self.extras.no_balls + self.extras.penalty_runs
        if self.dismissal is not None and self.dismissal.kind.value == "run_out":
            completed = self.run_out.completed_runs if self.run_out is not None else (
                self.batter_runs + self.extras.byes + self.extras.leg_byes
            )
            return completed + penalties
        if self.dismissal is not None and self.dismissal.kind.value == "obstructing_field":
            if self.obstruction_prevented_catch:
                return penalties
            return self.batter_runs + self.extras.byes + self.extras.leg_byes + (self.running_runs or 0) + penalties
        if self.dismissal is not None:
            return penalties
        return self.batter_runs + self.extras.total + (self.running_runs or 0)

    @property
    def credited_batter_runs(self) -> int:
        if self.dismissal is not None:
            kind = self.dismissal.kind.value
            if kind not in {"run_out", "obstructing_field"}:
                return 0
            if kind == "obstructing_field" and self.obstruction_prevented_catch:
                return 0
        return self.batter_runs

    @property
    def credited_batter_runs(self) -> int:
        """Runs credited to the striker after applying dismissal-specific rules."""
        if self.dismissal is not None:
            kind = self.dismissal.kind.value
            if kind not in {"run_out", "obstructing_field"}:
                return 0
            if kind == "obstructing_field" and self.obstruction_prevented_catch:
                return 0
        return self.batter_runs

    @property
    def completed_running_runs(self) -> int:
        if self.dismissal is not None:
            kind = self.dismissal.kind.value
            if kind == "run_out":
                return self.run_out.completed_runs if self.run_out is not None else self.batter_runs + self.extras.byes + self.extras.leg_byes + (self.running_runs or 0)
            if kind == "obstructing_field":
                return 0 if self.obstruction_prevented_catch else self.batter_runs + self.extras.byes + self.extras.leg_byes + (self.running_runs or 0)
            return 0
        return self.batter_runs + self.extras.byes + self.extras.leg_byes + (self.running_runs or 0)

    @property
    def is_legal(self) -> bool:
        return self.extras.wides == 0 and self.extras.no_balls == 0
