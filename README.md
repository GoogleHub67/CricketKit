# CricketKit

An offline-first, multi-language cricket scoring toolkit and desktop match scorer. The primary implementation languages are **Python** and **Scala**, with supporting **Rust**, **SQL**, and a small **TypeScript** contracts layer.

## v1.10.0: Native desktop scorer

CricketKit now has a native desktop interface written in Scala. The UI uses Java Swing from the JDK and delegates all match operations to the Python application service over a local JSON-lines process. It does not need JavaFX, a browser, Node.js, or a JavaScript runtime.

### Scala desktop features
- Create matches with two teams, 11-player squads, format, toss and optional venue.
- T10, T20, ODI and Test match formats.
- Select batting/bowling teams, opening batters, opening bowler and over limit.
- Record 0, 1, 2, 3, 4 and 6 with quick-scoring buttons.
- Record wides, no-balls, byes and leg-byes.
- Record supported dismissals, attribute fielders for catches/stumpings, and select replacement batters.
- Run-out entry records completed runs, crossing at the instant the wicket is broken, fielder contact, and the No-ball wicketkeeper exception. Law 38.3 non-striker run-outs can be recorded separately and do not count as a ball in the over.
- Obstructing-the-field entry distinguishes whether a catch was prevented and records the fielding captain's choice of end for the not-out batter.
- Change the bowler between overs, rotate strike, track overs, undo the last delivery, close innings and enter match results, including Test follow-on decisions.
- Enforce the limited-overs maximum allocation per bowler (one-fifth of the innings, rounded up) and prevent consecutive overs by the same bowler. Test matches have no per-bowler over cap.
- View complete bowling figures: overs, maidens, runs conceded, wickets, wides, no-balls and economy, alongside batting figures and over-by-over summaries.
- Open **Fielding**, **Fall of wickets**, **Player of the match**, **Bowling spells**, **Innings comparison** and **Chase progress** tabs. Fielding figures aggregate attributed catches, stumpings and run-outs across the match; the fall-of-wicket view shows wicket number, team score, dismissed batter and over; the player-of-the-match tab provides a transparent shortlist scored from batting runs, bowler-credited wickets and attributed fielding dismissals. The shortlist is an aid, not an official award decision.
- Browse and resume matches from the same SQLite database used by the Python/Tkinter frontend. Match sessions, undo state and analytics are hydrated from the Python service.

### Run the Scala desktop app

Install **JDK 17 or newer**, **Scala CLI**, and **Python 3.11** first. The Scala UI uses the Python engine, so the Python package must be importable from the repository checkout. On Windows, the recommended way to start CricketKit is the included launcher. Open Command Prompt in the repository directory and run:

```cmd
run-cricketkit.cmd
```

The launcher automatically switches to the repository directory and starts the Scala desktop app. You do not need to type the Scala CLI command manually.

You can also launch the app directly from the repository root with:

```cmd
scala-cli run scala --main-class cricketkit.CricketKitApp
```

The Scala and Python desktop apps both use `%USERPROFILE%\\.cricketkit\\cricketkit.db` on Windows (or `~/.cricketkit/cricketkit.db` on Linux/macOS). Session snapshots, match metadata, innings and deliveries are persisted in the same versioned SQLite database. Either frontend can reopen a saved match. The service is local and does not open a network port.

### Run the Python desktop scorer

The earlier Python/Tkinter scorer remains available:

```cmd
py -3.11 -m cricketkit.app
```

The Python scorer uses the same SQLite database as the Scala frontend. Match history now includes a **Resume selected match** action. Both applications persist restart-safe session snapshots, including active batter positions, innings configuration and undo state. The repository uses versioned SQLite migrations (`PRAGMA user_version` plus a `schema_migrations` history table), adopts existing unversioned databases, and rejects databases created by a newer incompatible CricketKit build. SQLite writes use WAL mode, a bounded busy timeout and `BEGIN IMMEDIATE` transactions.

## Downloadable desktop builds

The **Build all bins** GitHub Actions workflow builds both desktop applications for Windows, Linux and macOS:

| Application | Windows | Linux | macOS |
|---|---|---|---|
| Scala desktop scorer | MSI installer + portable ZIP | DEB + RPM installers + TAR.GZ | DMG + ZIP |
| Python/Tkinter scorer | ZIP containing the executable | TAR.GZ containing the executable | ZIP containing the app bundle |

The Scala packages include a Java runtime. The Python packages bundle the Python runtime and application dependencies. **The Scala distributables do not yet bundle the Python scoring sidecar**, so those packages still require a compatible Python 3.11 installation and the CricketKit Python package. A fully self-contained Scala release package remains release-hardening work.

To publish a GitHub Release, push a version tag such as `v1.10.0`. The workflow builds on each target operating system and attaches the resulting packages to that release. You can also run **Build all bins** manually from the Actions tab; manual runs upload downloadable workflow artifacts without publishing a GitHub Release.

These initial packages are unsigned. Windows or macOS may display their normal security warnings when launching software downloaded from the internet. Platform signing and macOS notarization remain future release-hardening work.

## Tests

Python:

```cmd
py -3.11 -m pytest
```

Scala (the Swing UI automation suite uses a virtual display in CI):

```cmd
cd scala
scala-cli compile .
scala-cli test .
```

Rust:

```cmd
cd rust
cargo test
```

TypeScript contracts (requires Node.js/npm for type-checking only):

```cmd
npx --yes --package typescript tsc --noEmit -p typescript/tsconfig.json
```

## Language focus

| Language | Development emphasis | Role |
|---|---:|---|
| Python | 40–45% | Core library, application services, persistence and analysis |
| Scala | 30–35% | Typed cricket domain, scoring and native desktop interface |
| Rust | 10% | Performance-focused scoring components |
| SQL | 8–10% | Relational persistence and queries |
| TypeScript | 2–6% | Strict compile-time interface contracts |

## Architecture

- `cricketkit/`: Python domain, scoring, persistence, application services and Tkinter interface.
- `scala/`: Scala domain, scoring, statistics and native Swing desktop interface.
- `rust/`: Rust scoring primitives and tests.
- `sql/schema.sql`: normalized SQLite schema, also packaged as `cricketkit/schema.sql`.
- `typescript/`: strict compile-time contracts for match and scoring data.
- `tests/`: Python backend and application-service tests.

The Python application service and versioned SQLite repository are the single authoritative scoring engine. The Scala Swing frontend sends match setup, innings, delivery, dismissal, replacement, undo and close commands through the offline JSON-lines bridge. It renders scorecards and analytics from service snapshots and has no independent scoring model or match-history file. Python and Scala share `~/.cricketkit/cricketkit.db` (Windows: `%USERPROFILE%\\.cricketkit\\cricketkit.db`), and both frontends can resume persisted sessions.

The SQLite schema includes durable session snapshots plus innings configuration and active batter positions. Older Python-created matches without a session snapshot can be reconstructed from their relational delivery records. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for protocol details and remaining release-packaging work.

See [ROADMAP.md](ROADMAP.md) for implementation status and remaining work.
