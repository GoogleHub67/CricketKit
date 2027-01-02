# CricketKit

An offline-first, multi-language cricket scoring toolkit and desktop match scorer. The primary implementation languages are **Python** and **Scala**, with supporting **Rust**, **SQL**, and a small **TypeScript** contracts layer.

## v1.10.0: Native desktop scorer

CricketKit has a native desktop interface written in Scala. The UI uses Java Swing from the JDK and delegates match operations to the Python application service over a local JSON-lines process. It does not need JavaFX, a browser, Node.js, or a JavaScript runtime.

### Scala desktop features

- Create matches with two teams, 11-player squads, format, toss and optional venue.
- T10, T20, ODI and Test match formats.
- Record runs, extras and supported dismissals, including Laws-aware run-outs and obstructing the field.
- Enforce limited-overs bowling allocations and prevent consecutive overs by the same bowler.
- View batting, bowling, fielding, fall-of-wickets, player-of-the-match, bowling-spell and innings-comparison information.
- Browse and resume matches from the same SQLite database used by the Python/Tkinter frontend.

## Requirements

Install the tools for the workflows you want to use:

| Tool | Purpose |
|---|---|
| Python 3.11 | Scoring engine and Python tests |
| Scala CLI and JDK 17+ | Scala desktop app and tests |
| GNU Make | Cross-platform project commands |
| Rust toolchain | Rust tests |
| Node.js/npm | TypeScript contract checks |
| Flutter stable | CricketKit Hub |
| Docker (optional) | Reproducible headless checks |

The Makefile detects Windows, Linux or macOS and selects the appropriate Python command. It does not require a platform-specific launcher script.

## Run and develop

Run these commands from the repository root:

```sh
make help
make check
make run
```

- `make run` launches the Scala desktop scorer. It checks that Python 3.11 is available first because the Scala frontend uses the Python scoring service.
- `make python-run` launches the Python/Tkinter scorer.
- `make hub-run` starts the Flutter companion app from `hub/`.
- `make test` runs the Python, Scala, Rust and TypeScript checks.
- `make hub-test` analyzes and tests the Flutter Hub.

On Windows, run the commands from Command Prompt or a terminal where GNU Make, Scala CLI and Python 3.11 are on PATH. The Python launcher is `py -3.11`. On Linux/macOS, the Makefile uses `python3.11`.

### Useful targets

| Command | Action |
|---|---|
| `make check` | Check required local tools |
| `make run` | Launch Scala desktop scorer |
| `make python-run` | Launch Python desktop scorer |
| `make test-python` | Run Python tests |
| `make test-scala` | Compile and test Scala |
| `make test-rust` | Run Rust tests |
| `make test-typescript` | Type-check TypeScript contracts |
| `make hub-run` | Run Flutter Hub |
| `make hub-test` | Analyze and test Flutter Hub |
| `make docker-build` | Build the headless development image |
| `make docker-test` | Run Python and Scala checks in Docker |

## Docker: local and cloud checks

The Docker image provides a reproducible, headless environment for the Python engine and Scala compilation/tests:

```sh
docker build -t cricketkit-dev .
docker run --rm cricketkit-dev
```

The default container command runs the Python and Scala test suites. For an interactive local shell:

```sh
docker run --rm -it --entrypoint bash cricketkit-dev
```

The same image can run locally or in a cloud container runner. Mount a checkout if you want to work against live local source files:

```sh
docker run --rm -v "${PWD}:/workspace" -w /workspace cricketkit-dev make test-python test-scala
```

**GUI limitation:** Docker is used for reproducible headless checks, not for launching the Swing or Flutter desktop windows. Run those applications on the host OS so they can use the native display system. Flutter platform packaging also remains a host/CI task because each target needs its platform SDK and packaging tools.

## Downloadable desktop builds

The **Build all bins** GitHub Actions workflow builds the desktop applications for Windows, Linux and macOS. Scala desktop packages include the Python 3.11 runtime and scoring service as a bundled sidecar, plus a Java runtime. Downloaded builds therefore do not require a separate Python installation or repository checkout.

Push a version tag such as `v1.10.0` to publish a GitHub Release, or run **Build all bins** manually from the Actions tab to create workflow artifacts.

## Shared match database

The Scala and Python desktop apps use `%USERPROFILE%\\.cricketkit\\cricketkit.db` on Windows or `~/.cricketkit/cricketkit.db` on Linux/macOS. Either frontend can reopen saved matches. The service is local and does not open a network port.

## CricketKit Hub (separate application)

The experimental companion app lives in `hub/` and is a Flutter application, independent of the Python/Scala scorer.

- **LATEST HIGHLIGHTS** — country list, followed-country selections and current-match score/status cards.
- **SCORING TOOLS** — links to desktop scorer releases and mobile scoring tools.
- **CRICKET GAMES** — local cricket arcade and match modes.
- **CRICKET TOOLKIT** — offline calculators, quiz and field-placement scenarios.
- **CRICKET CENTRE** — searchable match, series and player catalogues, match details and scorecards.

Run it from the repository root:

```sh
make hub-run
```

Or run its tests and analyzer:

```sh
make hub-test
```

The Hub uses CricketData for supported live match and country data. Provider availability and plan permissions may limit particular scorecard or player details. The app is experimental and is not merged into the main branch.

## Architecture

- `cricketkit/`: Python domain, scoring, persistence, application services and Tkinter interface.
- `scala/`: Scala domain and native Swing desktop interface.
- `rust/`: Rust scoring primitives and tests.
- `sql/schema.sql`: normalized SQLite schema.
- `typescript/`: strict compile-time interface contracts.
- `tests/`: Python backend and application-service tests.
- `hub/`: separate Flutter companion application.
- `Makefile`: OS-aware development, test and Docker commands.
- `Dockerfile`: reproducible headless Python/Scala test environment.

The Python application service and versioned SQLite repository are the authoritative scoring engine. The Scala Swing frontend sends match commands through the offline JSON-lines bridge and renders scorecards and analytics from service snapshots. Python and Scala share the same SQLite database and both frontends can resume persisted sessions.

See [DESIGN.md](DESIGN.md) for interface standards and [ROADMAP.md](ROADMAP.md) for implementation status.
