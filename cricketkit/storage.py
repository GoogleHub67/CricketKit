"""SQLite persistence adapter for CricketKit's match and scoring backends."""

import sqlite3
from pathlib import Path
from typing import Any

from cricketkit.matches import Match
from cricketkit.migrations import migrate_database
from cricketkit.scoring.innings import Innings


class SQLiteStore:
    """Small offline-first repository backed by the project's SQLite schema."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = str(database_path)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    def initialize(self) -> None:
        database = Path(self.database_path).expanduser()
        database.parent.mkdir(parents=True, exist_ok=True)
        schema_path = Path(__file__).resolve().parent / "schema.sql"
        connection = self.connect()
        try:
            connection.execute("PRAGMA journal_mode = WAL")
            migrate_database(connection, schema_path)
        finally:
            connection.close()

    def save_match(self, match: Match) -> None:
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            with connection:
                venue_id = None
                if match.venue_details is not None:
                    venue_id = match.venue_details.venue_id or f"venue:{match.match_id}"
                    connection.execute(
                        """INSERT INTO venues(venue_id, name, city, country) VALUES (?, ?, ?, ?)
                           ON CONFLICT(venue_id) DO UPDATE SET
                           name=excluded.name, city=excluded.city, country=excluded.country""",
                        (venue_id, match.venue_details.name, match.venue_details.city,
                         match.venue_details.country),
                    )

                for team in (match.team_a, match.team_b):
                    connection.execute(
                        """INSERT INTO teams(team_id, name) VALUES (?, ?)
                           ON CONFLICT(team_id) DO UPDATE SET name=excluded.name""",
                        (team.team_id, team.name),
                    )
                    for player in team.players:
                        connection.execute(
                            """INSERT INTO players(player_id, team_id, name) VALUES (?, ?, ?)
                               ON CONFLICT(player_id) DO UPDATE SET
                               team_id=excluded.team_id, name=excluded.name""",
                            (player.player_id, team.team_id, player.name),
                        )

                connection.execute(
                    """INSERT INTO matches(
                        match_id, format, venue_id, venue_name, scheduled_date, status,
                        toss_winner_team_id, toss_decision
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(match_id) DO UPDATE SET
                        format=excluded.format, venue_id=excluded.venue_id,
                        venue_name=excluded.venue_name, scheduled_date=excluded.scheduled_date,
                        status=excluded.status, toss_winner_team_id=excluded.toss_winner_team_id,
                        toss_decision=excluded.toss_decision""",
                    (
                        match.match_id, match.format.value, venue_id,
                        match.venue or (match.venue_details.name if match.venue_details else None),
                        match.scheduled_date, match.status.value,
                        match.toss.winner_team_id if match.toss else None,
                        match.toss.decision.value if match.toss else None,
                    ),
                )
                connection.execute("DELETE FROM match_teams WHERE match_id = ?", (match.match_id,))
                for order, team in enumerate((match.team_a, match.team_b), start=1):
                    connection.execute(
                        "INSERT INTO match_teams(match_id, team_id, team_order) VALUES (?, ?, ?)",
                        (match.match_id, team.team_id, order),
                    )

                connection.execute("DELETE FROM match_officials WHERE match_id = ?", (match.match_id,))
                if match.officials is not None:
                    officials = match.officials
                    connection.execute(
                        """INSERT INTO match_officials VALUES (?, ?, ?, ?, ?, ?)""",
                        (match.match_id, officials.on_field_umpire_1, officials.on_field_umpire_2,
                         officials.third_umpire, officials.reserve_umpire, officials.match_referee),
                    )

                connection.execute("DELETE FROM playing_xi WHERE match_id = ?", (match.match_id,))
                for lineup in match.lineups:
                    for order, player_id in enumerate(lineup.player_ids, start=1):
                        connection.execute(
                            """INSERT INTO playing_xi(
                                match_id, team_id, player_id, batting_order, is_captain, is_wicketkeeper
                            ) VALUES (?, ?, ?, ?, ?, ?)""",
                            (match.match_id, lineup.team_id, player_id, order,
                             int(player_id == lineup.captain_id),
                             int(player_id == lineup.wicketkeeper_id)),
                        )

                connection.execute("DELETE FROM match_results WHERE match_id = ?", (match.match_id,))
                if match.result is not None:
                    result = match.result
                    connection.execute(
                        "INSERT INTO match_results VALUES (?, ?, ?, ?, ?, ?)",
                        (match.match_id, result.result_type.value, result.winner_team_id,
                         result.margin_runs, result.margin_wickets, result.description),
                    )
        finally:
            connection.close()

    def save_innings(
        self,
        match_id: str,
        batting_team_id: str,
        innings_number: int,
        innings: Innings,
        *,
        closed: bool = False,
    ) -> int:
        """Persist a complete innings snapshot and its ordered delivery log."""
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            with connection:
                existing = connection.execute(
                    "SELECT innings_id FROM innings WHERE match_id=? AND innings_number=?",
                    (match_id, innings_number),
                ).fetchone()
                values = (
                    match_id, batting_team_id, innings_number, innings.total_runs,
                    innings.wickets, innings.legal_balls, int(closed), innings.max_overs,
                    innings.max_wickets, int(innings.enforce_bowler_limit),
                    innings.striker_id, innings.non_striker_id,
                )
                if existing is None:
                    cursor = connection.execute(
                        """INSERT INTO innings(
                            match_id, batting_team_id, innings_number, total_runs, wickets,
                            legal_balls, is_closed, max_overs, max_wickets,
                            enforce_bowler_limit, striker_id, non_striker_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        values,
                    )
                    innings_id = int(cursor.lastrowid)
                else:
                    innings_id = int(existing["innings_id"])
                    connection.execute(
                        """UPDATE innings SET batting_team_id=?, total_runs=?, wickets=?,
                           legal_balls=?, is_closed=?, max_overs=?, max_wickets=?,
                           enforce_bowler_limit=?, striker_id=?, non_striker_id=?
                           WHERE innings_id=?""",
                        (batting_team_id, innings.total_runs, innings.wickets,
                         innings.legal_balls, int(closed), innings.max_overs,
                         innings.max_wickets, int(innings.enforce_bowler_limit),
                         innings.striker_id, innings.non_striker_id, innings_id),
                    )
                    connection.execute("DELETE FROM deliveries WHERE innings_id=?", (innings_id,))

                sequence = 0
                for over in innings.over_history:
                    for delivery in over.deliveries:
                        sequence += 1
                        dismissal = delivery.dismissal
                        connection.execute(
                            """INSERT INTO deliveries(
                                innings_id, sequence_number, over_number, batter_runs, wicket, wides,
                                no_balls, byes, leg_byes, penalty_runs, striker_id,
                                non_striker_id, bowler_id, dismissed_player_id,
                                dismissal_type, fielder_id, batters_crossed
                             ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (
                                innings_id, sequence, over.number, delivery.batter_runs,
                                int(delivery.wicket), delivery.extras.wides, delivery.extras.no_balls,
                                delivery.extras.byes, delivery.extras.leg_byes,
                                delivery.extras.penalty_runs, delivery.striker_id,
                                delivery.non_striker_id, delivery.bowler_id,
                                dismissal.player_id if dismissal else None,
                                dismissal.kind.value if dismissal else None,
                                dismissal.fielder_id if dismissal else None,
                                int(delivery.batters_crossed),
                            ),
                        )
                return innings_id
        finally:
            connection.close()

    def get_match_record(self, match_id: str) -> dict[str, Any] | None:
        """Return a nested, serialization-friendly match record."""
        connection = self.connect()
        try:
            match = connection.execute(
                "SELECT * FROM matches WHERE match_id=?", (match_id,)
            ).fetchone()
            if match is None:
                return None
            record: dict[str, Any] = dict(match)
            record["teams"] = [
                dict(row) for row in connection.execute(
                    """SELECT t.team_id, t.name, mt.team_order
                       FROM match_teams mt JOIN teams t ON t.team_id=mt.team_id
                       WHERE mt.match_id=? ORDER BY mt.team_order""",
                    (match_id,),
                )
            ]
            for team in record["teams"]:
                team["players"] = [
                    dict(player) for player in connection.execute(
                        "SELECT player_id, name FROM players WHERE team_id=? ORDER BY name",
                        (team["team_id"],),
                    )
                ]
            venue = None
            if match["venue_id"] is not None:
                venue = connection.execute(
                    "SELECT * FROM venues WHERE venue_id=?", (match["venue_id"],)
                ).fetchone()
            record["venue"] = dict(venue) if venue is not None else None
            officials = connection.execute(
                "SELECT * FROM match_officials WHERE match_id=?", (match_id,)
            ).fetchone()
            result = connection.execute(
                "SELECT * FROM match_results WHERE match_id=?", (match_id,)
            ).fetchone()
            record["officials"] = dict(officials) if officials is not None else None
            record["result"] = dict(result) if result is not None else None
            record["lineups"] = [
                dict(row) for row in connection.execute(
                    "SELECT * FROM playing_xi WHERE match_id=? ORDER BY team_id, batting_order",
                    (match_id,),
                )
            ]
            return record
        finally:
            connection.close()

    def get_innings_record(self, match_id: str, innings_number: int) -> dict[str, Any] | None:
        connection = self.connect()
        try:
            innings = connection.execute(
                "SELECT * FROM innings WHERE match_id=? AND innings_number=?",
                (match_id, innings_number),
            ).fetchone()
            if innings is None:
                return None
            record: dict[str, Any] = dict(innings)
            record["deliveries"] = [
                dict(row) for row in connection.execute(
                    "SELECT * FROM deliveries WHERE innings_id=? ORDER BY sequence_number",
                    (innings["innings_id"],),
                )
            ]
            return record
        finally:
            connection.close()


    def list_recent_matches(self, limit: int = 50) -> list[dict[str, Any]]:
        """List saved matches with team names and innings summaries, newest first."""
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("Match history limit must be a positive integer.")
        connection = self.connect()
        try:
            rows = connection.execute(
                """SELECT m.match_id, m.format, m.venue_name, m.scheduled_date, m.status,
                          (SELECT GROUP_CONCAT(team_name, ' vs ') FROM (
                              SELECT t.name AS team_name
                              FROM match_teams mt JOIN teams t ON t.team_id=mt.team_id
                              WHERE mt.match_id=m.match_id ORDER BY mt.team_order
                          )) AS teams,
                          (SELECT COUNT(*) FROM innings i WHERE i.match_id=m.match_id) AS innings_count,
                          COALESCE((SELECT SUM(i.total_runs) FROM innings i
                                    WHERE i.match_id=m.match_id), 0) AS runs
                   FROM matches m
                   ORDER BY m.scheduled_date DESC, m.rowid DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()
