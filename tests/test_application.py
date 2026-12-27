from cricketkit.application import CricketScorer, MatchSetup, create_match
from cricketkit.matches import MatchFormat, TossDecision
from cricketkit.scoring import DismissalType


def make_setup():
    return MatchSetup(
        "Falcons", "Titans",
        tuple(f"Falcon {i}" for i in range(1, 12)),
        tuple(f"Titan {i}" for i in range(1, 12)),
        MatchFormat.T20, "team-a", TossDecision.BAT,
    )


def test_create_match_builds_two_complete_playing_xis():
    match = create_match(make_setup())
    assert len(match.team_a.players) == len(match.team_b.players) == 11
    assert len(match.lineups) == 2
    assert match.toss.winner_team_id == "team-a"


def test_create_match_rejects_incomplete_squads():
    setup = MatchSetup(
        "Falcons", "Titans", ("Only one",), tuple(f"Titan {i}" for i in range(11)),
        MatchFormat.T20, "team-a", TossDecision.BAT,
    )
    try:
        create_match(setup)
    except ValueError as exc:
        assert "exactly 11" in str(exc)
    else:
        raise AssertionError("Expected invalid squad to be rejected.")


def test_scorer_persists_match_and_ball_by_ball_state(tmp_path):
    match = create_match(make_setup())
    scorer = CricketScorer(match, tmp_path / "match.db")
    scorer.start_innings("team-a", "a-1", "a-2")
    scorer.record_delivery(batter_runs=4, bowler_id="b-1")
    record = scorer.store.get_innings_record(match.match_id, 1)
    assert record["total_runs"] == 4
    assert len(record["deliveries"]) == 1
    assert record["deliveries"][0]["batter_runs"] == 4


def test_scorer_handles_dismissal_and_replacement(tmp_path):
    match = create_match(make_setup())
    scorer = CricketScorer(match, tmp_path / "dismissal.db")
    scorer.start_innings("team-a", "a-1", "a-2")
    scorer.record_delivery(
        bowler_id="b-1", dismissal_type=DismissalType.BOWLED, dismissed_player_id="a-1"
    )
    assert scorer.current_innings.striker_id is None
    scorer.replace_batter("a-3", end="striker")
    assert scorer.current_innings.striker_id == "a-3"


def test_scorer_can_undo_last_delivery_and_persist_restored_state(tmp_path):
    match = create_match(make_setup())
    scorer = CricketScorer(match, tmp_path / "undo.db")
    scorer.start_innings("team-a", "a-1", "a-2")
    scorer.record_delivery(batter_runs=4, bowler_id="b-1")
    scorer.record_delivery(wides=1, bowler_id="b-1")
    assert scorer.current_innings.total_runs == 5
    scorer.undo_last_delivery()
    assert scorer.current_innings.total_runs == 4
    assert scorer.current_innings.legal_balls == 1
    record = scorer.store.get_innings_record(match.match_id, 1)
    assert record["total_runs"] == 4
    assert len(record["deliveries"]) == 1


def test_scorer_rejects_undo_when_no_delivery_exists(tmp_path):
    match = create_match(make_setup())
    scorer = CricketScorer(match, tmp_path / "empty-undo.db")
    scorer.start_innings("team-a", "a-1", "a-2")
    try:
        scorer.undo_last_delivery()
    except ValueError as exc:
        assert "no delivery" in str(exc).lower()
    else:
        raise AssertionError("Expected empty undo stack to be rejected.")


def test_store_lists_recent_matches(tmp_path):
    match = create_match(make_setup())
    scorer = CricketScorer(match, tmp_path / "history.db")
    history = scorer.store.list_recent_matches()
    assert len(history) == 1
    assert history[0]["match_id"] == match.match_id
    assert "Falcons" in history[0]["teams"]
    assert "Titans" in history[0]["teams"]
