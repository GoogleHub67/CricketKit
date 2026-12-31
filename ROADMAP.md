# CricketKit Roadmap

**Current version:** 1.10.0  
**Status:** Native Scala desktop scoring interface added using JDK Swing. The Python/Tkinter scorer remains available and continues to use the Python application services and SQLite store.

## Completed releases

### v1.9.9 - Backend foundation
- [x] Python match domain, session lifecycle, scoring, scorecards, statistics and SQLite repository.
- [x] Scala match domain, session lifecycle, scoring primitives and statistics.
- [x] Rust delivery validation and innings aggregation.
- [x] Normalized SQLite schema and backend test suites across Python, Scala and Rust.

### v1.10.0 - Interactive desktop scorer
- [x] Add an offline-first Python/Tkinter scorer with match setup and SQLite persistence.
- [x] Add a native Scala desktop frontend using Java Swing from the JDK.
- [x] Add match setup for two teams, 22-player squads, format, venue and toss.
- [x] Add innings setup with batting team, opening batters, opening bowler and over limit.
- [x] Add quick scoring for 0, 1, 2, 3, 4 and 6.
- [x] Add wides, no-balls, byes and leg-byes.
- [x] Add supported dismissal selection, fielder attribution for catches/stumpings and replacement-batter selection.
- [x] Add bowler selection, strike rotation and last-delivery undo in the Scala UI.
- [x] Add batting/bowling scorecard views and over-by-over summaries.
- [x] Add shared SQLite match history and resume support to the Scala Swing UI.
- [x] Retain Python SQLite persistence, match history and application-service tests.
- [x] Keep TypeScript as a small strict compile-time contract layer, without a JavaScript runtime requirement for either desktop app.
- [x] Add a Windows CMD launcher for the Scala desktop app.
- [x] Add a cross-platform GitHub Actions packaging workflow for the Scala and Python desktop apps.
- [x] Bundle the Python 3.11 scoring service/runtime and dependencies as a platform-native PyInstaller sidecar in Scala MSI, DEB, RPM, DMG and portable archive artifacts; resolve and launch the sidecar automatically from the packaged application.
- [ ] Validate Windows, Linux and macOS release artifacts through successful CI runs.
- [ ] Add Windows code signing and macOS signing/notarization for distributable releases.
- [x] Add restart-safe in-progress match reopening through Python session snapshots and SQLite reconstruction.
- [x] Restore match-result entry and Test follow-on workflow through Python service commands.
- [x] Wire all active Scala Swing scoring screens to the offline Python JSON-lines service; persist/reconstruct sessions in shared SQLite; hydrate scorecards and analytics from Python snapshots; remove Scala-owned scoring and history persistence. Python/Tkinter can also resume Scala-created sessions.
- [x] Add automated Swing UI interaction smoke tests and run them under Xvfb in CI.

## Remaining backend hardening
- [x] Audit run-out timing, crossing, completed runs and unusual dismissal cases against the MCC 2026 Laws; document findings in `docs/LAWS_AUDIT_RUN_OUT.md`.
- [x] Implement shared Python/Scala run-out event data with completed-run totals, crossing-at-dismissal, fielder-contact eligibility, the No-ball wicketkeeper exception, and a separate Law 38.3 pre-delivery non-striker event. Both desktop scorers expose the main adjudication prompts.
- [x] Explicitly limit both desktop scorers to matches without runners; runner-specific Law 25.6 scoring and dismissal adjudication are not supported.
- [x] Enforce striker-only dismissal eligibility and Law-specific scoring for Obstructing the field, including the catch-prevented run-disallowance and fielding-captain end choice.
- [x] Add a Scala bowling-figures calculator for legal balls, runs conceded, bowler-attributed wickets and completed maiden overs, with unit tests.
- [x] Enforce limited-overs bowler allocations (one-fifth of the innings, rounded up), prevent consecutive overs by the same bowler, and show complete bowling figures (overs, maidens, runs, wickets, wides, no-balls and economy) in both desktop scorecards. Test matches retain no per-bowler over cap.
- [x] Add Python partnership and fall-of-wicket analytics with unit tests.
- [x] Add Python fielding figures for catches, stumpings and run-outs, with tests for unattributed dismissals.
- [x] Add Python over-by-over analytics for runs, wickets, legal balls, batter runs, extras, boundaries, dot balls and run rate.
- [x] Add limited-overs chase progress calculations for runs required, balls remaining, current/required run rates and completion state.
- [x] Add per-batter batting figures and per-bowler innings figures, including strike rate, economy, boundaries and bowler-credited wickets, with unit tests.
- [x] Integrate partnership and bowling-spell summaries into both desktop scorecard views.
- [x] Integrate match-wide fielding figures, fall-of-wicket timelines and an explainable player-of-the-match shortlist into the Scala desktop workflow.
- [x] Add bowling spell analysis, innings comparison and an explainable player-of-the-match shortlist with unit tests.
- [x] Add versioned SQLite schema initialization with migration history, legacy-database adoption and newer-schema protection.
- [x] Serialize repository writes with SQLite WAL, busy timeout and immediate transactions; test concurrent match and innings snapshot saves.
- [x] Add shared CSV golden test vectors consumed by Python, Scala and Rust delivery tests; CI verifies matching totals, legal-ball counts and wickets.

## CricketKit Hub (feature/cricketkit-hub)

The Hub is a separate Flutter application under `hub/`; it does not replace or modify the existing Python/Scala scorer.

- [x] Create the separate Flutter application shell and three main destinations: Latest Highlights, Scoring Tools and Cricket Games.
- [x] Add CricketData API-key configuration using platform secure storage.
- [x] Fetch the documented CricketData countries list and current-match feed.
- [x] Add local follow/unfollow country selections and filter current matches by followed country names.
- [x] Add a graphical two-over batting arcade with shot selection, timing quality, runs, wickets and replay.
- [x] Add an offline local match mode against the computer with configurable team names, short match formats, batting choices, a simulated chase and ball-by-ball commentary.
- [x] Load CricketData country and match endpoints independently so one provider failure does not hide successful data from the other; retain endpoint-specific error messages.
- [x] Link users to the existing desktop scorer releases from the Scoring Tools destination.
- [x] Add an isolated Flutter build workflow for Windows, Linux, macOS and Android APK artifacts, plus unsigned iOS app-bundle validation.
- [ ] Validate Flutter analysis, widget tests and all five target builds in CI.
- [x] Add a searchable Cricket Centre using documented match, match-info, scorecard, series, series-info, player and player-info endpoints; include fixtures, scorecards, profiles and a derived results table clearly distinguished from official tournament standings.
- [x] Add locally persisted saved matches, followed-player lists and recently viewed match IDs. Background push notifications and account sync remain future work requiring backend and platform permission design.
- [x] Add a delivery-analysis worksheet with wagon-wheel, Manhattan runs-per-over and fall-of-wickets visualisations. It is intentionally separate from scorer sessions until a shared match-session model is implemented.
- [x] Integrate ESPNcricinfo's editorial RSS feed for article headlines, summaries, publication dates and publisher links; cache the feed locally and open full articles at the source.
- [x] Add a native Flutter mobile scoring screen with editable teams, batting-side selection, runs, wides, no-balls, byes, leg-byes, wickets, delivery history and undo/reset. Advanced Laws adjudication, player lineups, innings transitions and persistence remain future work.
- [x] Add match detail pages, common country/team aliases, offset-based match pagination, 10-minute match/country cache and 15-minute editorial-news cache with forced pull-to-refresh.
- [x] Add an offline Cricket Toolkit with cricket-notation run-rate and chase calculators, partnership-rate calculator, randomized JSON-backed cricket quiz, field-placement scenarios and a locally persisted followed-team shortlist.
- [x] Separate chase target, current score and remaining legal balls; validate numeric input and show explicit innings-complete states.
- [x] Add automatic debounced player search, selectable/copyable profile and scorecard details, visible provider-empty states, and locally stored recent match details.
- [x] Add local Men/Women/All and favourite-country preferences alongside followed-player watchlists; no account or cloud sync is required.
- [ ] Add iOS IPA packaging after Apple signing certificates, provisioning profiles and team configuration are available.
- [ ] Add optional account sync and push notifications only after privacy, consent and backend design are established.

## Scope and architecture
- Offline-first; no external API is required for scoring.
- Python is the authoritative application-service and SQLite persistence engine.
- Scala is the native desktop presentation layer and delegates scoring, persistence and analytics to Python through the local process bridge documented in `docs/ARCHITECTURE.md`.
- TypeScript provides a small, strict compile-time contract layer. No JavaScript or Node.js runtime is needed to run either desktop app.
