# CricketKit

An offline-first, multi-language cricket scoring toolkit and desktop match scorer. The core is built primarily with **Python** and **Scala**, with supporting **Rust** and **SQLite** components.

## v1.10.0: Interactive desktop scorer

CricketKit now includes a desktop scorer built with Python's standard-library Tkinter toolkit. It does not require a browser, JavaScript runtime, Node.js, or a network connection.

### Features
- Create a match with two teams and 11-player squads.
- Choose T10, T20, ODI, or Test format and record the toss.
- Set the batting side, opening batters, opening bowler, and innings over limit.
- Record batter runs, wides, no-balls, byes, and leg-byes.
- Record supported delivery dismissals and replace dismissed batters.
- Save match metadata and ordered ball-by-ball innings snapshots to a local SQLite database.

### Run the desktop app

Python 3.11 or newer is required. From the repository root:

```cmd
py -3.11 -m cricketkit.app
```

The database is created at `%USERPROFILE%\.cricketkit\cricketkit.db`.

### Run tests

```cmd
py -3.11 -m pytest
```

## Backend development

### Scala

Install Scala CLI and JDK 17 or newer:

```cmd
scala-cli compile .
scala-cli test .
```

### Rust

```cmd
cd rust
cargo test
```

## Language focus

| Language | Development emphasis | Role |
|---|---:|---|
| Python | 40–45% | Core library, application, analysis, tooling |
| Scala | 30–35% | Typed domain model and analytics |
| Rust | 10% | Performance-focused components |
| SQL | 8–10% | Persistence and queries |
| TypeScript | 2–6% | Typed interface contracts and future UI integration |

The TypeScript layer currently contains compile-time contracts only. It adds no JavaScript runtime to the scorer; Node.js is not required to run the desktop application.

## Architecture

- `cricketkit/`: Python domain, scoring, persistence, application services, and desktop UI.
- `scala/`: Scala domain, session lifecycle, scoring primitives, and statistics.
- `rust/`: Rust scoring primitives and tests.
- `sql/schema.sql`: normalized SQLite schema (also packaged as `cricketkit/schema.sql`).
- `tests/`: Python backend and application-service tests.

### TypeScript contracts

The `typescript/` directory defines strict, compile-time contracts for match summaries, teams, innings snapshots, and delivery input. These contracts provide a small interoperability layer for future interfaces without replacing the Python scoring engine.

Type-check the contracts (requires Node.js/npm for the TypeScript compiler):

```cmd
npx --yes --package typescript tsc --noEmit -p typescript/tsconfig.json
```

See [ROADMAP.md](ROADMAP.md) for completed milestones and planned work.


### Live scoring controls

The desktop scorer includes one-click run entry, extras and dismissal recording, bowler selection, batter replacement, last-delivery undo, SQLite persistence, match-history browsing, and batting/bowling scorecards with over summaries. Launch it with:

```cmd
py -3.11 -m cricketkit.app
```
