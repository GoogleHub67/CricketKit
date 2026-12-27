"""Match-level orchestration for innings and match lifecycle."""

from dataclasses import replace

from cricketkit.matches import Match, MatchResult, MatchStatus
from cricketkit.scoring.delivery import Delivery
from cricketkit.scoring.innings import Innings


class MatchSession:
    """Mutable scoring session backed by immutable match metadata."""

    def __init__(self, match: Match) -> None:
        if match.status not in (MatchStatus.SCHEDULED, MatchStatus.IN_PROGRESS):
            raise ValueError("Only a scheduled or in-progress match can be opened.")
        self.match = replace(match, status=MatchStatus.IN_PROGRESS)
        self.innings: list[Innings] = []
        self.batting_team_ids: list[str] = []
        self._innings_closed = True
        self._completed_match: Match | None = None

    @property
    def current_innings(self) -> Innings | None:
        return self.innings[-1] if self.innings and not self._innings_closed else None

    @property
    def is_complete(self) -> bool:
        return self._completed_match is not None

    @property
    def completed_match(self) -> Match | None:
        return self._completed_match

    def start_innings(
        self,
        batting_team_id: str,
        *,
        striker_id: str,
        non_striker_id: str,
        max_overs: int | None = None,
    ) -> Innings:
        if self.is_complete:
            raise ValueError("Cannot start an innings after match completion.")
        if not self._innings_closed:
            raise ValueError("The previous innings must be closed first.")
        valid_teams = {self.match.team_a.team_id, self.match.team_b.team_id}
        if batting_team_id not in valid_teams:
            raise ValueError("Batting team must be one of the match teams.")
        if self.batting_team_ids and self.batting_team_ids[-1] == batting_team_id:
            raise ValueError("The same team cannot bat in consecutive innings.")
        innings_limit = 4 if self.match.format.value == "test" else 2
        if len(self.innings) >= innings_limit:
            raise ValueError("The match has reached its innings limit.")
        if max_overs is None:
            max_overs = self.match.format.scheduled_overs
        if max_overs is None and self.match.format.value != "test":
            raise ValueError("A limited-overs innings requires an over limit.")
        current = Innings(
            max_overs=max_overs,
            striker_id=striker_id,
            non_striker_id=non_striker_id,
        )
        self.innings.append(current)
        self.batting_team_ids.append(batting_team_id)
        self._innings_closed = False
        return current

    def record_delivery(self, delivery: Delivery) -> None:
        current = self.current_innings
        if current is None:
            raise ValueError("Start an innings before recording deliveries.")
        current.add_delivery(delivery)

    def close_innings(self) -> None:
        current = self.current_innings
        if current is None:
            raise ValueError("There is no active innings to close.")
        self._innings_closed = True

    def complete_match(self, result: MatchResult) -> Match:
        if self.is_complete:
            raise ValueError("The match is already completed.")
        if not self._innings_closed:
            raise ValueError("Close the active innings before completing the match.")
        if not self.innings:
            raise ValueError("A match must contain at least one innings.")
        self._completed_match = replace(
            self.match,
            status=MatchStatus.COMPLETED,
            result=result,
        )
        self.match = self._completed_match
        return self._completed_match
