# CricketKit Roadmap

**Current version:** 1.2.0  
**Status:** Python player-aware scoring and scorecard foundation implemented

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

## v1.2.0 - Player-aware scoring

- [x] Add player identity model.
- [x] Add dismissal types and bowler-wicket attribution rules.
- [x] Track striker and non-striker and rotate strike on odd runs and over completion.
- [x] Derive batting and bowling scorecard rows from recorded deliveries.
- [x] Add tests for player identity, rotation, dismissals, and scorecards.
- [ ] Validate full cricket-law edge cases, including run-outs, retired batters, and unusual extras combinations.
- [ ] Add complete over model and innings-level replacement batter workflow.

## Planned capabilities

### Match model
- Teams, officials, venues, match formats, and match results.
- Complete player line-ups and substitutions.

### Statistics
- Batting averages, boundaries, strike rates, and dismissals.
- Bowling averages, maidens, economy, and wicket breakdowns.
- Fielding: catches, stumpings, run-outs, and dismissals.
- Team and match summaries.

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
