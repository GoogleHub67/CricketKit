# CricketKit Roadmap

**Current version:** 1.1.0  
**Status:** Python ball-by-ball scoring foundation implemented

## v1.0.0 - Foundation

- [x] Establish project identity, language priorities, and repository structure.
- [x] Add initial documentation and development configuration.
- [x] Add initial Python and Scala statistics calculations.
- [x] Add Rust run-rate component scaffold.
- [x] Add SQLite-compatible match data schema.

## v1.1.0 - Python scoring foundation

- [x] Add validated delivery and extras models.
- [x] Distinguish legal deliveries from wides and no-balls.
- [x] Add innings aggregation for runs, wickets, legal balls, and overs.
- [x] Add configurable over and wicket limits.
- [x] Add scoring-engine unit tests.
- [ ] Add batter/bowler identity and strike rotation.
- [ ] Add dismissal types and bowler-wicket attribution.
- [ ] Add a complete over model and scorecard generation.

## Planned capabilities

### Match model
- Players, teams, officials, venues, innings, and deliveries.
- Match formats and configurable rules.
- Innings state and result representation.

### Statistics
- Batting: runs, balls faced, boundaries, strike rate, and dismissals.
- Bowling: overs, maidens, runs conceded, wickets, economy, and averages.
- Fielding: catches, stumpings, run-outs, and dismissals.
- Team and match summaries.

### Scoring
- Legal and illegal deliveries.
- Byes, leg-byes, wides, no-balls, and penalty runs.
- Over progression and innings completion.
- Validated scorecards.

### Engineering
- Offline-first operation.
- Deterministic calculations and comprehensive tests.
- Python and Scala as the primary implementations.
- Rust for selected performance-sensitive components.
- SQL for persistence and analytical queries.

## Scope boundaries

- No external API is required for the initial release.
- No JavaScript or Node.js runtime.
- TypeScript is optional and deliberately minimal.
- HTML is limited to documentation if needed.
