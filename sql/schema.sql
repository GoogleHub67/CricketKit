-- CricketKit relational model foundation (SQLite-compatible).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS teams (
    team_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS players (
    player_id INTEGER PRIMARY KEY,
    team_id INTEGER REFERENCES teams(team_id),
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS matches (
    match_id INTEGER PRIMARY KEY,
    format TEXT NOT NULL,
    venue TEXT,
    start_date TEXT,
    status TEXT NOT NULL DEFAULT 'scheduled'
);

CREATE TABLE IF NOT EXISTS innings (
    innings_id INTEGER PRIMARY KEY,
    match_id INTEGER NOT NULL REFERENCES matches(match_id),
    batting_team_id INTEGER NOT NULL REFERENCES teams(team_id),
    innings_number INTEGER NOT NULL,
    UNIQUE (match_id, innings_number)
);
