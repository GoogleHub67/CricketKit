import pytest

from cricketkit import Player
from cricketkit.scoring import Delivery, Dismissal, DismissalType, Extras, Innings


def test_delivery_total_includes_batter_runs_and_extras() -> None:
    delivery = Delivery(batter_runs=4, extras=Extras(no_balls=1))
    assert delivery.total_runs == 5


def test_wide_is_not_a_legal_delivery() -> None:
    assert not Delivery(extras=Extras(wides=1)).is_legal


def test_no_ball_is_not_legal_but_can_include_byes() -> None:
    delivery = Delivery(extras=Extras(no_balls=1, byes=2))
    assert not delivery.is_legal
    assert delivery.total_runs == 3


@pytest.mark.parametrize(
    ("wides", "no_balls", "byes", "leg_byes"),
    [(1, 1, 0, 0), (1, 0, 1, 0), (1, 0, 0, 1)],
)
def test_wides_cannot_be_combined_with_other_delivery_extras(
    wides: int, no_balls: int, byes: int, leg_byes: int
) -> None:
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
    innings.add_delivery(Delivery(
        striker_id="batter", bowler_id="bowler",
        dismissal=Dismissal(DismissalType.BOWLED, "batter"),
    ))
    batting = innings.batting_scorecard[0]
    bowling = innings.bowling_scorecard[0]
    assert (batting.runs, batting.fours, batting.dismissal) == (4, 1, "bowled")
    assert (bowling.legal_balls, bowling.wickets, bowling.runs_conceded) == (2, 1, 4)


def test_run_out_is_not_credited_to_bowler() -> None:
    innings = Innings()
    innings.add_delivery(Delivery(
        striker_id="batter", bowler_id="bowler",
        dismissal=Dismissal(DismissalType.RUN_OUT, "batter", "fielder"),
    ))
    assert innings.bowling_scorecard[0].wickets == 0
