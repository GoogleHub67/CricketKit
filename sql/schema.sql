-- CricketKit v1.9.9 relational backend (SQLite).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS venues (
    venue_id TEXT PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    city TEXT NOT NULL CHECK (length(trim(city)) > 0),
    country TEXT NOT NULL CHECK (length(trim(country)) > 0)
);

CREATE TABLE IF NOT EXISTS teams (
    team_id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) > 0)
);

CREATE TABLE IF NOT EXISTS players (
    player_id TEXT PRIMARY KEY,
    team_id TEXT NOT NULL REFERENCES teams(team_id) ON DELETE CASCADE,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    UNIQUE (team_id, player_id)
);

CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY,
    format TEXT NOT NULL CHECK (format IN ('test', 'odi', 't20', 't10')),
    venue_id TEXT REFERENCES venues(venue_id),
    venue_name TEXT,
    scheduled_date TEXT,
    status TEXT NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('scheduled', 'in_progress', 'completed', 'abandoned')),
    toss_winner_team_id TEXT REFERENCES teams(team_id),
    toss_decision TEXT CHECK (toss_decision IN ('bat', 'bowl')),
    CHECK ((toss_winner_team_id IS NULL) = (toss_decision IS NULL))
);

CREATE TABLE IF NOT EXISTS match_teams (
    match_id TEXT NOT NULL REFERENCES matches(match_id) ON DELETE CASCADE,
    team_id TEXT NOT NULL REFERENCES teams(team_id),
    team_order INTEGER NOT NULL CHECK (team_order IN (1, 2)),
    PRIMARY KEY (match_id, team_id),
    UNIQUE (match_id, team_order)
);

CREATE TABLE IF NOT EXISTS match_officials (
    match_id TEXT PRIMARY KEY REFERENCES matches(match_id) ON DELETE CASCADE,
    on_field_umpire_1 TEXT,
    on_field_umpire_2 TEXT,
    third_umpire TEXT,
    reserve_umpire TEXT,
    match_referee TEXT
);

CREATE TABLE IF NOT EXISTS playing_xi (
    match_id TEXT NOT NULL,
    team_id TEXT NOT NULL,
    player_id TEXT NOT NULL,
    batting_order INTEGER NOT NULL CHECK (batting_order BETWEEN 1 AND 11),
    is_captain INTEGER NOT NULL DEFAULT 0 CHECK (is_captain IN (0, 1)),
    is_wicketkeeper INTEGER NOT NULL DEFAULT 0 CHECK (is_wicketkeeper IN (0, 1)),
    PRIMARY KEY (match_id, team_id, player_id),
    UNIQUE (match_id, team_id, batting_order),
    FOREIGN KEY (match_id, team_id) REFERENCES match_teams(match_id, team_id) ON DELETE CASCADE,
    FOREIGN KEY (team_id, player_id) REFERENCES players(team_id, player_id)
);

CREATE TABLE IF NOT EXISTS match_results (
    match_id TEXT PRIMARY KEY REFERENCES matches(match_id) ON DELETE CASCADE,
    result_type TEXT NOT NULL CHECK (result_type IN ('win', 'tie', 'draw', 'no_result')),
    winner_team_id TEXT REFERENCES teams(team_id),
    margin_runs INTEGER NOT NULL DEFAULT 0 CHECK (margin_runs >= 0),
    margin_wickets INTEGER NOT NULL DEFAULT 0 CHECK (margin_wickets >= 0),
    description TEXT,
    CHECK (NOT (margin_runs > 0 AND margin_wickets > 0)),
    CHECK (
        (result_type = 'win' AND winner_team_id IS NOT NULL
            AND ((margin_runs > 0 AND margin_wickets = 0) OR (margin_wickets > 0 AND margin_runs = 0)))
        OR
        (result_type <> 'win' AND winner_team_id IS NULL AND margin_runs = 0 AND margin_wickets = 0)
    )
);

CREATE TABLE IF NOT EXISTS innings (
    innings_id INTEGER PRIMARY KEY,
    match_id TEXT NOT NULL REFERENCES matches(match_id) ON DELETE CASCADE,
    batting_team_id TEXT NOT NULL REFERENCES teams(team_id),
    innings_number INTEGER NOT NULL CHECK (innings_number BETWEEN 1 AND 4),
    total_runs INTEGER NOT NULL DEFAULT 0 CHECK (total_runs >= 0),
    wickets INTEGER NOT NULL DEFAULT 0 CHECK (wickets BETWEEN 0 AND 10),
    legal_balls INTEGER NOT NULL DEFAULT 0 CHECK (legal_balls >= 0),
    is_closed INTEGER NOT NULL DEFAULT 0 CHECK (is_closed IN (0, 1)),
    UNIQUE (match_id, innings_number)
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id INTEGER PRIMARY KEY,
    innings_id INTEGER NOT NULL REFERENCES innings(innings_id) ON DELETE CASCADE,
    sequence_number INTEGER NOT NULL CHECK (sequence_number > 0),
    over_number INTEGER NOT NULL CHECK (over_number > 0),
    batter_runs INTEGER NOT NULL DEFAULT 0 CHECK (batter_runs >= 0),
    wicket INTEGER NOT NULL DEFAULT 0 CHECK (wicket IN (0, 1)),
    wides INTEGER NOT NULL DEFAULT 0 CHECK (wides >= 0),
    no_balls INTEGER NOT NULL DEFAULT 0 CHECK (no_balls >= 0),
    byes INTEGER NOT NULL DEFAULT 0 CHECK (byes >= 0),
    leg_byes INTEGER NOT NULL DEFAULT 0 CHECK (leg_byes >= 0),
    penalty_runs INTEGER NOT NULL DEFAULT 0 CHECK (penalty_runs >= 0),
    striker_id TEXT REFERENCES players(player_id),
    non_striker_id TEXT REFERENCES players(player_id),
    bowler_id TEXT REFERENCES players(player_id),
    dismissed_player_id TEXT REFERENCES players(player_id),
    dismissal_type TEXT CHECK (dismissal_type IN (
        'bowled', 'caught', 'lbw', 'run_out', 'stumped', 'hit_wicket',
        'hit_ball_twice', 'obstructing_field'
    )),
    fielder_id TEXT REFERENCES players(player_id),
    batters_crossed INTEGER NOT NULL DEFAULT 0 CHECK (batters_crossed IN (0, 1)),
    UNIQUE (innings_id, sequence_number),
    CHECK (NOT (wides > 0 AND (no_balls > 0 OR byes > 0 OR leg_byes > 0))),
    CHECK (NOT (byes > 0 AND leg_byes > 0)),
    CHECK (batters_crossed = 0 OR dismissal_type = 'run_out'),
    CHECK (striker_id IS NULL OR non_striker_id IS NULL OR striker_id <> non_striker_id),
    CHECK ((byes = 0 AND leg_byes = 0) OR batter_runs = 0),
    CHECK (dismissal_type NOT IN ('caught', 'stumped') OR fielder_id IS NOT NULL),
    CHECK (fielder_id IS NULL OR dismissed_player_id IS NULL OR fielder_id <> dismissed_player_id),
    CHECK (dismissal_type IS NULL OR (dismissed_player_id IS NOT NULL AND wicket = 1)),
    CHECK (wides = 0 OR dismissal_type IS NULL OR dismissal_type IN ('run_out', 'stumped', 'obstructing_field', 'hit_ball_twice')),
    CHECK (no_balls = 0 OR dismissal_type IS NULL OR dismissal_type IN ('run_out', 'obstructing_field', 'hit_ball_twice'))
);

CREATE INDEX IF NOT EXISTS idx_matches_status_date ON matches(status, scheduled_date);
CREATE INDEX IF NOT EXISTS idx_innings_match ON innings(match_id, innings_number);
CREATE INDEX IF NOT EXISTS idx_deliveries_innings_sequence ON deliveries(innings_id, sequence_number);
CREATE INDEX IF NOT EXISTS idx_players_team ON players(team_id);

CREATE TRIGGER IF NOT EXISTS validate_toss_winner_after_teams
AFTER INSERT ON match_teams
WHEN (SELECT COUNT(*) FROM match_teams WHERE match_id = NEW.match_id) = 2
BEGIN
    SELECT CASE
        WHEN (SELECT toss_winner_team_id FROM matches WHERE match_id = NEW.match_id) IS NOT NULL
         AND NOT EXISTS (
            SELECT 1 FROM match_teams
            WHERE match_id = NEW.match_id
              AND team_id = (SELECT toss_winner_team_id FROM matches WHERE match_id = NEW.match_id)
         )
        THEN RAISE(ABORT, 'toss winner must be a match team')
    END;
END;

CREATE TRIGGER IF NOT EXISTS validate_result_winner
BEFORE INSERT ON match_results
WHEN NEW.winner_team_id IS NOT NULL
BEGIN
    SELECT CASE
        WHEN NOT EXISTS (
            SELECT 1 FROM match_teams
            WHERE match_id = NEW.match_id AND team_id = NEW.winner_team_id
        )
        THEN RAISE(ABORT, 'winning team must belong to the match')
    END;
END;

CREATE TRIGGER IF NOT EXISTS validate_innings_batting_team
BEFORE INSERT ON innings
BEGIN
    SELECT CASE
        WHEN NOT EXISTS (
            SELECT 1 FROM match_teams
            WHERE match_id = NEW.match_id AND team_id = NEW.batting_team_id
        )
        THEN RAISE(ABORT, 'batting team must belong to the match')
    END;
END;

CREATE TRIGGER IF NOT EXISTS validate_delivery_participants
BEFORE INSERT ON deliveries
BEGIN
    SELECT CASE
        WHEN NEW.striker_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM innings i JOIN players p ON p.player_id = NEW.striker_id
            WHERE i.innings_id = NEW.innings_id AND p.team_id = i.batting_team_id
        )
        THEN RAISE(ABORT, 'striker must belong to the batting team')
    END;
    SELECT CASE
        WHEN NEW.non_striker_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM innings i JOIN players p ON p.player_id = NEW.non_striker_id
            WHERE i.innings_id = NEW.innings_id AND p.team_id = i.batting_team_id
        )
        THEN RAISE(ABORT, 'non-striker must belong to the batting team')
    END;
    SELECT CASE
        WHEN NEW.dismissed_player_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM innings i JOIN players p ON p.player_id = NEW.dismissed_player_id
            WHERE i.innings_id = NEW.innings_id AND p.team_id = i.batting_team_id
        )
        THEN RAISE(ABORT, 'dismissed player must belong to the batting team')
    END;
    SELECT CASE
        WHEN NEW.bowler_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM innings i
            JOIN match_teams mt ON mt.match_id = i.match_id AND mt.team_id <> i.batting_team_id
            JOIN players p ON p.player_id = NEW.bowler_id AND p.team_id = mt.team_id
            WHERE i.innings_id = NEW.innings_id
        )
        THEN RAISE(ABORT, 'bowler must belong to the fielding team')
    END;
    SELECT CASE
        WHEN NEW.fielder_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM innings i
            JOIN match_teams mt ON mt.match_id = i.match_id AND mt.team_id <> i.batting_team_id
            JOIN players p ON p.player_id = NEW.fielder_id AND p.team_id = mt.team_id
            WHERE i.innings_id = NEW.innings_id
        )
        THEN RAISE(ABORT, 'fielder must belong to the fielding team')
    END;
END;
