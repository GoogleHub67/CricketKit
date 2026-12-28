"""Versioned SQLite schema migrations for CricketKit."""

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 3


def _execute_script_in_transaction(connection: sqlite3.Connection, script: str) -> None:
    """Execute SQL statements without implicitly committing the active transaction."""
    pending = ""
    for line in script.splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            statement = pending.strip()
            if statement:
                connection.execute(statement)
            pending = ""
    if pending.strip():
        raise RuntimeError("Incomplete SQL statement in CricketKit schema migration.")


def migrate_database(connection: sqlite3.Connection, schema_path: str | Path) -> int:
    """Apply known migrations atomically and return the resulting schema version."""
    connection.execute("BEGIN IMMEDIATE")
    try:
        current_version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if current_version > SCHEMA_VERSION:
            raise RuntimeError(
                f"Database schema version {current_version} is newer than "
                f"this CricketKit build supports ({SCHEMA_VERSION})."
            )
        if current_version < 1:
            schema = Path(schema_path).read_text(encoding="utf-8")
            _execute_script_in_transaction(connection, schema)
            connection.execute(
                """CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    description TEXT NOT NULL,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                "INSERT OR IGNORE INTO schema_migrations(version, description) VALUES (?, ?)",
                (1, "Initial normalized cricket match and scoring schema"),
            )
            connection.execute("PRAGMA user_version = 1")
            current_version = 1
        if current_version < 2:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS match_session_snapshots (
                    match_id TEXT PRIMARY KEY REFERENCES matches(match_id) ON DELETE CASCADE,
                    snapshot_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                "INSERT OR IGNORE INTO schema_migrations(version, description) VALUES (?, ?)",
                (2, "Persist complete application session snapshots for cross-frontend resume"),
            )
            connection.execute("PRAGMA user_version = 2")
        if current_version < 3:
            connection.execute("ALTER TABLE innings ADD COLUMN max_overs INTEGER")
            connection.execute(
                "ALTER TABLE innings ADD COLUMN max_wickets INTEGER NOT NULL DEFAULT 10"
            )
            connection.execute(
                "ALTER TABLE innings ADD COLUMN enforce_bowler_limit INTEGER NOT NULL DEFAULT 1"
            )
            connection.execute(
                "ALTER TABLE innings ADD COLUMN striker_id TEXT REFERENCES players(player_id)"
            )
            connection.execute(
                "ALTER TABLE innings ADD COLUMN non_striker_id TEXT REFERENCES players(player_id)"
            )
            connection.execute(
                "INSERT OR IGNORE INTO schema_migrations(version, description) VALUES (?, ?)",
                (3, "Persist innings configuration and active batter positions for resume"),
            )
            connection.execute("PRAGMA user_version = 3")
        connection.commit()
        return SCHEMA_VERSION
    except Exception:
        connection.rollback()
        raise
