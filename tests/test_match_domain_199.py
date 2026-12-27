import pytest

from cricketkit.matches import (
    Match, MatchFormat, MatchResult, MatchResultType, MatchStatus,
    PlayingXI, Team, Venue,
)
from cricketkit.players import Player


def _teams():
    players_a = tuple(Player(f"a{i}", f"A Player {i}") for i in range(1, 12))
    players_b = tuple(Player(f"b{i}", f"B Player {i}") for i in range(1, 12))
    return Team("a", "Alpha", players_a), Team("b", "Beta", players_b)


def test_structured_venue_requires_location_fields():
    assert Venue("M. Chinnaswamy Stadium", "Bengaluru", "India").city == "Bengaluru"
    with pytest.raises(ValueError):
        Venue("Ground", "", "India")


def test_playing_xi_requires_eleven_unique_players():
    with pytest.raises(ValueError, match="exactly 11"):
        PlayingXI("a", ("p1",), "p1", "p1")
    with pytest.raises(ValueError, match="duplicate"):
        PlayingXI("a", ("p1",) * 11, "p1", "p1")


def test_playing_xi_captain_and_keeper_must_be_selected():
    players = tuple(f"p{i}" for i in range(11))
    with pytest.raises(ValueError, match="Captain"):
        PlayingXI("a", players, "outside", players[0])
    with pytest.raises(ValueError, match="Wicketkeeper"):
        PlayingXI("a", players, players[0], "outside")


def test_match_accepts_complete_lineups_and_structured_venue():
    team_a, team_b = _teams()
    xi_a = PlayingXI("a", tuple(p.player_id for p in team_a.players), "a1", "a2")
    xi_b = PlayingXI("b", tuple(p.player_id for p in team_b.players), "b1", "b2")
    match = Match(
        "m1", team_a, team_b, MatchFormat.T20,
        venue_details=Venue("Ground", "Delhi", "India"),
        lineups=(xi_a, xi_b),
    )
    assert len(match.lineups) == 2


def test_match_lineups_must_cover_both_teams():
    team_a, team_b = _teams()
    xi_a = PlayingXI("a", tuple(p.player_id for p in team_a.players), "a1", "a2")
    with pytest.raises(ValueError, match="one XI"):
        Match("m1", team_a, team_b, MatchFormat.T20, lineups=(xi_a,))


@pytest.mark.parametrize(
    "result",
    [
        MatchResult(MatchResultType.WIN, "a", margin_runs=10),
        MatchResult(MatchResultType.WIN, "b", margin_wickets=3),
        MatchResult(MatchResultType.TIE),
        MatchResult(MatchResultType.DRAW),
        MatchResult(MatchResultType.NO_RESULT),
    ],
)
def test_match_results_validate_and_represent_common_outcomes(result):
    assert result.result_type in MatchResultType


def test_win_requires_winner_and_exactly_one_margin():
    with pytest.raises(ValueError):
        MatchResult(MatchResultType.WIN, margin_runs=5)
    with pytest.raises(ValueError):
        MatchResult(MatchResultType.WIN, "a")
    with pytest.raises(ValueError):
        MatchResult(MatchResultType.WIN, "a", margin_runs=5, margin_wickets=2)


def test_non_win_result_cannot_have_winner_or_margin():
    with pytest.raises(ValueError):
        MatchResult(MatchResultType.TIE, winner_team_id="a")


def test_completed_match_requires_valid_result():
    team_a, team_b = _teams()
    with pytest.raises(ValueError, match="requires completed"):
        Match(
            "m1", team_a, team_b, MatchFormat.T20,
            result=MatchResult(MatchResultType.WIN, "a", margin_runs=4),
        )
    with pytest.raises(ValueError, match="must have a result"):
        Match("m2", team_a, team_b, MatchFormat.T20, status=MatchStatus.COMPLETED)
    with pytest.raises(ValueError, match="Winning team"):
        Match(
            "m3", team_a, team_b, MatchFormat.T20,
            status=MatchStatus.COMPLETED,
            result=MatchResult(MatchResultType.WIN, "outsider", margin_runs=4),
        )
