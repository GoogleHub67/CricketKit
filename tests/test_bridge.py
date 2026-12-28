import json

import pytest

from cricketkit.bridge import Bridge


def setup_request():
    return {
        "command": "create_match",
        "team_a_name": "Falcons",
        "team_b_name": "Tigers",
        "team_a_players": [f"A{i}" for i in range(1, 12)],
        "team_b_players": [f"B{i}" for i in range(1, 12)],
        "format": "t20",
        "toss_winner": "team-a",
        "toss_decision": "bat",
    }


def test_bridge_creates_match_and_persists_to_sqlite(tmp_path):
    bridge = Bridge(tmp_path / "bridge.sqlite3")
    created = bridge.dispatch(setup_request())
    assert created["status"] == "in_progress"
    assert created["innings"] == []
    assert len(created["teams"][0]["players"]) == 11
    listed = bridge.dispatch({"command": "list_matches"})
    assert len(listed["matches"]) == 1
    assert listed["matches"][0]["match_id"] == created["match_id"]


def test_bridge_scores_and_undoes_delivery(tmp_path):
    bridge = Bridge(tmp_path / "bridge.sqlite3")
    created = bridge.dispatch(setup_request())
    match_id = created["match_id"]
    bridge.dispatch({
        "command": "start_innings", "match_id": match_id,
        "batting_team_id": "team-a", "striker_id": "a-1",
        "non_striker_id": "a-2", "max_overs": 20,
    })
    scored = bridge.dispatch({
        "command": "delivery", "match_id": match_id,
        "batter_runs": 4, "bowler_id": "b-1",
    })
    assert scored["innings"][0]["runs"] == 4
    undone = bridge.dispatch({"command": "undo", "match_id": match_id})
    assert undone["innings"][0]["runs"] == 0
    assert undone["innings"][0]["legal_balls"] == 0


def test_bridge_returns_protocol_errors_as_json(tmp_path):
    bridge = Bridge(tmp_path / "bridge.sqlite3")
    try:
        bridge.dispatch({"command": "not-a-command"})
    except ValueError as exc:
        assert "Unsupported command" in str(exc)
    else:
        raise AssertionError("Unsupported command should fail")



def test_bridge_restores_session_after_service_restart(tmp_path):
    database = tmp_path / "bridge.sqlite3"
    first_process = Bridge(database)
    created = first_process.dispatch(setup_request())
    match_id = created["match_id"]
    first_process.dispatch({
        "command": "start_innings", "match_id": match_id,
        "batting_team_id": "team-a", "striker_id": "a-1",
        "non_striker_id": "a-2", "max_overs": 20,
    })
    first_process.dispatch({
        "command": "delivery", "match_id": match_id,
        "batter_runs": 4, "bowler_id": "b-1",
    })

    restarted_process = Bridge(database)
    restored = restarted_process.dispatch({"command": "open_match", "match_id": match_id})
    assert restored["innings"][0]["runs"] == 4
    assert restored["innings"][0]["legal_balls"] == 1
    assert restored["can_undo"] is True

    undone = restarted_process.dispatch({"command": "undo", "match_id": match_id})
    assert undone["innings"][0]["runs"] == 0
    assert undone["innings"][0]["legal_balls"] == 0


def test_bridge_restores_dismissal_and_replacement_state(tmp_path):
    database = tmp_path / "bridge.sqlite3"
    bridge = Bridge(database)
    created = bridge.dispatch(setup_request())
    match_id = created["match_id"]
    bridge.dispatch({
        "command": "start_innings", "match_id": match_id,
        "batting_team_id": "team-a", "striker_id": "a-1",
        "non_striker_id": "a-2", "max_overs": 20,
    })
    bridge.dispatch({
        "command": "delivery", "match_id": match_id, "bowler_id": "b-1",
        "dismissal_type": "bowled", "dismissed_player_id": "a-1",
    })
    bridge.dispatch({
        "command": "replace_batter", "match_id": match_id,
        "player_id": "a-3", "end": "striker",
    })

    reopened = Bridge(database).dispatch({"command": "open_match", "match_id": match_id})
    innings = reopened["innings"][0]
    assert innings["wickets"] == 1
    assert innings["striker_id"] == "a-3"
    assert innings["non_striker_id"] == "a-2"



def test_bridge_adopts_python_scorer_match_from_shared_sqlite(tmp_path):
    from cricketkit.application import CricketScorer, MatchSetup, create_match
    from cricketkit.matches import MatchFormat, TossDecision

    database = tmp_path / "shared.sqlite3"
    match = create_match(MatchSetup(
        "Falcons", "Tigers",
        tuple(f"A{i}" for i in range(1, 12)),
        tuple(f"B{i}" for i in range(1, 12)),
        MatchFormat.T20, "team-a", TossDecision.BAT,
    ))
    python_scorer = CricketScorer(match, database)
    python_scorer.start_innings("team-a", "a-1", "a-2", max_overs=20)
    python_scorer.record_delivery(batter_runs=3, bowler_id="b-1")
    connection = python_scorer.store.connect()
    try:
        with connection:
            connection.execute("DELETE FROM match_session_snapshots WHERE match_id=?", (match.match_id,))
    finally:
        connection.close()

    scala_bridge = Bridge(database)
    restored = scala_bridge.dispatch({"command": "open_match", "match_id": match.match_id})
    assert restored["innings"][0]["runs"] == 3
    assert restored["innings"][0]["legal_balls"] == 1
    assert restored["innings"][0]["striker_id"] == "a-2"
    assert restored["innings"][0]["non_striker_id"] == "a-1"



def test_python_application_service_persists_restartable_session_snapshot(tmp_path):
    from cricketkit.application import CricketScorer, MatchSetup, create_match
    from cricketkit.matches import MatchFormat, TossDecision

    database = tmp_path / "python-service.sqlite3"
    match = create_match(MatchSetup(
        "Falcons", "Tigers",
        tuple(f"A{i}" for i in range(1, 12)),
        tuple(f"B{i}" for i in range(1, 12)),
        MatchFormat.T20, "team-a", TossDecision.BAT,
    ))
    scorer = CricketScorer(match, database)
    scorer.start_innings("team-a", "a-1", "a-2", max_overs=12)
    scorer.record_delivery(batter_runs=6, bowler_id="b-1")

    reopened = Bridge(database).dispatch({"command": "open_match", "match_id": match.match_id})
    assert reopened["innings"][0]["runs"] == 6
    assert reopened["innings"][0]["legal_balls"] == 1


def test_bridge_resumes_match_created_before_first_innings(tmp_path):
    database = tmp_path / "before-innings.sqlite3"
    created = Bridge(database).dispatch(setup_request())
    restarted = Bridge(database)
    started = restarted.dispatch({
        "command": "start_innings", "match_id": created["match_id"],
        "batting_team_id": "team-a", "striker_id": "a-1",
        "non_striker_id": "a-2", "max_overs": 20,
    })
    assert started["innings"][0]["runs"] == 0
    assert started["innings"][0]["striker_id"] == "a-1"


def test_bridge_completes_match_and_marks_it_read_only(tmp_path):
    database = tmp_path / "completed.sqlite3"
    bridge = Bridge(database)
    created = bridge.dispatch(setup_request())
    match_id = created["match_id"]
    bridge.dispatch({
        "command": "start_innings", "match_id": match_id,
        "batting_team_id": "team-a", "striker_id": "a-1",
        "non_striker_id": "a-2", "max_overs": 20,
    })
    bridge.dispatch({"command": "close_innings", "match_id": match_id})
    completed = bridge.dispatch({
        "command": "complete_match", "match_id": match_id,
        "result_type": "win", "winner_team_id": "team-a", "margin_runs": 15,
    })
    assert completed["status"] == "completed"
    assert completed["result"]["winner_team_id"] == "team-a"
    with pytest.raises(ValueError, match="read-only"):
        Bridge(database).dispatch({"command": "open_match", "match_id": match_id})


def test_bridge_supports_test_follow_on_command(tmp_path):
    request = setup_request()
    request["format"] = "test"
    bridge = Bridge(tmp_path / "follow-on.sqlite3")
    created = bridge.dispatch(request)
    match_id = created["match_id"]
    bridge.dispatch({
        "command": "start_innings", "match_id": match_id,
        "batting_team_id": "team-a", "striker_id": "a-1", "non_striker_id": "a-2",
    })
    bridge.dispatch({"command": "close_innings", "match_id": match_id})
    bridge.dispatch({
        "command": "start_innings", "match_id": match_id,
        "batting_team_id": "team-b", "striker_id": "b-1", "non_striker_id": "b-2",
    })
    bridge.dispatch({"command": "close_innings", "match_id": match_id})
    followed_on = bridge.dispatch({
        "command": "start_innings", "match_id": match_id,
        "batting_team_id": "team-b", "striker_id": "b-3", "non_striker_id": "b-4",
        "follow_on": True,
    })
    assert followed_on["innings"][-1]["batting_team_id"] == "team-b"
    assert followed_on["match_analytics"]["innings_comparison"]["leader"] == "level"
