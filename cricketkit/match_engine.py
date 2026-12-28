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

    def _eligible_players(self, team_id: str) -> set[str]:
        for lineup in self.match.lineups:
            if lineup.team_id == team_id:
                return set(lineup.player_ids)
        team = self.match.team_a if self.match.team_a.team_id == team_id else self.match.team_b
        return {player.player_id for player in team.players}

    def _opponent_team_id(self, team_id: str) -> str:
        return self.match.team_b.team_id if team_id == self.match.team_a.team_id else self.match.team_a.team_id

    def start_innings(
        self,
        batting_team_id: str,
        *,
        striker_id: str,
        non_striker_id: str,
        max_overs: int | None = None,
        follow_on: bool = False,
    ) -> Innings:
        if self.is_complete:
            raise ValueError("Cannot start an innings after match completion.")
        if not self._innings_closed:
            raise ValueError("The previous innings must be closed first.")
        valid_teams = {self.match.team_a.team_id, self.match.team_b.team_id}
        if batting_team_id not in valid_teams:
            raise ValueError("Batting team must be one of the match teams.")
        if not self.innings and self.match.toss is not None:
            toss = self.match.toss
            expected_first_batting_team = (
                toss.winner_team_id
                if toss.decision.value == "bat"
                else self._opponent_team_id(toss.winner_team_id)
            )
            if batting_team_id != expected_first_batting_team:
                raise ValueError("First batting team must follow the toss decision.")
        if self.batting_team_ids and self.batting_team_ids[-1] == batting_team_id:
            valid_follow_on = (
                self.match.format.value == "test"
                and follow_on
                and len(self.batting_team_ids) == 2
                and self.batting_team_ids[0] != batting_team_id
            )
            if not valid_follow_on:
                raise ValueError("The same team cannot bat in consecutive innings without a valid Test follow-on.")
        elif follow_on:
            raise ValueError("A follow-on can only be applied when the same team bats again.")
        if not striker_id.strip() or not non_striker_id.strip():
            raise ValueError("Opening batter IDs cannot be empty.")
        if striker_id == non_striker_id:
            raise ValueError("Striker and non-striker must be different players.")
        eligible_batters = self._eligible_players(batting_team_id)
        if eligible_batters and not {striker_id, non_striker_id}.issubset(eligible_batters):
            raise ValueError("Both opening batters must belong to the selected batting team.")
        innings_limit = 4 if self.match.format.value == "test" else 2
        if len(self.innings) >= innings_limit:
            raise ValueError("The match has reached its innings limit.")
        if max_overs is None:
            max_overs = self.match.format.scheduled_overs
        if max_overs is None and self.match.format.value != "test":
            raise ValueError("A limited-overs innings requires an over limit.")
        scheduled_overs = self.match.format.scheduled_overs
        if scheduled_overs is not None and max_overs is not None and max_overs > scheduled_overs:
            raise ValueError("An innings cannot exceed its format's scheduled overs.")
        current = Innings(
            max_overs=max_overs,
            striker_id=striker_id,
            non_striker_id=non_striker_id,
            enforce_bowler_limit=self.match.format.value != "test",
        )
        self.innings.append(current)
        self.batting_team_ids.append(batting_team_id)
        self._innings_closed = False
        return current

    def record_delivery(self, delivery: Delivery) -> None:
        current = self.current_innings
        if current is None:
            raise ValueError("Start an innings before recording deliveries.")
        batting_team_id = self.batting_team_ids[-1]
        fielding_team_id = self._opponent_team_id(batting_team_id)
        expected_striker = current.striker_id
        expected_non_striker = current.non_striker_id
        if delivery.striker_id is not None and delivery.striker_id != expected_striker:
            raise ValueError("Delivery striker does not match the active striker.")
        if delivery.non_striker_id is not None and delivery.non_striker_id != expected_non_striker:
            raise ValueError("Delivery non-striker does not match the active non-striker.")
        batting_players = self._eligible_players(batting_team_id)
        fielding_players = self._eligible_players(fielding_team_id)
        if batting_players and not {expected_striker, expected_non_striker}.issubset(batting_players):
            raise ValueError("Active batters must belong to the batting team.")
        if delivery.bowler_id is not None and fielding_players and delivery.bowler_id not in fielding_players:
            raise ValueError("Bowler must belong to the fielding team.")
        if (
            delivery.dismissal is not None
            and delivery.dismissal.fielder_id is not None
            and fielding_players
            and delivery.dismissal.fielder_id not in fielding_players
        ):
            raise ValueError("Fielder must belong to the fielding team.")
        current.add_delivery(
            replace(
                delivery,
                striker_id=expected_striker,
                non_striker_id=expected_non_striker,
            )
        )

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
