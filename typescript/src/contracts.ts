/**
 * Type-only contracts for future CricketKit interface integrations.
 *
 * These shapes mirror the Python application service and SQLite records.
 * They intentionally contain no runtime code or JavaScript dependencies.
 */

export type MatchFormat = "test" | "odi" | "t20" | "t10";
export type TossDecision = "bat" | "bowl";
export type MatchStatus = "scheduled" | "in_progress" | "completed" | "abandoned";
export type DismissalType =
  | "bowled"
  | "caught"
  | "lbw"
  | "run_out"
  | "stumped"
  | "hit_wicket"
  | "hit_ball_twice"
  | "obstructing_field"
  | "timed_out"
  | "retired_out";

export interface PlayerSummary {
  player_id: string;
  name: string;
}

export interface TeamSummary {
  team_id: string;
  name: string;
  players: PlayerSummary[];
}

export interface PlayingXIRecord {
  match_id: string;
  team_id: string;
  player_id: string;
  batting_order: number;
  is_captain: 0 | 1;
  is_wicketkeeper: 0 | 1;
}

export interface MatchResultRecord {
  result_type: "win" | "tie" | "draw" | "no_result";
  winner_team_id: string | null;
  margin_runs: number;
  margin_wickets: number;
  description: string | null;
}

export interface MatchSummary {
  match_id: string;
  format: MatchFormat;
  venue_name: string | null;
  scheduled_date: string | null;
  status: MatchStatus;
  toss_winner_team_id: string | null;
  toss_decision: TossDecision | null;
  teams: TeamSummary[];
  lineups: PlayingXIRecord[];
  result: MatchResultRecord | null;
}

export interface DeliveryInput {
  batter_runs?: number;
  wides?: number;
  no_balls?: number;
  byes?: number;
  leg_byes?: number;
  penalty_runs?: number;
  bowler_id: string;
  dismissal_type?: Exclude<DismissalType, "timed_out" | "retired_out">;
  dismissed_player_id?: string;
  fielder_id?: string;
}

export interface DeliveryRecord {
  sequence_number: number;
  over_number: number;
  batter_runs: number;
  wicket: 0 | 1;
  wides: number;
  no_balls: number;
  byes: number;
  leg_byes: number;
  penalty_runs: number;
  striker_id: string | null;
  non_striker_id: string | null;
  bowler_id: string | null;
  dismissed_player_id: string | null;
  dismissal_type: DismissalType | null;
  fielder_id: string | null;
  batters_crossed: 0 | 1;
}

export interface InningsSnapshot {
  innings_id: number;
  match_id: string;
  batting_team_id: string;
  innings_number: number;
  total_runs: number;
  wickets: number;
  legal_balls: number;
  is_closed: 0 | 1;
  deliveries: DeliveryRecord[];
}
