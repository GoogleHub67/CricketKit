# CricketKit

A multi-language cricket toolkit for match scoring, statistics, and analysis. CricketKit is built primarily with **Python** and **Scala**, with supporting **Rust** and **SQL** components.

## Project goals

- Calculate batting, bowling, and fielding statistics.
- Model cricket matches, innings, teams, players, and formats.
- Validate score events and account for extras correctly.
- Produce clear scorecards and match summaries.
- Support offline analysis without requiring an external API.

## Language focus

| Language | Development emphasis | Role |
|---|---:|---|
| Python | 45% | Core library, analysis, tooling |
| Scala | 35% | Typed domain model and analytics |
| Rust | 10% | Performance-focused components |
| SQL | 8% | Data models and queries |
| TypeScript | 2% | Optional minimal integration layer |

These percentages describe project emphasis, not a required source-code ratio. JavaScript and Node.js are not part of the project stack.

## Current status

Version 1.9.9 completes the first usable backend foundation across Python, Scala, Rust, and SQLite:

- Python provides validated match, venue, playing-XI, toss, official, and result models; a match-session lifecycle; the ball-by-ball scoring engine; scorecards; and an SQLite repository.
- Match sessions manage innings transitions, alternating batting teams, format-specific innings limits, delivery recording, innings closure, and final match results.
- SQLite persists teams, player rosters, match metadata, officials, line-ups, results, innings totals, and ordered delivery events. Foreign keys, checks, indexes, and triggers protect stored records.
- Scala now has matching match-domain models, match-session lifecycle orchestration, delivery/extras/dismissal validation, innings totals, and statistics.
- Rust now provides validated delivery primitives, extras handling, dismissal attribution, innings aggregation, run rate, and unit tests.
- Python tests cover domain validation, match orchestration, scoring, statistics, and SQLite persistence. Scala and Rust include backend unit suites.

The backend is deliberately offline-first. This release does not include the interactive user interface. Full Laws of Cricket edge-case validation, advanced playing conditions, and production deployment concerns remain tracked in [ROADMAP.md](ROADMAP.md).

## Getting started

Python development requires Python 3.11 or newer.

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
```

### Scala development

The Scala module supports Scala CLI as its primary build and test workflow. Install Scala CLI and a JDK 17 or newer.

From the repository root (or the `scala` directory):

```bash
scala-cli compile .
scala-cli test .
```

The shared Scala CLI configuration in `scala/project.scala` pins Scala 3.8.4. The MUnit test dependency is declared directly in the test suite, so Scala CLI does not need to interpret the SBT build file. The `build.sbt` file is kept in sync for SBT users.

### Rust development

Install Rust and Cargo, then run from the repository root:

```bash
cd rust
cargo test
```

### SQLite storage

The schema is in `sql/schema.sql`. The Python `SQLiteStore` initializes it and persists match and innings snapshots:

```python
from cricketkit import SQLiteStore

store = SQLiteStore("cricketkit.db")
store.initialize()
```

## License

License to be selected.
