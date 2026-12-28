"""Application services that connect the CricketKit domain engine to a desktop UI."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from uuid import uuid4

from cricketkit.match_engine import MatchSession
from cricketkit.matches import (
    Match, MatchFormat, PlayingXI, Team, Toss, TossDecision, Venue,
)
from cricketkit.players import Player
from cricketkit.scoring import Delivery, Dismissal, DismissalType, Extras, PreDeliveryRunOut, RunOutDetails, PreDeliveryRunOut, RunOutDetails
from cricketkit.storage import SQLiteStore


@dataclass(frozen=True, slots=True)
class MatchSetup:
    team_a_name: str
    team_b_name: str
    team_a_players: tuple[str, ...]
    team_b_players: tuple[str, ...]
    match_format: MatchFormat
    toss_winner: str
    toss_decision: TossDecision
    venue_name: str = ""
    venue_city: str = ""
    venue_country: str = ""


def create_match(setup: MatchSetup) -> Match:
    """Create a validated match with two complete playing XIs."""
    if len(setup.team_a_players) != 11 or len(setup.team_b_players) != 11:
        raise ValueError("Enter exactly 11 players for each team.")
    if any(not name.strip() for name in (*setup.team_a_players, *setup.team_b_players)):
        raise ValueError("Player names cannot be blank.")
    if len({name.strip().casefold() for name in setup.team_a_players}) != 11:
        raise ValueError("Team A cannot contain duplicate player names.")
    if len({name.strip().casefold() for name in setup.team_b_players}) != 11:
        raise ValueError("Team B cannot contain duplicate player names.")

    match_id = f"match-{uuid4().hex[:12]}"
    team_a_id, team_b_id = "team-a", "team-b"
    players_a = tuple(Player(f"a-{i}", name.strip()) for i, name in enumerate(setup.team_a_players, 1))
    players_b = tuple(Player(f"b-{i}", name.strip()) for i, name in enumerate(setup.team_b_players, 1))
    team_a, team_b = Team(team_a_id, setup.team_a_name.strip(), players_a), Team(
        team_b_id, setup.team_b_name.strip(), players_b
    )
    if not team_a.name or not team_b.name:
        raise ValueError("Team names cannot be blank.")
    if team_a.name.casefold() == team_b.name.casefold():
        raise ValueError("Team names must be different.")

    venue = None
    if setup.venue_name.strip():
        venue = Venue(
            setup.venue_name.strip(),
            setup.venue_city.strip() or "Unknown",
            setup.venue_country.strip() or "Unknown",
            f"venue:{match_id}",
        )
    return Match(
        match_id=match_id,
        team_a=team_a,
        team_b=team_b,
        format=setup.match_format,
        venue=setup.venue_name.strip(),
        scheduled_date=date.today().isoformat(),
        toss=Toss(setup.toss_winner, setup.toss_decision),
        venue_details=venue,
        lineups=(
            PlayingXI(team_a_id, tuple(p.player_id for p in players_a), players_a[0].player_id, players_a[1].player_id),
            PlayingXI(team_b_id, tuple(p.player_id for p in players_b), players_b[0].player_id, players_b[1].player_id),
        ),
    )


class CricketScorer:
    """Coordinates a live MatchSession and durable SQLite snapshots."""

    def __init__(self, match: Match, database_path: str | Path) -> None:
        self.match = match
        self.store = SQLiteStore(database_path)
        self.store.initialize()
        self.session = MatchSession(match)
        self._undo_stack = []
        self.store.save_match(self.session.match)
        from cricketkit.bridge import persist_scorer_snapshot
        persist_scorer_snapshot(self)

    @property
    def current_innings(self):
        return self.session.current_innings

    @property
    def batting_team(self) -> Team:
        team_id = self.session.batting_team_ids[-1]
        return self.team_by_id(team_id)

    def team_by_id(self, team_id: str) -> Team:
        for team in (self.match.team_a, self.match.team_b):
            if team.team_id == team_id:
                return team
        raise ValueError("Unknown team ID.")

    def player_name(self, player_id: str | None) -> str:
        if player_id is None:
            return "—"
        for team in (self.match.team_a, self.match.team_b):
            for player in team.players:
                if player.player_id == player_id:
                    return player.name
        return player_id

    def start_innings(
        self, batting_team_id: str, striker_id: str, non_striker_id: str,
        *, max_overs: int | None = None, follow_on: bool = False,
    ) -> None:
        self._undo_stack.clear()
        self.session.start_innings(
            batting_team_id, striker_id=striker_id, non_striker_id=non_striker_id,
            max_overs=max_overs, follow_on=follow_on,
        )
        self._persist()

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    def record_delivery(
        self, *, batter_runs: int = 0, wides: int = 0, no_balls: int = 0,
        byes: int = 0, leg_byes: int = 0, penalty_runs: int = 0,
        bowler_id: str, dismissal_type: DismissalType | None = None,
        dismissed_player_id: str | None = None, fielder_id: str | None = None,
        run_out: RunOutDetails | None = None, obstruction_prevented_catch: bool = False,
        obstruction_not_out_end: str | None = None, batters_crossed: bool = False,
        running_runs: int | None = None,
    ) -> None:
        dismissal = None
        if dismissal_type is not None:
            if dismissed_player_id is None:
                raise ValueError("Choose the dismissed batter.")
            dismissal = Dismissal(dismissal_type, dismissed_player_id, fielder_id)
        if self.current_innings is None:
            raise ValueError("Start an innings before recording deliveries.")
        previous_state = deepcopy(self.current_innings)
        self.session.record_delivery(Delivery(
            batter_runs=batter_runs,
            extras=Extras(wides, no_balls, byes, leg_byes, penalty_runs),
            bowler_id=bowler_id,
            striker_id=self.current_innings.striker_id,
            non_striker_id=self.current_innings.non_striker_id,
            dismissal=dismissal,
            run_out=run_out,
            obstruction_prevented_catch=obstruction_prevented_catch,
            obstruction_not_out_end=obstruction_not_out_end,
            batters_crossed=batters_crossed,
            running_runs=running_runs,
        ))
        self._undo_stack.append(previous_state)
        self._persist()

    def record_pre_delivery_run_out(self, event: PreDeliveryRunOut) -> None:
        """Record a Law 38.3 dismissal without counting a ball in the over."""
        if self.current_innings is None:
            raise ValueError("Start an innings before recording a dismissal.")
        previous_state = deepcopy(self.current_innings)
        self.current_innings.record_pre_delivery_run_out(event)
        self._undo_stack.append(previous_state)
        self._persist()

    def undo_last_delivery(self) -> None:
        """Undo the latest delivery and restore the complete innings state."""
        if not self._undo_stack or self.current_innings is None:
            raise ValueError("There is no delivery to undo.")
        self.session.innings[-1] = self._undo_stack.pop()
        self._persist()

    def replace_batter(self, player_id: str, *, end: str = "striker") -> None:
        innings = self.current_innings
        if innings is None:
            raise ValueError("There is no active innings.")
        innings.replace_batter(player_id, end=end)
        self._persist()

    def close_innings(self) -> None:
        self.session.close_innings()
        self._persist(closed=True)

    def _persist(self, *, closed: bool = False) -> None:
        innings = self.session.innings[-1]
        self.store.save_innings(
            self.match.match_id, self.session.batting_team_ids[-1],
            len(self.session.innings), innings, closed=closed,
        )
        from cricketkit.bridge import persist_scorer_snapshot
        persist_scorer_snapshot(self)
