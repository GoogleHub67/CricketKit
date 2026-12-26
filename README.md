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

Version 1.3.0 adds a more structured Python scoring workflow:

- Player identity and player-attributed deliveries.
- Extras, legal-ball tracking, dismissal types, and bowler-wicket attribution.
- Dedicated over objects with legal-ball counts, totals, wickets, and bowler consistency checks.
- Innings-level over history and automatic creation of the next over.
- Replacement-batter placement into a vacant striker or non-striker position.
- Derived batting and bowling scorecard rows and configurable innings limits.

The Scala statistics implementation, Rust run-rate helper, and SQLite-compatible schema remain separate supporting foundations. See [ROADMAP.md](ROADMAP.md) for implementation status and planned work.

## Getting started

Python development requires Python 3.11 or newer.

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
```

## License

License to be selected.
