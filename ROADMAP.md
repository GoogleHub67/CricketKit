# CricketKit Roadmap

**Current version:** 1.9.9  
**Status:** Core backend foundation complete across Python, Scala, Rust, and SQLite; interactive UI is not yet started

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

## v1.3.0 - Overs and batter replacements

- [x] Add a dedicated over model with legal-ball, run, and wicket totals.
- [x] Track over history within an innings and start a new over after six legal balls.
- [x] Keep one bowler assigned to an over when bowler IDs are supplied.
- [x] Allow a replacement batter to fill a vacant striker or non-striker position.
- [x] Add tests for over completion, bowler consistency, and batter replacement.

## v1.4.0 - Delivery and dismissal validation

- [x] Validate dismissal eligibility on wides and no-balls.
- [x] Keep timed-out and retired-out dismissals out of delivery events.
- [x] Require fielder attribution for caught and stumped dismissals.
- [x] Validate mutually exclusive byes/leg-byes and batter-run combinations.
- [x] Require non-negative integer batter runs and extras.

## v1.5.0 - Batter retirement lifecycle

- [x] Record retired-hurt batters without adding a wicket.
- [x] Allow retired-hurt batters to return to a vacant batting position.
- [x] Count retired-out batters as wickets and prevent their return.
- [x] Require both batting positions to be occupied before another player-aware delivery.
- [x] Add tests for retirement, return eligibility, and vacant positions.

## v1.6.0 - Run-out crossing and strike management

- [x] Add explicit `batters_crossed` metadata for run-out deliveries.
- [x] Reject crossing metadata on non-run-out deliveries.
- [x] Update surviving batter position after crossing, completed runs, and over completion.
- [x] Add tests for crossing, non-crossing, and odd completed runs.
- [ ] Validate the full range of run-out timing and completed-run edge cases against the Laws of Cricket.

## v1.7.0 - Match domain models and build configuration

- [x] Add Python and Scala player identity models.
- [x] Add Python and Scala team models with player membership.
- [x] Add match formats for Test, ODI, T20, and T10 cricket.
- [x] Expose scheduled over limits for limited-overs formats.
- [x] Add toss winner and innings decision models.
- [x] Add match lifecycle statuses and immutable match metadata.
- [x] Validate team identity, duplicate players, and toss winner membership.
- [x] Add Python and Scala match-model tests.
- [x] Configure Scala CLI with a pinned Scala version and an explicit MUnit test dependency.
- [x] Keep the SBT Scala version and MUnit dependency aligned with Scala CLI.

## v1.8.0 - Match officials

- [x] Add immutable Python and Scala match-officials models.
- [x] Support two on-field umpires, a third umpire, a reserve umpire, and a match referee.
- [x] Allow roles to remain unassigned.
- [x] Reject blank names for assigned official roles.
- [x] Attach optional officials to match metadata.
- [x] Add Python and Scala tests for official assignment and validation.

## Next backend capabilities

### Match operations
- Substitutions and playing-condition configuration.
- Test follow-on and declaration edge cases beyond the current session lifecycle.
- Match abandonment, interruptions, revised targets, and super-over workflows.

### Bowling and statistics
- Validate consecutive-over restrictions and innings bowling limits.
- Add maiden-over calculation and full bowling figures.
- Add batting averages, fielding figures, partnerships, and fall-of-wicket analytics.
- Add team and match summaries.

### Engineering
- Complete Laws of Cricket validation, especially run-out timing and completed-run edge cases.
- Add repository migration/versioning and concurrency tests.
- Add cross-language golden test vectors to guarantee Python, Scala, and Rust parity.
## Scope boundaries

- No external API is required for the initial release.
- No JavaScript or Node.js runtime.
- TypeScript is optional and deliberately minimal.
- HTML is limited to documentation if needed.


## v1.9.9 - Backend completion milestone

- [x] Add structured venue models in Python and Scala.
- [x] Add validated playing-XI models with captain and wicketkeeper membership.
- [x] Add match outcomes for wins, ties, draws, and no-results, including validated winning margins.
- [x] Validate match completion state and winning-team membership.
- [x] Add Python and Scala match-session orchestration for innings transitions, delivery recording, follow-ons, and match completion.
- [x] Expand Scala with delivery, extras, dismissal, and innings-total models.
- [x] Expand Rust with validated delivery primitives, dismissal attribution, extras, and innings aggregation.
- [x] Expand SQLite into a normalized match, roster, line-up, officials, result, innings, and delivery store.
- [x] Add a Python SQLite repository for match and innings persistence.
- [x] Add Python domain, session, and persistence tests.
- [x] Add Scala backend and statistics test suites.
- [x] Add Rust scoring backend tests.
- [x] Align Python and Rust package versions to 1.9.9.
- [x] Document backend setup and test commands.

## Interactive application phase (after v1.9.9)

- [ ] Build the interactive match scorer on top of the completed backend.
- [ ] Add player/team setup and line-up selection screens.
- [ ] Add live scoreboard, ball-entry controls, innings switching, and result presentation.
- [ ] Add application-level integration tests for complete match workflows.
- [ ] Select and implement a UI technology without introducing a JavaScript or Node.js runtime.

## Remaining backend hardening

- [ ] Complete a Laws of Cricket audit for run-out timing, crossing, completed runs, and unusual dismissal cases.
- [ ] Add bowling restrictions, over allocation, maiden-over calculation, and full bowling figures.
- [ ] Add complete batting, bowling, fielding, partnership, and fall-of-wicket analytics.
- [ ] Add repository migration/versioning and concurrency tests.
- [ ] Add cross-language golden test vectors to guarantee Python, Scala, and Rust parity.
