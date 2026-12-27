import pytest

from cricketkit.matches import (
    Match,
    MatchFormat,
    MatchOfficials,
    MatchStatus,
    Team,
    Toss,
    TossDecision,
)
from cricketkit.players import Player


@pytest.fixture
def teams() -> tuple[Team, Team]:
    return (
        Team("ind", "India", (Player("p1", "Player One"), Player("p2", "Player Two"))),
        Team("aus", "Australia", (Player("p3", "Player Three"),)),
    )


@pytest.mark.parametrize(
    ("match_format", "overs"),
    [
        (MatchFormat.TEST, None),
        (MatchFormat.ODI, 50),
        (MatchFormat.T20, 20),
        (MatchFormat.T10, 10),
    ],
)
def test_format_scheduled_overs(match_format: MatchFormat, overs: int | None) -> None:
    assert match_format.scheduled_overs == overs


def test_team_and_match_creation(teams: tuple[Team, Team]) -> None:
    india, australia = teams
    match = Match(
        "match-1",
        india,
        australia,
        MatchFormat.T20,
        venue="Delhi",
        scheduled_date="2026-12-27",
    )
    assert match.status is MatchStatus.SCHEDULED
    assert match.format.scheduled_overs == 20
    assert len(match.team_a.players) == 2


def test_toss_must_belong_to_a_match_team(teams: tuple[Team, Team]) -> None:
    india, australia = teams
    with pytest.raises(ValueError, match="Toss winner"):
        Match(
            "match-2",
            india,
            australia,
            MatchFormat.ODI,
            toss=Toss("eng", TossDecision.BAT),
        )


def test_valid_toss_is_preserved(teams: tuple[Team, Team]) -> None:
    india, australia = teams
    toss = Toss("ind", TossDecision.BOWL)
    match = Match("match-3", india, australia, MatchFormat.TEST, toss=toss)
    assert match.toss == toss


def test_match_requires_distinct_teams(teams: tuple[Team, Team]) -> None:
    india, _ = teams
    with pytest.raises(ValueError, match="different teams"):
        Match("match-4", india, india, MatchFormat.T20)


def test_team_rejects_duplicate_players() -> None:
    player = Player("p1", "Player One")
    with pytest.raises(ValueError, match="duplicate player IDs"):
        Team("ind", "India", (player, player))


@pytest.mark.parametrize("name", ["", "   "])
def test_team_requires_name(name: str) -> None:
    with pytest.raises(ValueError, match="Team name"):
        Team("ind", name)


def test_match_officials_can_be_assigned_to_roles(teams: tuple[Team, Team]) -> None:
    india, australia = teams
    officials = MatchOfficials(
        on_field_umpire_1="Umpire One",
        on_field_umpire_2="Umpire Two",
        third_umpire="Third Umpire",
        match_referee="Match Referee",
    )
    match = Match(
        "match-officials",
        india,
        australia,
        MatchFormat.ODI,
        officials=officials,
    )
    assert match.officials == officials
    assert match.officials.reserve_umpire is None


@pytest.mark.parametrize(
    "officials",
    [
        MatchOfficials(on_field_umpire_1=" "),
        MatchOfficials(on_field_umpire_2=""),
        MatchOfficials(third_umpire=" "),
        MatchOfficials(reserve_umpire=""),
        MatchOfficials(match_referee=" "),
    ],
)
def test_match_official_names_cannot_be_blank(officials: MatchOfficials) -> None:
    with pytest.raises(ValueError, match="non-empty"):
        MatchOfficials(
            on_field_umpire_1=officials.on_field_umpire_1,
            on_field_umpire_2=officials.on_field_umpire_2,
            third_umpire=officials.third_umpire,
            reserve_umpire=officials.reserve_umpire,
            match_referee=officials.match_referee,
        )
