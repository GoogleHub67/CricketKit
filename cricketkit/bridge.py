"""Offline JSON-lines bridge exposing the Python application service to desktop UIs."""
from __future__ import annotations

import json
import os
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

from cricketkit.application import CricketScorer, MatchSetup, create_match
from cricketkit.analytics import bowling_spells, chase_progress, compare_innings, innings_analytics, player_of_match_candidates
from cricketkit.match_engine import MatchSession
from cricketkit.matches import (
    Match, MatchFormat, MatchOfficials, MatchResult, MatchResultType, MatchStatus, PlayingXI, Team, Toss, TossDecision, Venue,
)
from cricketkit.players import Player
from cricketkit.scoring import (
    Delivery, Dismissal, DismissalType, Extras, Innings, PreDeliveryRunOut, RunOutDetails,
)
from cricketkit.storage import SQLiteStore


def _delivery_to_dict(ball: Delivery) -> dict[str, Any]:
    return {
        "batter_runs": ball.batter_runs,
        "extras": {
            "wides": ball.extras.wides, "no_balls": ball.extras.no_balls,
            "byes": ball.extras.byes, "leg_byes": ball.extras.leg_byes,
            "penalty_runs": ball.extras.penalty_runs,
        },
        "wicket": ball.wicket,
        "striker_id": ball.striker_id,
        "non_striker_id": ball.non_striker_id,
        "bowler_id": ball.bowler_id,
        "dismissal": None if ball.dismissal is None else {
            "kind": ball.dismissal.kind.value, "player_id": ball.dismissal.player_id,
            "fielder_id": ball.dismissal.fielder_id,
        },
        "batters_crossed": ball.batters_crossed,
        "run_out": None if ball.run_out is None else {
            "completed_runs": ball.run_out.completed_runs,
            "crossed_at_dismissal": ball.run_out.crossed_at_dismissal,
            "ball_touched_fielder": ball.run_out.ball_touched_fielder,
            "striker_attempting_run": ball.run_out.striker_attempting_run,
            "wicketkeeper_only": ball.run_out.wicketkeeper_only,
        },
        "obstruction_prevented_catch": ball.obstruction_prevented_catch,
        "obstruction_not_out_end": ball.obstruction_not_out_end,
        "running_runs": ball.running_runs,
    }


def _delivery_from_dict(value: dict[str, Any]) -> Delivery:
    extras = value.get("extras", {})
    dismissal_data = value.get("dismissal")
    dismissal = None if dismissal_data is None else Dismissal(
        DismissalType(dismissal_data["kind"]),
        dismissal_data["player_id"],
        dismissal_data.get("fielder_id"),
    )
    run_data = value.get("run_out")
    run_out = None if run_data is None else RunOutDetails(**run_data)
    return Delivery(
        batter_runs=int(value.get("batter_runs", 0)),
        extras=Extras(**extras),
        wicket=bool(value.get("wicket", False)),
        striker_id=value.get("striker_id"),
        non_striker_id=value.get("non_striker_id"),
        bowler_id=value.get("bowler_id"),
        dismissal=dismissal,
        batters_crossed=bool(value.get("batters_crossed", False)),
        run_out=run_out,
        obstruction_prevented_catch=bool(value.get("obstruction_prevented_catch", False)),
        obstruction_not_out_end=value.get("obstruction_not_out_end"),
        running_runs=value.get("running_runs"),
    )


def _innings_to_dict(innings: Innings) -> dict[str, Any]:
    return {
        "max_overs": innings.max_overs,
        "max_wickets": innings.max_wickets,
        "enforce_bowler_limit": innings.enforce_bowler_limit,
        "striker_id": innings.striker_id,
        "non_striker_id": innings.non_striker_id,
        "deliveries": [_delivery_to_dict(ball) for ball in innings.deliveries],
        "pre_delivery_wickets": list(innings.pre_delivery_wickets),
        "retired_hurt": list(innings.retired_hurt),
        "retired_out": list(innings.retired_out),
    }


def _innings_from_dict(value: dict[str, Any]) -> Innings:
    innings = Innings(
        max_overs=value.get("max_overs"),
        max_wickets=int(value.get("max_wickets", 10)),
        enforce_bowler_limit=bool(value.get("enforce_bowler_limit", True)),
    )
    for item in value.get("deliveries", []):
        innings.add_delivery(_delivery_from_dict(item))
    innings._pre_delivery_wickets = list(value.get("pre_delivery_wickets", []))
    innings._retired_hurt = set(value.get("retired_hurt", []))
    innings._retired_out = set(value.get("retired_out", []))
    innings.striker_id = value.get("striker_id")
    innings.non_striker_id = value.get("non_striker_id")
    return innings


def _match_to_dict(match: Match) -> dict[str, Any]:
    def team_data(team: Team) -> dict[str, Any]:
        return {
            "team_id": team.team_id, "name": team.name,
            "players": [{"player_id": p.player_id, "name": p.name} for p in team.players],
        }
    return {
        "match_id": match.match_id,
        "status": match.status.value,
        "result": None if match.result is None else {
            "result_type": match.result.result_type.value,
            "winner_team_id": match.result.winner_team_id,
            "margin_runs": match.result.margin_runs,
            "margin_wickets": match.result.margin_wickets,
            "description": match.result.description,
        },
        "team_a": team_data(match.team_a), "team_b": team_data(match.team_b),
        "format": match.format.value, "venue": match.venue,
        "scheduled_date": match.scheduled_date,
        "officials": None if match.officials is None else {
            "on_field_umpire_1": match.officials.on_field_umpire_1,
            "on_field_umpire_2": match.officials.on_field_umpire_2,
            "third_umpire": match.officials.third_umpire,
            "reserve_umpire": match.officials.reserve_umpire,
            "match_referee": match.officials.match_referee,
        },
        "toss": None if match.toss is None else {
            "winner_team_id": match.toss.winner_team_id, "decision": match.toss.decision.value,
        },
        "venue_details": None if match.venue_details is None else {
            "name": match.venue_details.name, "city": match.venue_details.city,
            "country": match.venue_details.country, "venue_id": match.venue_details.venue_id,
        },
        "lineups": [
            {"team_id": lineup.team_id, "player_ids": list(lineup.player_ids),
             "captain_id": lineup.captain_id, "wicketkeeper_id": lineup.wicketkeeper_id}
            for lineup in match.lineups
        ],
    }


def _match_from_dict(value: dict[str, Any]) -> Match:
    def team_from(data: dict[str, Any]) -> Team:
        return Team(
            data["team_id"], data["name"],
            tuple(Player(p["player_id"], p["name"]) for p in data["players"]),
        )
    a, b = team_from(value["team_a"]), team_from(value["team_b"])
    toss_data = value.get("toss")
    venue_data = value.get("venue_details")
    officials_data = value.get("officials")
    result_data = value.get("result")
    result = None if result_data is None else MatchResult(
        MatchResultType(result_data["result_type"]),
        winner_team_id=result_data.get("winner_team_id"),
        margin_runs=int(result_data.get("margin_runs", 0)),
        margin_wickets=int(result_data.get("margin_wickets", 0)),
        description=result_data.get("description"),
    )
    return Match(
        match_id=value["match_id"], team_a=a, team_b=b,
        format=MatchFormat(value["format"]), venue=value.get("venue", ""),
        scheduled_date=value.get("scheduled_date"),
        toss=None if toss_data is None else Toss(
            toss_data["winner_team_id"], TossDecision(toss_data["decision"])
        ),
        status=MatchStatus(value.get("status", "in_progress")),
        result=result,
        officials=None if officials_data is None else MatchOfficials(**officials_data),
        venue_details=None if venue_data is None else Venue(**venue_data),
        lineups=tuple(PlayingXI(
            item["team_id"], tuple(item["player_ids"]),
            item["captain_id"], item["wicketkeeper_id"],
        ) for item in value.get("lineups", [])),
    )


def persist_scorer_snapshot(scorer: CricketScorer) -> None:
    """Persist the complete live session so either desktop frontend can reopen it."""
    session = scorer.session
    scorer.store.save_match(session.match)
    payload = {
        "match": _match_to_dict(session.match),
        "innings": [
            {"batting_team_id": team_id, "closed": index < len(session.innings) - 1 or session._innings_closed,
             "state": _innings_to_dict(innings)}
            for index, (team_id, innings) in enumerate(zip(session.batting_team_ids, session.innings))
        ],
        "undo": [_innings_to_dict(item) for item in scorer._undo_stack],
    }
    connection = scorer.store.connect()
    try:
        with connection:
            connection.execute(
                """INSERT INTO match_session_snapshots(match_id, snapshot_json, updated_at)
                   VALUES (?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(match_id) DO UPDATE SET
                   snapshot_json=excluded.snapshot_json, updated_at=CURRENT_TIMESTAMP""",
                (session.match.match_id, json.dumps(payload, separators=(",", ":"))),
            )
    finally:
        connection.close()


class Bridge:
    """One local Python process, with sessions durably checkpointed in SQLite."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path).expanduser()
        self.store = SQLiteStore(self.database_path)
        self.store.initialize()
        self.scorers: dict[str, CricketScorer] = {}

    def _save(self, scorer: CricketScorer) -> None:
        persist_scorer_snapshot(scorer)

    def _restore(self, match_id: str) -> CricketScorer:
        connection = self.store.connect()
        try:
            row = connection.execute(
                "SELECT snapshot_json FROM match_session_snapshots WHERE match_id=?",
                (match_id,),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            return self._restore_from_relational(match_id)
        payload = json.loads(row["snapshot_json"])
        match = _match_from_dict(payload["match"])
        if match.status in {MatchStatus.COMPLETED, MatchStatus.ABANDONED}:
            raise ValueError("Completed matches are read-only and cannot be resumed.")
        session = MatchSession(match)
        session.innings = []
        session.batting_team_ids = []
        for item in payload.get("innings", []):
            session.innings.append(_innings_from_dict(item["state"]))
            session.batting_team_ids.append(item["batting_team_id"])
        session._innings_closed = (
            not payload.get("innings")
            or bool(payload["innings"][-1].get("closed", False))
        )
        scorer = CricketScorer.__new__(CricketScorer)
        scorer.match = match
        scorer.store = self.store
        scorer.session = session
        scorer._undo_stack = [_innings_from_dict(item) for item in payload.get("undo", [])]
        self.scorers[match_id] = scorer
        return scorer

    def _restore_from_relational(self, match_id: str) -> CricketScorer:
        """Adopt a match saved by the Python/Tkinter scorer before bridge snapshots existed."""
        record = self.store.get_match_record(match_id)
        if record is None:
            raise ValueError("No saved match exists for that match ID.")
        if record.get("status") in {"completed", "abandoned"}:
            raise ValueError("Only scheduled or in-progress matches can be resumed.")
        teams = []
        for team_data in record["teams"]:
            teams.append(Team(
                team_data["team_id"], team_data["name"],
                tuple(Player(player["player_id"], player["name"])
                      for player in team_data.get("players", [])),
            ))
        if len(teams) != 2:
            raise ValueError("Saved match does not contain two teams.")
        toss = None
        if record.get("toss_winner_team_id"):
            toss = Toss(record["toss_winner_team_id"], TossDecision(record["toss_decision"]))
        venue_row = record.get("venue")
        venue = Venue(
            venue_row["name"], venue_row["city"], venue_row["country"], venue_row["venue_id"]
        ) if venue_row else None
        lineup_by_team: dict[str, list[dict[str, Any]]] = {}
        for row_data in record.get("lineups", []):
            lineup_by_team.setdefault(row_data["team_id"], []).append(row_data)
        lineups = []
        for team in teams:
            rows = sorted(lineup_by_team.get(team.team_id, []), key=lambda item: item["batting_order"])
            if len(rows) == 11:
                lineups.append(PlayingXI(
                    team.team_id,
                    tuple(item["player_id"] for item in rows),
                    next((item["player_id"] for item in rows if item["is_captain"]), rows[0]["player_id"]),
                    next((item["player_id"] for item in rows if item["is_wicketkeeper"]), rows[0]["player_id"]),
                ))
        match = Match(
            match_id=match_id, team_a=teams[0], team_b=teams[1],
            format=MatchFormat(record["format"]), venue=record.get("venue_name") or "",
            scheduled_date=record.get("scheduled_date"), toss=toss,
            status=MatchStatus.IN_PROGRESS, venue_details=venue, lineups=tuple(lineups),
        )
        session = MatchSession(match)
        connection = self.store.connect()
        try:
            innings_rows = connection.execute(
                "SELECT innings_number, batting_team_id, is_closed FROM innings "
                "WHERE match_id=? ORDER BY innings_number", (match_id,)
            ).fetchall()
        finally:
            connection.close()
        for row_data in innings_rows:
            innings_record = self.store.get_innings_record(match_id, int(row_data["innings_number"]))
            deliveries = innings_record["deliveries"] if innings_record else []
            batting_team_id = row_data["batting_team_id"]
            batting_team = next(team for team in teams if team.team_id == batting_team_id)
            default_ids = [player.player_id for player in batting_team.players[:2]]
            striker_id = (deliveries[0].get("striker_id") if deliveries else None) or (
                innings_record.get("striker_id") if innings_record else None
            ) or default_ids[0]
            non_striker_id = (deliveries[0].get("non_striker_id") if deliveries else None) or (
                innings_record.get("non_striker_id") if innings_record else None
            ) or default_ids[1]
            stored_limit = innings_record.get("max_overs") if innings_record else None
            session.start_innings(
                batting_team_id, striker_id=striker_id, non_striker_id=non_striker_id,
                max_overs=stored_limit if stored_limit is not None else match.format.scheduled_overs,
            )
            if innings_record:
                session.current_innings.max_wickets = int(innings_record.get("max_wickets") or 10)
                session.current_innings.enforce_bowler_limit = bool(
                    innings_record.get("enforce_bowler_limit", match.format.value != "test")
                )
            for row in deliveries:
                current = session.current_innings
                if current is not None:
                    # The relational delivery log records the exact active pair for
                    # every ball, including replacements and unusual end changes.
                    current.striker_id = row.get("striker_id")
                    current.non_striker_id = row.get("non_striker_id")
                dismissal = None
                if row.get("dismissal_type"):
                    dismissal = Dismissal(
                        DismissalType(row["dismissal_type"]), row["dismissed_player_id"],
                        row.get("fielder_id"),
                    )
                delivery = Delivery(
                    batter_runs=int(row["batter_runs"]),
                    extras=Extras(
                        int(row["wides"]), int(row["no_balls"]), int(row["byes"]),
                        int(row["leg_byes"]), int(row["penalty_runs"]),
                    ),
                    wicket=bool(row["wicket"]),
                    striker_id=row.get("striker_id"),
                    non_striker_id=row.get("non_striker_id"),
                    bowler_id=row.get("bowler_id"),
                    dismissal=dismissal,
                    batters_crossed=bool(row.get("batters_crossed", 0)),
                )
                session.record_delivery(delivery)
            if bool(row_data["is_closed"]):
                session.close_innings()
        scorer = CricketScorer.__new__(CricketScorer)
        scorer.match = match
        scorer.store = self.store
        scorer.session = session
        scorer._undo_stack = []
        self.scorers[match_id] = scorer
        self._save(scorer)
        return scorer

    def dispatch(self, request: dict[str, Any]) -> dict[str, Any]:
        command = request.get("command")
        if command == "ping":
            return {"protocol": 2, "engine": "python", "database": str(self.database_path)}
        if command == "create_match":
            setup = MatchSetup(
                team_a_name=str(request["team_a_name"]),
                team_b_name=str(request["team_b_name"]),
                team_a_players=tuple(map(str, request["team_a_players"])),
                team_b_players=tuple(map(str, request["team_b_players"])),
                match_format=MatchFormat(str(request["format"]).lower()),
                toss_winner=str(request["toss_winner"]),
                toss_decision=TossDecision(str(request["toss_decision"]).lower()),
                venue_name=str(request.get("venue_name", "")),
                venue_city=str(request.get("venue_city", "")),
                venue_country=str(request.get("venue_country", "")),
            )
            match = create_match(setup)
            scorer = CricketScorer(match, self.database_path)
            self.scorers[match.match_id] = scorer
            self._save(scorer)
            return self.snapshot(scorer)
        if command == "list_matches":
            return {"matches": self.store.list_recent_matches()}
        supported = {"open_match", "snapshot", "start_innings", "delivery", "undo",
                     "close_innings", "complete_match", "replace_batter", "pre_delivery_run_out"}
        if command not in supported:
            raise ValueError(f"Unsupported command: {command!r}")
        match_id = str(request.get("match_id", ""))
        scorer = self.scorers.get(match_id)
        if scorer is None and command in {"open_match", "snapshot", "start_innings", "delivery", "undo", "close_innings", "complete_match", "replace_batter", "pre_delivery_run_out"}:
            scorer = self._restore(match_id)
        if scorer is None:
            raise ValueError("Unknown or inactive match. Open a saved match first.")
        if command == "open_match" or command == "snapshot":
            return self.snapshot(scorer)
        if command == "start_innings":
            scorer.start_innings(
                str(request["batting_team_id"]), str(request["striker_id"]),
                str(request["non_striker_id"]), max_overs=request.get("max_overs"),
                follow_on=bool(request.get("follow_on", False)),
            )
            self._save(scorer)
            return self.snapshot(scorer)
        if command == "delivery":
            run_data = request.get("run_out")
            scorer.record_delivery(
                batter_runs=int(request.get("batter_runs", 0)),
                wides=int(request.get("wides", 0)), no_balls=int(request.get("no_balls", 0)),
                byes=int(request.get("byes", 0)), leg_byes=int(request.get("leg_byes", 0)),
                penalty_runs=int(request.get("penalty_runs", 0)),
                bowler_id=str(request["bowler_id"]),
                dismissal_type=DismissalType(request["dismissal_type"]) if request.get("dismissal_type") else None,
                dismissed_player_id=request.get("dismissed_player_id"),
                fielder_id=request.get("fielder_id"),
                run_out=RunOutDetails(**run_data) if run_data else None,
                obstruction_prevented_catch=bool(request.get("obstruction_prevented_catch", False)),
                obstruction_not_out_end=request.get("obstruction_not_out_end"),
                batters_crossed=bool(request.get("batters_crossed", False)),
                running_runs=request.get("running_runs"),
            )
            self._save(scorer)
            return self.snapshot(scorer)
        if command == "pre_delivery_run_out":
            scorer.record_pre_delivery_run_out(PreDeliveryRunOut(**request["event"]))
            self._save(scorer)
            return self.snapshot(scorer)
        if command == "replace_batter":
            scorer.replace_batter(str(request["player_id"]), end=str(request["end"]))
            self._save(scorer)
            return self.snapshot(scorer)
        if command == "undo":
            scorer.undo_last_delivery()
            self._save(scorer)
            return self.snapshot(scorer)
        if command == "close_innings":
            scorer.close_innings()
            self._save(scorer)
            return self.snapshot(scorer)
        if command == "complete_match":
            result_type = MatchResultType(str(request["result_type"]))
            result = MatchResult(
                result_type,
                winner_team_id=request.get("winner_team_id"),
                margin_runs=int(request.get("margin_runs", 0)),
                margin_wickets=int(request.get("margin_wickets", 0)),
                description=request.get("description"),
            )
            completed = scorer.session.complete_match(result)
            scorer.match = completed
            self._save(scorer)
            return self.snapshot(scorer)
        raise ValueError(f"Unsupported command: {command!r}")

    @staticmethod
    def snapshot(scorer: CricketScorer) -> dict[str, Any]:
        match = scorer.session.match
        innings_data = []
        for number, innings in enumerate(scorer.session.innings, start=1):
            batting = [
                {"player_id": row.player_id, "runs": row.runs, "balls": row.balls_faced,
                 "fours": row.fours, "sixes": row.sixes, "dismissal": row.dismissal}
                for row in innings.batting_scorecard
            ]
            bowling = [
                {"player_id": row.player_id, "legal_balls": row.legal_balls,
                 "runs": row.runs_conceded, "wickets": row.wickets,
                 "maidens": row.maidens, "wides": row.wides, "no_balls": row.no_balls}
                for row in innings.bowling_scorecard
            ]
            analytics = innings_analytics(innings.deliveries)
            innings_data.append({
                "number": number,
                "batting_team_id": scorer.session.batting_team_ids[number - 1],
                "runs": innings.total_runs, "wickets": innings.wickets,
                "legal_balls": innings.legal_balls, "overs": innings.overs,
                "striker_id": innings.striker_id, "non_striker_id": innings.non_striker_id,
                "closed": number < len(scorer.session.innings) or scorer.session._innings_closed,
                "deliveries": [_delivery_to_dict(ball) for ball in innings.deliveries],
                "pre_delivery_wickets": list(innings.pre_delivery_wickets),
                "batting": batting, "bowling": bowling,
                "analytics": {
                    "fall_of_wickets": [
                        {"wicket": row.wicket, "score": row.score, "overs": row.overs,
                         "batter_id": row.batter_id}
                        for row in analytics.fall_of_wickets
                    ],
                    "fielding": [
                        {"fielder_id": row.fielder_id, "catches": row.catches,
                         "stumpings": row.stumpings, "run_outs": row.run_outs,
                         "dismissals": row.dismissals}
                        for row in analytics.fielding_figures
                    ],
                    "partnerships": [
                        {"wicket": row.wicket, "runs": row.runs, "legal_balls": row.legal_balls}
                        for row in analytics.partnerships
                    ],
                    "overs": [
                        {"over": row.over_number, "runs": row.runs, "wickets": row.wickets,
                         "legal_balls": row.legal_balls, "run_rate": row.run_rate}
                        for row in analytics.overs
                    ],
                    "bowling_spells": [
                        {"bowler_id": row.bowler_id, "spell_number": row.spell_number,
                         "start_over": row.start_over, "end_over": row.end_over,
                         "legal_balls": row.legal_balls, "runs": row.runs_conceded,
                         "wickets": row.wickets, "economy": row.economy}
                        for row in bowling_spells(innings.deliveries)
                    ],
                },
            })
        candidates = player_of_match_candidates(
            tuple(innings.deliveries for innings in scorer.session.innings)
        )
        comparison = None
        chase = None
        if len(scorer.session.innings) >= 2:
            first, second = scorer.session.innings[0], scorer.session.innings[1]
            comparison_row = compare_innings(first.deliveries, second.deliveries)
            comparison = {
                "first_runs": comparison_row.first_runs,
                "first_wickets": comparison_row.first_wickets,
                "first_legal_balls": comparison_row.first_legal_balls,
                "second_runs": comparison_row.second_runs,
                "second_wickets": comparison_row.second_wickets,
                "second_legal_balls": comparison_row.second_legal_balls,
                "run_difference": comparison_row.run_difference,
                "run_rate_difference": comparison_row.run_rate_difference,
                "leader": comparison_row.leader,
            }
            if second.max_overs is not None:
                chase_row = chase_progress(
                    target=first.total_runs + 1, score=second.total_runs,
                    legal_balls=second.legal_balls, overs_limit=second.max_overs,
                )
                chase = {
                    "target": chase_row.target, "score": chase_row.score,
                    "legal_balls": chase_row.legal_balls,
                    "balls_remaining": chase_row.balls_remaining,
                    "runs_required": chase_row.runs_required,
                    "current_run_rate": chase_row.current_run_rate,
                    "required_run_rate": chase_row.required_run_rate,
                    "status": chase_row.status,
                }
        return {
            "match_id": match.match_id,
            "format": match.format.value,
            "venue": match.venue,
            "status": match.status.value,
            "result": None if match.result is None else {
                "type": match.result.result_type.value,
                "winner_team_id": match.result.winner_team_id,
                "margin_runs": match.result.margin_runs,
                "margin_wickets": match.result.margin_wickets,
                "description": match.result.description,
            },
            "toss": None if match.toss is None else {
                "winner_team_id": match.toss.winner_team_id,
                "decision": match.toss.decision.value,
            },
            "teams": [
                {"team_id": team.team_id, "name": team.name,
                 "players": [{"player_id": p.player_id, "name": p.name} for p in team.players]}
                for team in (match.team_a, match.team_b)
            ],
            "innings": innings_data,
            "match_analytics": {"innings_comparison": comparison, "chase_progress": chase},
            "player_of_match": [
                {"player_id": row.player_id, "batting_runs": row.batting_runs,
                 "wickets": row.wickets, "fielding_dismissals": row.fielding_dismissals,
                 "points": row.points}
                for row in candidates
            ],
            "can_undo": scorer.can_undo,
        }


def main() -> int:
    database = os.environ.get(
        "CRICKETKIT_DATABASE",
        str(Path.home() / ".cricketkit" / "cricketkit.db"),
    )
    bridge = Bridge(database)
    for raw in sys.stdin:
        try:
            request = json.loads(raw)
            if not isinstance(request, dict):
                raise ValueError("Each request must be a JSON object.")
            response = {"ok": True, "result": bridge.dispatch(request)}
        except Exception as exc:
            response = {"ok": False, "error": str(exc), "type": type(exc).__name__}
        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
