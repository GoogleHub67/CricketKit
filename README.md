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

### Run the Scala desktop app from source

Install **JDK 17 or newer**, **Scala CLI**, and **Python 3.11** first. The Scala UI uses the Python engine, so the Python package must be importable from the repository checkout. On Windows, the recommended way to start CricketKit is the included launcher. Open Command Prompt in the repository directory and run:

```cmd
run-cricketkit.cmd
```

You can also launch the app directly from the repository root with:

```cmd
scala-cli run scala --main-class cricketkit.CricketKitApp
```

### Downloadable desktop builds

The **Build all bins** GitHub Actions workflow builds both desktop applications for Windows, Linux and macOS:

| Application | Windows | Linux | macOS |
|---|---|---|---|
| Scala desktop scorer | MSI installer + portable ZIP | DEB + RPM installers + TAR.GZ | DMG + ZIP |
| Python/Tkinter scorer | ZIP containing the executable | TAR.GZ containing the executable | ZIP containing the app bundle |

Scala desktop release artifacts now include a platform-native PyInstaller sidecar containing the Python 3.11 runtime, CricketKit scoring service and its Python dependencies. The Scala frontend automatically launches this bundled service, so downloaded Scala builds do not require a separately installed Python or repository checkout. The sidecar is stored inside the jpackage application image and is included in the MSI, DEB, RPM, DMG and portable archives. Source-checkout development continues to use an installed Python 3.11 interpreter.

The Scala packages also include a Java runtime. To publish a GitHub Release, push a version tag such as `v1.10.0`. The workflow builds on each target operating system and attaches the resulting packages to that release. You can also run **Build all bins** manually from the Actions tab; manual runs upload downloadable workflow artifacts without publishing a GitHub Release.

These initial packages are unsigned. Windows or macOS may display their normal security warnings when launching software downloaded from the internet. Platform signing and macOS notarization remain future release-hardening work.

### Shared match database

The Scala and Python desktop apps both use `%USERPROFILE%\\.cricketkit\\cricketkit.db` on Windows (or `~/.cricketkit/cricketkit.db` on Linux/macOS). Session snapshots, match metadata, innings and deliveries are persisted in the same versioned SQLite database. Either frontend can reopen a saved match. The service is local and does not open a network port.

### Run the Python desktop scorer

The earlier Python/Tkinter scorer remains available:

```cmd
py -3.11 -m cricketkit.app
```

The Python scorer uses the same SQLite database as the Scala frontend. Match history includes a **Resume selected match** action. Both applications persist restart-safe session snapshots, including active batter positions, innings configuration and undo state. The repository uses versioned SQLite migrations (`PRAGMA user_version` plus a `schema_migrations` history table), adopts existing unversioned databases, and rejects databases created by a newer incompatible CricketKit build. SQLite writes use WAL mode, a bounded busy timeout and `BEGIN IMMEDIATE` transactions.

## CricketKit Hub (separate application)

The experimental companion app lives in the separate `hub/` directory and is developed on the `feature/cricketkit-hub` branch. It is a Flutter application, independent of the Python/Scala scorer, with three destinations:

- **LATEST HIGHLIGHTS** — CricketData country list, locally persisted follow/unfollow selections, and current-match score/status cards.
- **SCORING TOOLS** — links to the existing desktop scorer releases. A native mobile scoring workflow is planned separately.
- **CRICKET GAMES** — a playable two-over batting arcade with timing-based shot selection, runs, wickets and a graphical pitch.

The CricketData API key is entered by the user and stored with platform secure storage. The documented API currently supports countries and match data; editorial news articles require a separate news provider. The Hub currently fetches the first page of current matches on demand and does not run continuous polling.

Run the Hub from its directory with Flutter installed:

```sh
cd hub
flutter pub get
flutter run
flutter analyze
flutter test
```

The dedicated **Build CricketKit Hub** workflow packages Windows, Linux, macOS and Android APK builds as downloadable workflow artifacts, and also compiles an unsigned iOS app bundle for validation. A distributable IPA still requires Apple signing certificates, provisioning profiles and team configuration. The Hub is experimental and is not merged into the main branch.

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
| Scala | 30–35% | Typed cricket domain and native desktop interface |
| Rust | 10% | Performance-focused scoring components |
| SQL | 8–10% | Relational persistence and queries |
| TypeScript | 2–6% | Strict compile-time interface contracts |

## Architecture

- `cricketkit/`: Python domain, scoring, persistence, application services and Tkinter interface.
- `scala/`: Scala domain and native Swing desktop interface.
- `rust/`: Rust scoring primitives and tests.
- `sql/schema.sql`: normalized SQLite schema, also packaged as `cricketkit/schema.sql`.
- `typescript/`: strict compile-time contracts for match and scoring data.
- `tests/`: Python backend and application-service tests.

The Python application service and versioned SQLite repository are the single authoritative scoring engine. The Scala Swing frontend sends match setup, innings, delivery, dismissal, replacement, undo and close commands through the offline JSON-lines bridge. It renders scorecards and analytics from service snapshots and has no independent scoring model or match-history file. Python and Scala share `~/.cricketkit/cricketkit.db` (Windows: `%USERPROFILE%\\.cricketkit\\cricketkit.db`), and both frontends can resume persisted sessions.

The release workflow builds `packaging/python_service.py` with PyInstaller in one-folder mode for each target operating system, then embeds the complete sidecar directory beside the Scala application JAR in the jpackage input. The Scala bridge resolves the sidecar relative to its packaged JAR location. In source checkouts, it falls back to `py -3.11` on Windows or `python3` on Linux/macOS. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for protocol and packaging details.

See [ROADMAP.md](ROADMAP.md) for implementation status and remaining work.
