import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from cricketkit.matches import (
    Match, MatchFormat, MatchOfficials, MatchResult, MatchResultType,
    MatchStatus, PlayingXI, Team, Toss, TossDecision, Venue,
)
from cricketkit.players import Player
from cricketkit.scoring import Delivery, Extras, Innings
from cricketkit.storage import SQLiteStore


def _match():
    players_a = tuple(Player(f"a{i}", f"A Player {i}") for i in range(1, 12))
    players_b = tuple(Player(f"b{i}", f"B Player {i}") for i in range(1, 12))
    team_a, team_b = Team("a", "Alpha", players_a), Team("b", "Beta", players_b)
    return Match(
        "m1", team_a, team_b, MatchFormat.T20, toss=Toss("a", TossDecision.BAT),
        officials=MatchOfficials(on_field_umpire_1="Umpire One"),
        venue_details=Venue("Ground", "Delhi", "India", "ground-1"),
        lineups=(
            PlayingXI("a", tuple(p.player_id for p in players_a), "a1", "a2"),
            PlayingXI("b", tuple(p.player_id for p in players_b), "b1", "b2"),
        ),
    )


def test_store_initializes_schema_and_saves_match(tmp_path):
    store = SQLiteStore(tmp_path / "cricketkit.db")
    store.initialize()
    store.save_match(_match())
    record = store.get_match_record("m1")
    assert record is not None
    assert record["format"] == "t20"
    assert len(record["teams"]) == 2
    assert len(record["lineups"]) == 22
    assert len(record["teams"][0]["players"]) == 11
    assert record["venue"]["country"] == "India"
    assert record["officials"]["on_field_umpire_1"] == "Umpire One"


def test_store_saves_match_result(tmp_path):
    store = SQLiteStore(tmp_path / "cricketkit.db")
    store.initialize()
    match = _match()
    from dataclasses import replace
    completed = replace(
        match, status=MatchStatus.COMPLETED,
        result=MatchResult(MatchResultType.WIN, "a", margin_runs=12),
    )
    store.save_match(completed)
    assert store.get_match_record("m1")["result"]["margin_runs"] == 12


def test_store_persists_ordered_innings_deliveries(tmp_path):
    store = SQLiteStore(tmp_path / "cricketkit.db")
    store.initialize()
    store.save_match(_match())
    innings = Innings(max_overs=20, striker_id="a1", non_striker_id="a2")
    innings.add_delivery(Delivery(
        batter_runs=4, striker_id="a1", non_striker_id="a2", bowler_id="b1"
    ))
    innings.add_delivery(Delivery(
        extras=Extras(wides=1), striker_id="a1", non_striker_id="a2", bowler_id="b1"
    ))
    innings.add_delivery(Delivery(
        wicket=True, striker_id="a1", non_striker_id="a2", bowler_id="b1"
    ))
    store.save_innings("m1", "a", 1, innings)
    record = store.get_innings_record("m1", 1)
    assert record["total_runs"] == 5
    assert [row["sequence_number"] for row in record["deliveries"]] == [1, 2, 3]
    assert record["deliveries"][1]["wides"] == 1
    assert record["deliveries"][2]["wicket"] == 1
    assert record["max_overs"] == 20
    assert record["striker_id"] == "a1"
    assert record["non_striker_id"] == "a2"


def test_schema_enforces_foreign_keys_and_check_constraints(tmp_path):
    store = SQLiteStore(tmp_path / "cricketkit.db")
    store.initialize()
    connection = store.connect()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO matches(match_id, format) VALUES ('bad', 'baseball')"
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO innings(match_id, batting_team_id, innings_number) "
                "VALUES ('missing', 'missing', 1)"
            )
    finally:
        connection.close()


def test_schema_rejects_delivery_players_from_the_wrong_side(tmp_path):
    store = SQLiteStore(tmp_path / "cricketkit.db")
    store.initialize()
    store.save_match(_match())
    innings_id = store.save_innings("m1", "a", 1, Innings())
    connection = store.connect()
    try:
        with pytest.raises(sqlite3.IntegrityError, match="striker"):
            connection.execute(
                """INSERT INTO deliveries(
                    innings_id, sequence_number, over_number, striker_id, bowler_id
                ) VALUES (?, 1, 1, 'b1', 'a1')""",
                (innings_id,),
            )
    finally:
        connection.close()



def test_store_records_schema_version_and_migration_history(tmp_path):
    store = SQLiteStore(tmp_path / "versioned.db")
    store.initialize()
    connection = store.connect()
    try:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
        row = connection.execute(
            "SELECT version, description FROM schema_migrations"
        ).fetchone()
        assert row["version"] == 1
        assert "normalized cricket" in row["description"]
        assert connection.execute("SELECT COUNT(*) FROM schema_migrations WHERE version=2").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM schema_migrations WHERE version=3").fetchone()[0] == 1
    finally:
        connection.close()


def test_store_adopts_existing_unversioned_database(tmp_path):
    database = tmp_path / "legacy.db"
    schema = Path(__file__).parents[1] / "cricketkit" / "schema.sql"
    connection = sqlite3.connect(database)
    try:
        connection.executescript(schema.read_text(encoding="utf-8"))
    finally:
        connection.close()

    store = SQLiteStore(database)
    store.initialize()
    connection = store.connect()
    try:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
        assert connection.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE version=1"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE version=2"
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE version=3"
        ).fetchone()[0] == 1
    finally:
        connection.close()


def test_store_refuses_to_open_database_from_newer_schema(tmp_path):
    store = SQLiteStore(tmp_path / "future.db")
    store.initialize()
    connection = store.connect()
    try:
        connection.execute("PRAGMA user_version = 999")
    finally:
        connection.close()

    with pytest.raises(RuntimeError, match="newer than this CricketKit build supports"):
        store.initialize()


def test_concurrent_match_saves_are_serialized(tmp_path):
    store = SQLiteStore(tmp_path / "concurrent-matches.db")
    store.initialize()

    def save_once(_):
        SQLiteStore(store.database_path).save_match(_match())

    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(save_once, range(16)))

    record = store.get_match_record("m1")
    assert record is not None
    assert len(record["teams"]) == 2
    assert len(record["lineups"]) == 22


def test_concurrent_innings_snapshots_do_not_duplicate_deliveries(tmp_path):
    store = SQLiteStore(tmp_path / "concurrent-innings.db")
    store.initialize()
    store.save_match(_match())
    innings = Innings(striker_id="a1", non_striker_id="a2")
    innings.add_delivery(
        Delivery(batter_runs=4, striker_id="a1", non_striker_id="a2", bowler_id="b1")
    )
    store.save_innings("m1", "a", 1, innings)

    def save_once(_):
        SQLiteStore(store.database_path).save_innings("m1", "a", 1, innings)

    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(save_once, range(16)))

    record = store.get_innings_record("m1", 1)
    assert record is not None
    assert record["total_runs"] == 4
    assert len(record["deliveries"]) == 1
    assert record["deliveries"][0]["sequence_number"] == 1



def test_recent_match_totals_are_not_duplicated_by_team_join(tmp_path):
    store = SQLiteStore(tmp_path / "history.db")
    store.initialize()
    store.save_match(_match())
    first = Innings(striker_id="a1", non_striker_id="a2")
    first.add_delivery(Delivery(batter_runs=4, striker_id="a1", non_striker_id="a2", bowler_id="b1"))
    second = Innings(striker_id="b1", non_striker_id="b2")
    second.add_delivery(Delivery(batter_runs=2, striker_id="b1", non_striker_id="b2", bowler_id="a1"))
    store.save_innings("m1", "a", 1, first)
    store.save_innings("m1", "b", 2, second)
    row = store.list_recent_matches()[0]
    assert row["teams"] == "Alpha vs Beta"
    assert row["innings_count"] == 2
    assert row["runs"] == 6


def test_store_creates_database_parent_directory(tmp_path):
    database = tmp_path / "new" / "nested" / "cricketkit.db"
    store = SQLiteStore(database)
    store.initialize()
    assert database.exists()
