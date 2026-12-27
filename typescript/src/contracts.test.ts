import type {
  DeliveryInput,
  InningsSnapshot,
  MatchSummary,
} from "./contracts";

const match: MatchSummary = {
  match_id: "match-example",
  format: "t20",
  venue_name: null,
  scheduled_date: "2026-12-27",
  status: "in_progress",
  toss_winner_team_id: "team-a",
  toss_decision: "bat",
  teams: [
    { team_id: "team-a", name: "Falcons", players: [{ player_id: "a-1", name: "Opener" }] },
    { team_id: "team-b", name: "Titans", players: [{ player_id: "b-1", name: "Bowler" }] },
  ],
  lineups: [],
  result: null,
};

const delivery: DeliveryInput = {
  batter_runs: 4,
  bowler_id: "b-1",
};

const innings: InningsSnapshot = {
  innings_id: 1,
  match_id: match.match_id,
  batting_team_id: "team-a",
  innings_number: 1,
  total_runs: 4,
  wickets: 0,
  legal_balls: 1,
  is_closed: 0,
  deliveries: [{
    sequence_number: 1,
    over_number: 1,
    batter_runs: delivery.batter_runs ?? 0,
    wicket: 0,
    wides: 0,
    no_balls: 0,
    byes: 0,
    leg_byes: 0,
    penalty_runs: 0,
    striker_id: "a-1",
    non_striker_id: "a-2",
    bowler_id: delivery.bowler_id,
    dismissed_player_id: null,
    dismissal_type: null,
    fielder_id: null,
    batters_crossed: 0,
  }],
};

void innings;
