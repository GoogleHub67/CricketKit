# CricketKit

An offline-first, multi-language cricket scoring toolkit and desktop match scorer. The primary implementation languages are **Python** and **Scala**, with supporting **Rust**, **SQL**, and a small **TypeScript** contracts layer.

## v1.10.0: Native desktop scorer

CricketKit now has a native desktop interface written in Scala. The UI uses Java Swing from the JDK, so it does not need JavaFX, a browser, Node.js, or a JavaScript runtime.

### Scala desktop features
- Create matches with two teams, 11-player squads, format, toss and optional venue.
- T10, T20, ODI and Test match formats.
- Select batting/bowling teams, opening batters, opening bowler and over limit.
- Record 0, 1, 2, 3, 4 and 6 with quick-scoring buttons.
- Record wides, no-balls, byes and leg-byes.
- Record supported dismissals, attribute fielders for catches/stumpings, and select replacement batters.
- Run-out entry records completed runs, crossing at the instant the wicket is broken, fielder contact, and the No-ball wicketkeeper exception. Law 38.3 non-striker run-outs can be recorded separately and do not count as a ball in the over.
- Obstructing-the-field entry distinguishes whether a catch was prevented and records the fielding captain's choice of end for the not-out batter.
- Change the bowler only between overs, rotate strike, track overs and undo the last delivery.
- Enforce the limited-overs maximum allocation per bowler (one-fifth of the innings, rounded up) and prevent consecutive overs by the same bowler. Test matches have no per-bowler over cap.
- View complete bowling figures: overs, maidens, runs conceded, wickets, wides, no-balls and economy, alongside batting figures and over-by-over summaries.
- Open dedicated **Fielding**, **Fall of wickets** and **Player of the match** tabs. Fielding figures aggregate attributed catches, stumpings and run-outs across the match; the fall-of-wicket view shows wicket number, team score, dismissed batter and over; the player-of-the-match tab provides a transparent shortlist scored from batting runs, bowler-credited wickets and attributed fielding dismissals. The shortlist is an aid, not an official award decision.
- Save match summaries locally and browse recent match history.

### Run the Scala desktop app

Install **JDK 17 or newer** and **Scala CLI** first. On Windows, the recommended way to start CricketKit is the included launcher. Open Command Prompt in the repository directory and run:

```cmd
run-cricketkit.cmd
```

The launcher automatically switches to the repository directory and starts the Scala desktop app. You do not need to type the Scala CLI command manually.

You can also launch the app directly from the repository root with:

```cmd
scala-cli run scala --main-class cricketkit.CricketKitApp
```

The Scala desktop app stores its match-history summaries in `%USERPROFILE%\\.cricketkit\\scala-match-history.tsv`. It works offline.

### Run the Python desktop scorer

The earlier Python/Tkinter scorer remains available:

```cmd
py -3.11 -m cricketkit.app
```

The Python scorer uses SQLite at `%USERPROFILE%\\.cricketkit\\cricketkit.db` and retains its application-service persistence and history functionality. The repository uses versioned SQLite migrations (`PRAGMA user_version` plus a `schema_migrations` history table), adopts existing unversioned databases as the initial schema version, and rejects databases created by a newer incompatible CricketKit build. SQLite writes use WAL mode, a bounded busy timeout and `BEGIN IMMEDIATE` transactions to serialize competing repository updates.

## Downloadable desktop builds

The **Build all bins** GitHub Actions workflow builds both desktop applications for Windows, Linux and macOS:

| Application | Windows | Linux | macOS |
|---|---|---|---|
| Scala desktop scorer | MSI installer + portable ZIP | DEB + RPM installers + TAR.GZ | DMG + ZIP |
| Python/Tkinter scorer | ZIP containing the executable | TAR.GZ containing the executable | ZIP containing the app bundle |

The Scala packages include a Java runtime. The Python packages bundle the Python runtime and application dependencies. End users do not need to install Scala CLI or Python separately.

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

The Scala desktop frontend currently runs its own in-process scoring workflow and writes a separate lightweight match-history file. It does not yet call the Python application service or read/write the Python SQLite database. The Python and Scala scorers are therefore separate applications at this stage, not a shared live client/server stack.

The Python application service is the selected authoritative workflow engine. An offline JSON-lines service process (`python -m cricketkit.bridge`) and a Scala process client now exist, with Python protocol tests for match creation, scoring, undo and SQLite persistence. The Swing screens have not yet been routed through that client, so the Scala app remains a transitional standalone scorer for now. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for exact status and remaining acceptance criteria.

See [ROADMAP.md](ROADMAP.md) for implementation status and remaining work.
