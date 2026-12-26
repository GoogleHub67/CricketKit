import pytest

from cricketkit.scoring import Delivery, Extras, Innings


def test_delivery_total_includes_batter_runs_and_extras() -> None:
    delivery = Delivery(batter_runs=4, extras=Extras(no_balls=1))
    assert delivery.total_runs == 5


def test_wide_is_not_a_legal_delivery() -> None:
    delivery = Delivery(extras=Extras(wides=1))
    assert not delivery.is_legal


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
        Delivery(extras=Extras(
            wides=wides,
            no_balls=no_balls,
            byes=byes,
            leg_byes=leg_byes,
        ))


def test_negative_extras_are_rejected() -> None:
    with pytest.raises(ValueError):
        Extras(no_balls=-1)


def test_innings_aggregates_runs_wickets_and_legal_balls() -> None:
    innings = Innings()
    innings.add_delivery(Delivery(batter_runs=4))
    innings.add_delivery(Delivery(extras=Extras(wides=1)))
    innings.add_delivery(Delivery(batter_runs=1, wicket=True))

    assert innings.total_runs == 6
    assert innings.wickets == 1
    assert innings.legal_balls == 2
    assert innings.overs == "0.2"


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
