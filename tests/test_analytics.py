from cricketkit.analytics import chase_progress, innings_analytics
from cricketkit.scoring import Delivery, Dismissal, DismissalType, Extras


def test_partnerships_split_at_dismissals_and_keep_unfinished_stand() -> None:
    deliveries = [
        Delivery(batter_runs=2, striker_id="a", non_striker_id="b"),
        Delivery(batter_runs=4, striker_id="a", non_striker_id="b"),
        Delivery(striker_id="a", non_striker_id="b", dismissal=Dismissal(DismissalType.BOWLED, "a")),
        Delivery(batter_runs=3, striker_id="c", non_striker_id="b"),
    ]
    result = innings_analytics(deliveries)
    assert [(p.wicket, p.runs, p.legal_balls) for p in result.partnerships] == [(1, 6, 3), (2, 3, 1)]
    assert result.highest_partnership == result.partnerships[0]


def test_fall_of_wicket_uses_cumulative_score_and_legal_ball_position() -> None:
    deliveries = [
        Delivery(batter_runs=1, striker_id="a", non_striker_id="b"),
        Delivery(extras=Extras(wides=1), striker_id="b", non_striker_id="a"),
        Delivery(batter_runs=2, striker_id="b", non_striker_id="a",
                 dismissal=Dismissal(DismissalType.RUN_OUT, "b", "fielder")),
    ]
    fall = innings_analytics(deliveries).fall_of_wickets[0]
    assert (fall.wicket, fall.score, fall.overs, fall.batter_id) == (1, 4, "0.2", "b")


def test_empty_innings_has_an_empty_first_partnership() -> None:
    result = innings_analytics([])
    assert len(result.partnerships) == 1
    assert result.partnerships[0].runs == 0
    assert result.fall_of_wickets == ()
    assert result.overs == ()


def test_fielding_figures_count_catches_stumpings_and_run_outs() -> None:
    deliveries = [
        Delivery(dismissal=Dismissal(DismissalType.CAUGHT, "batter-a", "fielder-z")),
        Delivery(dismissal=Dismissal(DismissalType.STUMPED, "batter-b", "keeper")),
        Delivery(dismissal=Dismissal(DismissalType.RUN_OUT, "batter-c", "fielder-z")),
        Delivery(dismissal=Dismissal(DismissalType.RUN_OUT, "batter-d", "fielder-z")),
        Delivery(dismissal=Dismissal(DismissalType.BOWLED, "batter-e")),
    ]
    figures = innings_analytics(deliveries).fielding_figures
    assert [(f.fielder_id, f.catches, f.stumpings, f.run_outs, f.dismissals) for f in figures] == [
        ("fielder-z", 1, 0, 2, 3),
        ("keeper", 0, 1, 0, 1),
    ]


def test_unattributed_dismissals_do_not_create_fielding_credit() -> None:
    deliveries = [
        Delivery(dismissal=Dismissal(DismissalType.BOWLED, "batter-a")),
        Delivery(dismissal=Dismissal(DismissalType.LBW, "batter-b")),
    ]
    assert innings_analytics(deliveries).fielding_figures == ()


def test_over_summaries_include_extras_and_only_close_after_six_legal_balls() -> None:
    deliveries = [
        Delivery(batter_runs=4),
        Delivery(extras=Extras(wides=1)),
        Delivery(batter_runs=0),
        Delivery(batter_runs=1),
        Delivery(batter_runs=6),
        Delivery(extras=Extras(no_balls=1), batter_runs=2),
        Delivery(batter_runs=0),
        Delivery(batter_runs=3),
        Delivery(batter_runs=0),
        Delivery(batter_runs=3),
    ]
    result = innings_analytics(deliveries)
    first, second = result.overs
    assert (first.over_number, first.runs, first.legal_balls) == (1, 18, 6)
    assert (first.batter_runs, first.extras, first.boundaries, first.dot_balls) == (16, 2, 2, 2)
    assert first.run_rate == 18.0
    assert (second.over_number, second.runs, second.legal_balls) == (2, 3, 2)


def test_over_summary_tracks_wickets_and_partial_over() -> None:
    deliveries = [
        Delivery(dismissal=Dismissal(DismissalType.BOWLED, "batter-a")),
        Delivery(batter_runs=2),
    ]
    over = innings_analytics(deliveries).overs[0]
    assert (over.over_number, over.runs, over.wickets, over.legal_balls) == (1, 2, 1, 2)



def test_chase_progress_calculates_required_rate_and_remaining_balls() -> None:
    result = chase_progress(target=181, score=90, legal_balls=60, overs_limit=20)
    assert (result.runs_required, result.balls_remaining) == (91, 60)
    assert result.current_run_rate == 9.0
    assert result.required_run_rate == 9.1
    assert result.status == "in_progress"


def test_chase_progress_marks_target_reached_as_won() -> None:
    result = chase_progress(target=101, score=101, legal_balls=48, overs_limit=10)
    assert result.runs_required == 0
    assert result.required_run_rate == 0.0
    assert result.status == "won"


def test_chase_progress_marks_exhausted_overs_as_lost() -> None:
    result = chase_progress(target=101, score=99, legal_balls=60, overs_limit=10)
    assert result.balls_remaining == 0
    assert result.required_run_rate is None
    assert result.status == "lost"


def test_chase_progress_rejects_invalid_values() -> None:
    import pytest

    with pytest.raises(ValueError):
        chase_progress(target=0, score=20, legal_balls=5, overs_limit=10)
    with pytest.raises(ValueError):
        chase_progress(target=50, score=-1, legal_balls=5, overs_limit=10)

def test_player_innings_figures_calculate_batting_and_bowling_totals() -> None:
    from cricketkit.analytics import player_innings_figures

    deliveries = [
        Delivery(batter_runs=4, striker_id="bat-a", bowler_id="bowl-x"),
        Delivery(extras=Extras(wides=1), striker_id="bat-a", bowler_id="bowl-x"),
        Delivery(extras=Extras(no_balls=1), batter_runs=2, striker_id="bat-a", bowler_id="bowl-x"),
        Delivery(extras=Extras(byes=2), striker_id="bat-b", bowler_id="bowl-x"),
        Delivery(striker_id="bat-b", bowler_id="bowl-x",
                 dismissal=Dismissal(DismissalType.CAUGHT, "bat-b", "fielder")),
    ]
    result = player_innings_figures(deliveries)
    batter = {item.batter_id: item for item in result.batting}
    bowler = result.bowling[0]

    assert (batter["bat-a"].runs, batter["bat-a"].balls_faced) == (6, 2)
    assert (batter["bat-a"].fours, batter["bat-a"].sixes) == (1, 0)
    assert batter["bat-b"].dismissed is True
    assert batter["bat-b"].dismissal_type == DismissalType.CAUGHT
    assert (bowler.legal_balls, bowler.overs, bowler.runs_conceded, bowler.wickets) == (3, "0.3", 8, 1)
    assert bowler.economy == 16.0


def test_player_figures_do_not_credit_run_outs_to_bowler() -> None:
    from cricketkit.analytics import player_innings_figures

    result = player_innings_figures([
        Delivery(striker_id="bat", bowler_id="bowl",
                 dismissal=Dismissal(DismissalType.RUN_OUT, "bat", "fielder"))
    ])
    assert result.bowling[0].wickets == 0
    assert result.batting[0].dismissed is True


def test_player_figures_without_player_ids_are_empty() -> None:
    from cricketkit.analytics import player_innings_figures

    result = player_innings_figures([Delivery(batter_runs=1)])
    assert result.batting == ()
    assert result.bowling == ()


def test_bowling_spells_split_when_bowler_changes_and_returns() -> None:
    from cricketkit.analytics import bowling_spells
    items = [Delivery(batter_runs=1, bowler_id="x"), Delivery(batter_runs=2, bowler_id="x"), Delivery(batter_runs=4, bowler_id="y"), Delivery(extras=Extras(wides=1), bowler_id="y"), Delivery(batter_runs=0, bowler_id="x")]
    spells = bowling_spells(items)
    assert [(s.bowler_id, s.spell_number, s.legal_balls, s.runs_conceded) for s in spells] == [("x", 1, 2, 3), ("y", 1, 1, 5), ("x", 2, 1, 0)]

def test_innings_comparison_reports_totals_and_rates() -> None:
    from cricketkit.analytics import compare_innings
    result = compare_innings([Delivery(batter_runs=4), Delivery(batter_runs=2)], [Delivery(batter_runs=1), Delivery(batter_runs=1)])
    assert (result.first_runs, result.second_runs, result.run_difference, result.leader) == (6, 2, 4, "first")
    assert result.run_rate_difference == 12.0

def test_player_of_match_candidates_use_transparent_points() -> None:
    from cricketkit.analytics import player_of_match_candidates
    items = [Delivery(batter_runs=30, striker_id="allrounder", bowler_id="bowler"), Delivery(striker_id="other", bowler_id="bowler", dismissal=Dismissal(DismissalType.CAUGHT, "other", "fielder"))]
    candidates = player_of_match_candidates((items,))
    assert candidates[0].player_id == "allrounder" and candidates[0].points == 30
    assert next(x for x in candidates if x.player_id == "bowler").points == 20
    assert next(x for x in candidates if x.player_id == "fielder").points == 10
