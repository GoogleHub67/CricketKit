# CricketKit Roadmap

**Current version:** 1.0.0  
**Status:** Initial repository foundation

## v1.0.0 - Foundation

- [x] Establish project identity, language priorities, and repository structure.
- [x] Add initial documentation and development configuration.
- [ ] Implement core cricket domain models.
- [ ] Implement batting, bowling, and fielding statistics.
- [ ] Implement extras and innings calculations.
- [ ] Add overs, run-rate, and scorecard calculations.
- [ ] Add unit tests and sample match fixtures.
- [ ] Add Scala domain model and parity tests.
- [ ] Add Rust component scaffold.
- [ ] Add SQL schema for match data.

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
