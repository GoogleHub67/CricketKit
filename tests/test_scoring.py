import pytest

from cricketkit import Player
from cricketkit.scoring import Delivery, Dismissal, DismissalType, Extras, Innings, Over


def test_delivery_total_includes_batter_runs_and_extras() -> None:
    delivery = Delivery(batter_runs=4, extras=Extras(no_balls=1))
    assert delivery.total_runs == 5


def test_wide_is_not_a_legal_delivery() -> None:
    assert not Delivery(extras=Extras(wides=1)).is_legal


def test_no_ball_is_not_legal_but_can_include_byes() -> None:
    delivery = Delivery(extras=Extras(no_balls=1, byes=2))
    assert not delivery.is_legal
    assert delivery.total_runs == 3


@pytest.mark.parametrize(("wides", "no_balls", "byes", "leg_byes"), [(1, 1, 0, 0), (1, 0, 1, 0), (1, 0, 0, 1)])
def test_wides_cannot_be_combined_with_other_delivery_extras(wides: int, no_balls: int, byes: int, leg_byes: int) -> None:
    with pytest.raises(ValueError):
        Extras(wides=wides, no_balls=no_balls, byes=byes, leg_byes=leg_byes)


def test_negative_extras_are_rejected() -> None:
    with pytest.raises(ValueError):
        Extras(no_balls=-1)


def test_innings_aggregates_runs_wickets_and_legal_balls() -> None:
    innings = Innings()
    innings.add_delivery(Delivery(batter_runs=4))
    innings.add_delivery(Delivery(extras=Extras(wides=1)))
    innings.add_delivery(Delivery(batter_runs=1, wicket=True))
    assert (innings.total_runs, innings.wickets, innings.legal_balls, innings.overs) == (6, 1, 2, "0.2")


def test_innings_completes_at_over_limit() -> None:
    innings = Innings(max_overs=1)
    for _ in range(6):
        innings.add_delivery(Delivery())
    assert innings.is_complete
    with pytest.raises(ValueError):
        innings.add_delivery(Delivery())


def test_wide_does_not_advance_over_limit() -> None:
    innings = Innings(max_overs=1)
    for _ in range(6):
        innings.add_delivery(Delivery(extras=Extras(wides=1)))
    assert innings.legal_balls == 0
    assert not innings.is_complete


def test_innings_completes_at_wicket_limit() -> None:
    innings = Innings(max_wickets=2)
    innings.add_delivery(Delivery(wicket=True))
    innings.add_delivery(Delivery(wicket=True))
    assert innings.is_complete


def test_innings_validates_limits() -> None:
    with pytest.raises(ValueError):
        Innings(max_overs=0)
    with pytest.raises(ValueError):
        Innings(max_wickets=11)


def test_player_requires_identity_and_name() -> None:
    assert Player("p1", "Aarav").name == "Aarav"
    with pytest.raises(ValueError):
        Player("", "Aarav")


def test_strike_rotates_on_odd_runs_and_end_of_over() -> None:
    innings = Innings(striker_id="a", non_striker_id="b", max_overs=2)
    innings.add_delivery(Delivery(batter_runs=1))
    assert (innings.striker_id, innings.non_striker_id) == ("b", "a")
    for _ in range(5):
        innings.add_delivery(Delivery())
    assert (innings.striker_id, innings.non_striker_id) == ("a", "b")


def test_dismissal_bowler_credit_rules() -> None:
    bowled = Dismissal(DismissalType.BOWLED, "batter")
    run_out = Dismissal(DismissalType.RUN_OUT, "batter", "fielder")
    assert bowled.counts_as_bowler_wicket
    assert not run_out.counts_as_bowler_wicket


def test_batting_and_bowling_scorecards_are_derived() -> None:
    innings = Innings(striker_id="batter", non_striker_id="partner")
    innings.add_delivery(Delivery(batter_runs=4, striker_id="batter", bowler_id="bowler"))
    innings.add_delivery(Delivery(striker_id="batter", bowler_id="bowler", dismissal=Dismissal(DismissalType.BOWLED, "batter")))
    batting = innings.batting_scorecard[0]
    bowling = innings.bowling_scorecard[0]
    assert (batting.runs, batting.fours, batting.dismissal) == (4, 1, "bowled")
    assert (bowling.legal_balls, bowling.wickets, bowling.runs_conceded) == (2, 1, 4)


def test_run_out_is_not_credited_to_bowler() -> None:
    innings = Innings(striker_id="batter", non_striker_id="partner")
    innings.add_delivery(Delivery(striker_id="batter", bowler_id="bowler", dismissal=Dismissal(DismissalType.RUN_OUT, "batter", "fielder")))
    assert innings.bowling_scorecard[0].wickets == 0


def test_run_out_without_crossing_leaves_survivor_at_non_striker_end() -> None:
    innings = Innings(striker_id="striker", non_striker_id="runner")
    innings.add_delivery(
        Delivery(
            striker_id="striker",
            non_striker_id="runner",
            dismissal=Dismissal(DismissalType.RUN_OUT, "striker", "fielder"),
        )
    )
    assert innings.striker_id is None
    assert innings.non_striker_id == "runner"


def test_run_out_after_crossing_leaves_survivor_at_striker_end() -> None:
    innings = Innings(striker_id="striker", non_striker_id="runner")
    innings.add_delivery(
        Delivery(
            striker_id="striker",
            non_striker_id="runner",
            dismissal=Dismissal(DismissalType.RUN_OUT, "striker", "fielder"),
            batters_crossed=True,
        )
    )
    assert innings.striker_id == "runner"
    assert innings.non_striker_id is None


def test_run_out_crossing_can_combine_with_completed_odd_runs() -> None:
    innings = Innings(striker_id="striker", non_striker_id="runner")
    innings.add_delivery(
        Delivery(
            batter_runs=1,
            striker_id="striker",
            non_striker_id="runner",
            dismissal=Dismissal(DismissalType.RUN_OUT, "striker", "fielder"),
            batters_crossed=True,
        )
    )
    assert innings.striker_id is None
    assert innings.non_striker_id == "runner"


def test_batters_crossed_requires_run_out_and_boolean_value() -> None:
    with pytest.raises(ValueError):
        Delivery(batters_crossed=True)
    with pytest.raises(ValueError):
        Delivery(
            dismissal=Dismissal(DismissalType.BOWLED, "batter"),
            batters_crossed=True,
        )
    with pytest.raises(ValueError):
        Delivery(batters_crossed=1)  # type: ignore[arg-type]


def test_over_counts_legal_deliveries_and_extras() -> None:
    over = Over(1, "bowler")
    over.add_delivery(Delivery(extras=Extras(wides=1), bowler_id="bowler"))
    for _ in range(6):
        over.add_delivery(Delivery(bowler_id="bowler"))
    assert over.is_complete
    assert over.legal_balls == 6
    assert over.total_runs == 1
    with pytest.raises(ValueError):
        over.add_delivery(Delivery(bowler_id="bowler"))


def test_over_rejects_bowler_change() -> None:
    over = Over(1, "bowler-a")
    with pytest.raises(ValueError):
        over.add_delivery(Delivery(bowler_id="bowler-b"))


def test_innings_starts_new_over_after_six_legal_balls_with_new_bowler() -> None:
    innings = Innings()
    for _ in range(6):
        innings.add_delivery(Delivery(bowler_id="bowler-a"))
    innings.add_delivery(Delivery(bowler_id="bowler-b"))
    assert len(innings.over_history) == 2
    assert innings.over_history[0].is_complete
    assert innings.over_history[1].legal_balls == 1


def test_bowler_cannot_bowl_consecutive_overs() -> None:
    innings = Innings()
    for _ in range(6):
        innings.add_delivery(Delivery(bowler_id="bowler-a"))
    with pytest.raises(ValueError, match="consecutive overs"):
        innings.add_delivery(Delivery(bowler_id="bowler-a"))


def test_limited_overs_bowler_allocation_is_one_fifth_of_innings() -> None:
    innings = Innings(max_overs=10)
    for bowler in ("a", "b", "a", "b"):
        for _ in range(6):
            innings.add_delivery(Delivery(bowler_id=f"bowler-{bowler}"))
    with pytest.raises(ValueError, match="maximum allocation of 2 overs"):
        innings.add_delivery(Delivery(bowler_id="bowler-a"))


def test_test_innings_has_no_limited_overs_bowler_cap() -> None:
    innings = Innings(max_overs=None)
    for over in range(3):
        bowler = f"bowler-{over % 2}"
        for _ in range(6):
            innings.add_delivery(Delivery(bowler_id=bowler))
    assert innings.legal_balls == 18


def test_replacement_batter_fills_vacant_position() -> None:
    innings = Innings(striker_id="out", non_striker_id="partner")
    innings.add_delivery(Delivery(striker_id="out", non_striker_id="partner", dismissal=Dismissal(DismissalType.BOWLED, "out")))
    assert innings.striker_id is None
    innings.replace_batter("incoming", end="striker")
    assert innings.striker_id == "incoming"
    assert innings.non_striker_id == "partner"


def test_replacement_requires_vacant_position_and_unique_player() -> None:
    innings = Innings(striker_id="a", non_striker_id="b")
    with pytest.raises(ValueError):
        innings.replace_batter("c", end="striker")
    with pytest.raises(ValueError):
        innings.replace_batter("a", end="non_striker")


@pytest.mark.parametrize(
    ("kind", "extras"),
    [
        (DismissalType.BOWLED, Extras(no_balls=1)),
        (DismissalType.CAUGHT, Extras(no_balls=1)),
        (DismissalType.LBW, Extras(no_balls=1)),
        (DismissalType.HIT_WICKET, Extras(wides=1)),
    ],
)
def test_dismissal_restrictions_for_wides_and_no_balls(kind: DismissalType, extras: Extras) -> None:
    dismissal = Dismissal(kind, "batter", "fielder" if kind == DismissalType.CAUGHT else None)
    with pytest.raises(ValueError):
        Delivery(extras=extras, dismissal=dismissal)


@pytest.mark.parametrize("kind", [DismissalType.RUN_OUT, DismissalType.OBSTRUCTING_FIELD])
def test_run_out_and_obstructing_field_can_be_recorded_on_no_ball(kind: DismissalType) -> None:
    delivery = Delivery(
        extras=Extras(no_balls=1),
        dismissal=Dismissal(kind, "batter"),
        striker_id="batter",
    )
    assert delivery.wicket
    assert not delivery.is_legal


def test_stumping_can_be_recorded_on_wide() -> None:
    delivery = Delivery(
        extras=Extras(wides=1),
        dismissal=Dismissal(DismissalType.STUMPED, "batter", "keeper"),
        striker_id="batter",
    )
    assert delivery.wicket


def test_timed_out_and_retired_out_are_not_delivery_dismissals() -> None:
    for kind in (DismissalType.TIMED_OUT, DismissalType.RETIRED_OUT):
        with pytest.raises(ValueError):
            Delivery(striker_id="batter", dismissal=Dismissal(kind, "batter"))


def test_caught_and_stumped_require_fielder() -> None:
    for kind in (DismissalType.CAUGHT, DismissalType.STUMPED):
        with pytest.raises(ValueError):
            Dismissal(kind, "batter")


def test_extras_reject_byes_and_leg_byes_together() -> None:
    with pytest.raises(ValueError):
        Extras(byes=1, leg_byes=1)


def test_byes_and_leg_byes_cannot_be_combined_with_batter_runs() -> None:
    with pytest.raises(ValueError):
        Delivery(batter_runs=1, extras=Extras(byes=1))
    with pytest.raises(ValueError):
        Delivery(batter_runs=1, extras=Extras(leg_byes=1))


def test_extras_must_be_non_negative_integers() -> None:
    with pytest.raises(ValueError):
        Extras(wides=1.5)
    with pytest.raises(ValueError):
        Extras(no_balls=True)


def test_dismissal_fielder_cannot_be_the_dismissed_batter() -> None:
    with pytest.raises(ValueError):
        Dismissal(DismissalType.CAUGHT, "batter", "batter")


def test_retired_hurt_vacates_position_without_adding_wicket() -> None:
    innings = Innings(striker_id="batter", non_striker_id="partner")
    innings.retire_batter("batter")
    assert innings.striker_id is None
    assert innings.non_striker_id == "partner"
    assert innings.wickets == 0
    assert innings.retired_hurt == ("batter",)


def test_retired_hurt_batter_can_return_to_vacant_position() -> None:
    innings = Innings(striker_id="batter", non_striker_id="partner")
    innings.retire_batter("batter")
    innings.replace_batter("temporary", end="striker")
    with pytest.raises(ValueError):
        innings.return_batter("batter", end="striker")
    innings.retire_batter("temporary")
    innings.return_batter("batter", end="striker")
    assert innings.striker_id == "batter"
    assert innings.retired_hurt == ("temporary",)


def test_retired_out_counts_as_a_wicket_and_cannot_return() -> None:
    innings = Innings(striker_id="batter", non_striker_id="partner", max_wickets=1)
    innings.retire_batter("batter", retired_out=True)
    assert innings.wickets == 1
    assert innings.is_complete
    with pytest.raises(ValueError):
        innings.return_batter("batter", end="striker")


def test_only_active_batters_can_retire() -> None:
    innings = Innings(striker_id="batter", non_striker_id="partner")
    with pytest.raises(ValueError):
        innings.retire_batter("unknown")


def test_returning_batter_requires_vacant_position() -> None:
    innings = Innings(striker_id="batter", non_striker_id="partner")
    innings.retire_batter("batter")
    innings.replace_batter("temporary", end="striker")
    with pytest.raises(ValueError):
        innings.return_batter("batter", end="striker")


def test_player_aware_innings_requires_both_batters_before_next_delivery() -> None:
    innings = Innings(striker_id="out", non_striker_id="partner")
    innings.add_delivery(Delivery(
        striker_id="out",
        non_striker_id="partner",
        dismissal=Dismissal(DismissalType.BOWLED, "out"),
    ))
    with pytest.raises(ValueError):
        innings.add_delivery(Delivery())



def test_bowling_scorecard_includes_maidens_wides_and_no_balls() -> None:
    innings = Innings()
    for _ in range(6):
        innings.add_delivery(Delivery(bowler_id="bowler-a"))
    innings.add_delivery(Delivery(extras=Extras(wides=1), bowler_id="bowler-b"))
    innings.add_delivery(Delivery(extras=Extras(no_balls=1), bowler_id="bowler-b"))
    card = {row.player_id: row for row in innings.bowling_scorecard}
    assert (card["bowler-a"].maidens, card["bowler-a"].runs_conceded) == (1, 0)
    assert (card["bowler-b"].wides, card["bowler-b"].no_balls) == (1, 1)



def test_run_out_uses_completed_runs_and_crossing_for_end_restoration() -> None:
    from cricketkit.scoring.delivery import RunOutDetails
    innings = Innings(striker_id="a", non_striker_id="b")
    innings.add_delivery(Delivery(
        batter_runs=1, striker_id="a", non_striker_id="b",
        dismissal=Dismissal(DismissalType.RUN_OUT, "a", "fielder"),
        run_out=RunOutDetails(completed_runs=1, crossed_at_dismissal=True),
    ))
    assert innings.total_runs == 1
    assert innings.striker_id is None
    assert innings.non_striker_id == "b"


def test_run_out_rejects_missing_fielder_contact() -> None:
    from cricketkit.scoring.delivery import RunOutDetails
    with pytest.raises(ValueError, match="contacted a fielder"):
        Delivery(
            dismissal=Dismissal(DismissalType.RUN_OUT, "a"), striker_id="a",
            run_out=RunOutDetails(0, False, ball_touched_fielder=False),
        )


def test_no_ball_wicketkeeper_only_exception_is_not_out() -> None:
    from cricketkit.scoring.delivery import RunOutDetails
    with pytest.raises(ValueError, match="wicketkeeper-only exception"):
        Delivery(
            extras=Extras(no_balls=1),
            dismissal=Dismissal(DismissalType.RUN_OUT, "a"), striker_id="a",
            run_out=RunOutDetails(0, False, striker_attempting_run=False, wicketkeeper_only=True),
        )


def test_obstructing_field_catch_prevented_disallows_runs() -> None:
    innings = Innings(striker_id="a", non_striker_id="b")
    innings.add_delivery(Delivery(
        batter_runs=3, striker_id="a", non_striker_id="b",
        dismissal=Dismissal(DismissalType.OBSTRUCTING_FIELD, "a"),
        obstruction_prevented_catch=True,
        obstruction_not_out_end="striker",
    ))
    assert innings.total_runs == 0


def test_striker_only_dismissal_rejects_non_striker() -> None:
    innings = Innings(striker_id="a", non_striker_id="b")
    with pytest.raises(ValueError, match="only dismiss the striker"):
        innings.add_delivery(Delivery(
            striker_id="a", non_striker_id="b",
            dismissal=Dismissal(DismissalType.BOWLED, "b"),
        ))


def test_pre_delivery_non_striker_run_out_does_not_count_as_ball() -> None:
    from cricketkit.scoring.delivery import PreDeliveryRunOut
    innings = Innings(striker_id="a", non_striker_id="b")
    innings.record_pre_delivery_run_out(PreDeliveryRunOut(
        non_striker_id="b", left_before_arm_high_point=True,
        wicket_broken_by_bowler=True, ball_delivered=False,
    ))
    assert innings.wickets == 1
    assert innings.legal_balls == 0
    assert innings.non_striker_id is None


def test_obstructing_field_completed_runs_stand_unless_catch_prevented() -> None:
    innings = Innings(striker_id="a", non_striker_id="b")
    innings.add_delivery(Delivery(
        batter_runs=2, striker_id="a", non_striker_id="b",
        dismissal=Dismissal(DismissalType.OBSTRUCTING_FIELD, "a"),
    ))
    assert innings.total_runs == 2



def test_dismissal_only_scores_penalties_except_run_out_and_obstruction() -> None:
    bowled = Delivery(
        batter_runs=4,
        striker_id="striker",
        dismissal=Dismissal(DismissalType.BOWLED, "striker"),
    )
    assert bowled.total_runs == 0
    assert bowled.credited_batter_runs == 0

    run_out = Delivery(
        batter_runs=1,
        striker_id="striker",
        dismissal=Dismissal(DismissalType.RUN_OUT, "striker"),
    )
    assert run_out.total_runs == 1
    assert run_out.credited_batter_runs == 1


def test_run_out_no_ball_keeps_penalty_and_completed_runs_only() -> None:
    from cricketkit.scoring.delivery import RunOutDetails
    delivery = Delivery(
        batter_runs=2,
        extras=Extras(no_balls=1),
        striker_id="striker",
        dismissal=Dismissal(DismissalType.RUN_OUT, "striker"),
        run_out=RunOutDetails(2, crossed_at_dismissal=True),
    )
    assert delivery.total_runs == 3



def test_no_ball_keeper_exception_does_not_protect_non_striker_run_out() -> None:
    from cricketkit.scoring.delivery import RunOutDetails
    delivery = Delivery(
        extras=Extras(no_balls=1),
        striker_id="striker",
        non_striker_id="runner",
        dismissal=Dismissal(DismissalType.RUN_OUT, "runner"),
        run_out=RunOutDetails(
            completed_runs=0,
            crossed_at_dismissal=False,
            striker_attempting_run=False,
            wicketkeeper_only=True,
        ),
    )
    assert delivery.total_runs == 1



def test_pre_delivery_run_out_rejects_wicket_broken_after_timing_window() -> None:
    from cricketkit.scoring.delivery import PreDeliveryRunOut
    with pytest.raises(ValueError, match="Law 38.3"):
        PreDeliveryRunOut(
            non_striker_id="runner",
            left_before_arm_high_point=True,
            wicket_broken_by_bowler=True,
            ball_delivered=False,
            wicket_broken_before_arm_high_point=False,
        )



def test_pre_delivery_run_out_appears_in_batting_scorecard() -> None:
    from cricketkit.scoring.delivery import PreDeliveryRunOut
    innings = Innings(striker_id="striker", non_striker_id="runner")
    innings.record_pre_delivery_run_out(PreDeliveryRunOut(
        non_striker_id="runner",
        left_before_arm_high_point=True,
        wicket_broken_by_bowler=True,
        ball_delivered=False,
    ))
    card = {row.player_id: row for row in innings.batting_scorecard}
    assert card["runner"].dismissal == "run_out"
    assert card["runner"].runs == 0
