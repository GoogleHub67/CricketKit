"""Offline JSON-lines process bridge for the Scala desktop frontend.

The protocol is deliberately line-oriented: one JSON request per stdin line and
one JSON response per stdout line. Diagnostics belong on stderr only.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from cricketkit.application import CricketScorer, MatchSetup, create_match
from cricketkit.matches import MatchFormat, TossDecision
from cricketkit.scoring import DismissalType


class Bridge:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path).expanduser()
        self.scorers: dict[str, CricketScorer] = {}

    def dispatch(self, request: dict[str, Any]) -> dict[str, Any]:
        command = request.get("command")
        if command == "ping":
            return {"protocol": 1, "engine": "python", "database": str(self.database_path)}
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
            return {"match_id": match.match_id, "status": "created", "teams": [
                {"id": match.team_a.team_id, "name": match.team_a.name,
                 "players": [{"id": p.player_id, "name": p.name} for p in match.team_a.players]},
                {"id": match.team_b.team_id, "name": match.team_b.name,
                 "players": [{"id": p.player_id, "name": p.name} for p in match.team_b.players]},
            ]}
        supported = {"start_innings", "delivery", "undo", "close_innings", "snapshot", "list_matches"}
        if command not in supported:
            raise ValueError(f"Unsupported command: {command!r}")
        match_id = str(request.get("match_id", ""))
        scorer = self.scorers.get(match_id)
        if command != "list_matches" and scorer is None:
            raise ValueError("Match is not active in this bridge process.")
        if command == "start_innings":
            scorer.start_innings(
                str(request["batting_team_id"]), str(request["striker_id"]),
                str(request["non_striker_id"]), max_overs=request.get("max_overs"),
                follow_on=bool(request.get("follow_on", False)),
            )
            return self.snapshot(scorer)
        if command == "delivery":
            scorer.record_delivery(
                batter_runs=int(request.get("batter_runs", 0)),
                wides=int(request.get("wides", 0)), no_balls=int(request.get("no_balls", 0)),
                byes=int(request.get("byes", 0)), leg_byes=int(request.get("leg_byes", 0)),
                penalty_runs=int(request.get("penalty_runs", 0)),
                bowler_id=str(request["bowler_id"]),
                dismissal_type=(DismissalType(request["dismissal_type"])
                                if request.get("dismissal_type") else None),
                dismissed_player_id=request.get("dismissed_player_id"),
                fielder_id=request.get("fielder_id"),
            )
            return self.snapshot(scorer)
        if command == "undo":
            scorer.undo_last_delivery()
            return self.snapshot(scorer)
        if command == "close_innings":
            scorer.close_innings()
            return self.snapshot(scorer)
        if command == "snapshot":
            return self.snapshot(scorer)
        if command == "list_matches":
            store = scorer.store if scorer else None
            if store is None:
                from cricketkit.storage import SQLiteStore
                store = SQLiteStore(self.database_path)
                store.initialize()
            return {"matches": store.list_recent_matches()}
        raise ValueError(f"Unsupported command: {command!r}")

    @staticmethod
    def snapshot(scorer: CricketScorer) -> dict[str, Any]:
        innings = scorer.current_innings
        if innings is None and scorer.session.innings:
            innings = scorer.session.innings[-1]
        return {
            "match_id": scorer.match.match_id,
            "innings": None if innings is None else {
                "runs": innings.total_runs,
                "wickets": innings.wickets,
                "legal_balls": innings.legal_balls,
                "overs": f"{innings.legal_balls // 6}.{innings.legal_balls % 6}",
                "striker_id": innings.striker_id,
                "non_striker_id": innings.non_striker_id,
            },
            "can_undo": scorer.can_undo,
        }


def main() -> int:
    database = os.environ.get(
        "CRICKETKIT_DATABASE",
        str(Path.home() / ".cricketkit" / "cricketkit.sqlite3"),
    )
    bridge = Bridge(database)
    for raw in sys.stdin:
        try:
            request = json.loads(raw)
            if not isinstance(request, dict):
                raise ValueError("Each request must be a JSON object.")
            response = {"ok": True, "result": bridge.dispatch(request)}
        except Exception as exc:  # protocol boundary: return a structured error
            response = {"ok": False, "error": str(exc), "type": type(exc).__name__}
        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
