import pytest

from cricketkit.match_engine import MatchSession
from cricketkit.matches import (
    Match, MatchFormat, MatchResult, MatchResultType, Team,
)
from cricketkit.scoring import Delivery


def _match(fmt=MatchFormat.T20):
    return Match("match-1", Team("a", "Alpha"), Team("b", "Beta"), fmt)


def test_match_session_starts_and_records_an_innings():
    session = MatchSession(_match())
    innings = session.start_innings("a", striker_id="p1", non_striker_id="p2")
    session.record_delivery(Delivery(batter_runs=4, bowler_id="b1"))
    assert innings.total_runs == 4
    assert innings.batting_scorecard[0].player_id == "p1"
    assert innings.batting_scorecard[0].runs == 4
    assert session.current_innings is innings


def test_session_rejects_unknown_batting_team_and_unstarted_deliveries():
    session = MatchSession(_match())
    with pytest.raises(ValueError, match="Start an innings"):
        session.record_delivery(Delivery())
    with pytest.raises(ValueError, match="one of the match teams"):
        session.start_innings("x", striker_id="p1", non_striker_id="p2")


def test_session_requires_closing_before_next_innings():
    session = MatchSession(_match())
    session.start_innings("a", striker_id="p1", non_striker_id="p2")
    with pytest.raises(ValueError, match="closed first"):
        session.start_innings("b", striker_id="p3", non_striker_id="p4")
    session.close_innings()
    with pytest.raises(ValueError, match="consecutive"):
        session.start_innings("a", striker_id="p1", non_striker_id="p2")
    session.start_innings("b", striker_id="p3", non_striker_id="p4")


def test_limited_overs_session_uses_format_default():
    session = MatchSession(_match())
    innings = session.start_innings("a", striker_id="p1", non_striker_id="p2")
    assert innings.max_overs == 20


def test_test_match_allows_four_alternating_innings():
    session = MatchSession(_match(MatchFormat.TEST))
    for team_id, players in (("a", ("a1", "a2")), ("b", ("b1", "b2")),
                             ("a", ("a3", "a4")), ("b", ("b3", "b4"))):
        session.start_innings(team_id, striker_id=players[0], non_striker_id=players[1])
        session.close_innings()
    with pytest.raises(ValueError, match="innings limit"):
        session.start_innings("a", striker_id="a5", non_striker_id="a6")


def test_match_can_only_be_completed_after_closing_an_innings():
    session = MatchSession(_match())
    session.start_innings("a", striker_id="p1", non_striker_id="p2")
    result = MatchResult(MatchResultType.WIN, "a", margin_runs=20)
    with pytest.raises(ValueError, match="Close the active innings"):
        session.complete_match(result)
    session.close_innings()
    completed = session.complete_match(result)
    assert completed.status.value == "completed"
    assert completed.result == result
    assert session.is_complete


def test_completed_session_rejects_mutations():
    session = MatchSession(_match())
    session.start_innings("a", striker_id="p1", non_striker_id="p2")
    session.close_innings()
    session.complete_match(MatchResult(MatchResultType.NO_RESULT))
    with pytest.raises(ValueError):
        session.start_innings("b", striker_id="p3", non_striker_id="p4")


def test_test_match_can_apply_follow_on_after_second_innings():
    session = MatchSession(_match(MatchFormat.TEST))
    session.start_innings("a", striker_id="a1", non_striker_id="a2")
    session.close_innings()
    session.start_innings("b", striker_id="b1", non_striker_id="b2")
    session.close_innings()
    with pytest.raises(ValueError, match="consecutive innings"):
        session.start_innings("b", striker_id="b3", non_striker_id="b4")
    session.start_innings("b", striker_id="b3", non_striker_id="b4", follow_on=True)
    assert session.batting_team_ids == ["a", "b", "b"]


def test_match_session_validates_players_against_rosters():
    from cricketkit.players import Player
    from cricketkit.matches import Team

    match = Match(
        "roster-match",
        Team("a", "Alpha", (Player("a1", "A1"), Player("a2", "A2"))),
        Team("b", "Beta", (Player("b1", "B1"),)),
        MatchFormat.T20,
    )
    session = MatchSession(match)
    session.start_innings("a", striker_id="a1", non_striker_id="a2")
    with pytest.raises(ValueError, match="fielding team"):
        session.record_delivery(Delivery(bowler_id="a1"))


def test_match_session_rejects_delivery_with_wrong_active_striker():
    session = MatchSession(_match())
    session.start_innings("a", striker_id="p1", non_striker_id="p2")
    with pytest.raises(ValueError, match="active striker"):
        session.record_delivery(Delivery(striker_id="p2", non_striker_id="p1"))


def test_first_innings_must_follow_toss_decision():
    from cricketkit.matches import Toss, TossDecision

    match = Match(
        "toss-match", Team("a", "Alpha"), Team("b", "Beta"), MatchFormat.T20,
        toss=Toss("a", TossDecision.BOWL),
    )
    session = MatchSession(match)
    with pytest.raises(ValueError, match="toss decision"):
        session.start_innings("a", striker_id="a1", non_striker_id="a2")
    session.start_innings("b", striker_id="b1", non_striker_id="b2")


def test_test_match_has_no_bowler_over_cap_even_with_an_innings_limit():
    session = MatchSession(_match(MatchFormat.TEST))
    innings = session.start_innings(
        "a", striker_id="p1", non_striker_id="p2", max_overs=10
    )
    for over in range(3):
        bowler = f"bowler-{over % 2}"
        for _ in range(6):
            session.record_delivery(Delivery(bowler_id=bowler))
    assert innings.legal_balls == 18
