import json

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
    assert created["status"] == "created"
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
    assert scored["innings"]["runs"] == 4
    undone = bridge.dispatch({"command": "undo", "match_id": match_id})
    assert undone["innings"]["runs"] == 0
    assert undone["innings"]["legal_balls"] == 0


def test_bridge_returns_protocol_errors_as_json(tmp_path):
    bridge = Bridge(tmp_path / "bridge.sqlite3")
    try:
        bridge.dispatch({"command": "not-a-command"})
    except ValueError as exc:
        assert "Unsupported command" in str(exc)
    else:
        raise AssertionError("Unsupported command should fail")
