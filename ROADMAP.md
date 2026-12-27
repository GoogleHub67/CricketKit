# CricketKit Roadmap

**Current version:** 1.10.0  
**Status:** First interactive desktop scorer implemented with Tkinter, Python match services, and SQLite persistence. The initial UI milestone covers match setup, innings setup, live delivery entry, dismissal/replacement handling, and durable ball-by-ball snapshots.

## Completed releases

### v1.9.9 - Backend foundation
- [x] Python match domain, session lifecycle, scoring, scorecards, statistics, and SQLite repository.
- [x] Scala match domain, session lifecycle, scoring primitives, and statistics.
- [x] Rust delivery validation and innings aggregation.
- [x] Normalized SQLite schema and backend test suites across Python, Scala, and Rust.

### v1.10.0 - Interactive desktop scorer
- [x] Add an offline-first desktop application using Python's built-in Tkinter UI toolkit.
- [x] Add match setup for two teams, 22-player squads, format, venue, and toss.
- [x] Validate and construct playing XIs from the setup screen.
- [x] Add innings setup with batting team, opening batters, opening bowler, and over limit.
- [x] Add live scoring controls for batter runs, wides, no-balls, byes, and leg-byes.
- [x] Add delivery dismissal selection and replacement-batter handling.
- [x] Add one-click run controls, selectable bowlers, and last-delivery undo with persisted rollback.
- [x] Add batting/bowling scorecards, economy/strike-rate data, and over summaries.
- [x] Persist match metadata and ball-by-ball innings snapshots in SQLite.
- [x] Add application-service tests for setup, validation, scoring persistence, and batter replacement.
- [x] Add persistent match-history browsing. Reopening an in-progress match is still planned.
- [x] Add innings transitions and an innings-summary screen; final-result entry remains planned.
- [x] Add a small TypeScript contract layer for match summaries, playing XIs, delivery inputs, and innings snapshots.
- [x] Add strict TypeScript compile-time checks to continuous integration.
- [x] Add batting and bowling scorecard panels with over-by-over summaries.
- [ ] Add full UI automation tests and packaged Windows builds.

## Remaining backend hardening
- [ ] Complete a Laws of Cricket audit for run-out timing, crossing, completed runs, and unusual dismissal cases.
- [ ] Add bowling restrictions, over allocation, maiden-over calculation, and full bowling figures.
- [ ] Add complete batting, bowling, fielding, partnership, and fall-of-wicket analytics.
- [ ] Add repository migration/versioning and concurrency tests.
- [ ] Add cross-language golden test vectors to guarantee Python, Scala, and Rust parity.

## Scope and architecture
- Offline-first; no external API required for scoring.
- Python is the primary application and scoring integration layer.
- Scala and Rust remain supporting cricket-engine components.
- Tkinter is the initial native desktop UI; TypeScript provides a small, strict interoperability contract layer and may support future interface components.
- No JavaScript or Node.js runtime is required to run the desktop scorer; Node.js is only needed when type-checking the optional TypeScript contracts.
