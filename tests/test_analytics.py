from cricketkit.analytics import innings_analytics
from cricketkit.scoring import Delivery, Dismissal, DismissalType, Extras


def test_partnerships_split_at_dismissals_and_keep_unfinished_stand() -> None:
    deliveries = [
        Delivery(batter_runs=2, striker_id="a", non_striker_id="b"),
        Delivery(batter_runs=4, striker_id="a", non_striker_id="b"),
        Delivery(striker_id="a", non_striker_id="b", dismissal=Dismissal(DismissalType.BOWLED, "a")),
        Delivery(batter_runs=3, striker_id="c", non_striker_id="b"),
    ]
    result = innings_analytics(deliveries)
    assert [(p.wicket, p.runs, p.legal_balls) for p in result.partnerships] == [(1, 6, 3), (2, 3, 1)]
    assert result.highest_partnership == result.partnerships[0]


def test_fall_of_wicket_uses_cumulative_score_and_legal_ball_position() -> None:
    deliveries = [
        Delivery(batter_runs=1, striker_id="a", non_striker_id="b"),
        Delivery(extras=Extras(wides=1), striker_id="b", non_striker_id="a"),
        Delivery(batter_runs=2, striker_id="b", non_striker_id="a",
                 dismissal=Dismissal(DismissalType.RUN_OUT, "b", "fielder")),
    ]
    fall = innings_analytics(deliveries).fall_of_wickets[0]
    assert (fall.wicket, fall.score, fall.overs, fall.batter_id) == (1, 4, "0.2", "b")


def test_empty_innings_has_an_empty_first_partnership() -> None:
    result = innings_analytics([])
    assert len(result.partnerships) == 1
    assert result.partnerships[0].runs == 0
    assert result.fall_of_wickets == ()
