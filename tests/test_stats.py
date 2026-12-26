import pytest

from cricketkit.stats import BattingStats, BowlingStats, run_rate


def test_batting_strike_rate() -> None:
    assert BattingStats(runs=45, balls_faced=30, fours=5, sixes=2).strike_rate == 150.0


def test_batting_strike_rate_with_no_balls() -> None:
    assert BattingStats(runs=0, balls_faced=0).strike_rate == 0.0


def test_bowling_overs_and_economy() -> None:
    stats = BowlingStats(balls_bowled=15, runs_conceded=24, wickets=2)
    assert stats.overs == "2.3"
    assert stats.economy == pytest.approx(9.6)


def test_run_rate() -> None:
    assert run_rate(30, 20) == 9.0


def test_negative_values_are_rejected() -> None:
    with pytest.raises(ValueError):
        BattingStats(runs=-1, balls_faced=1)
