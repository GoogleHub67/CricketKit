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

Version 1.5.0 adds batter retirement lifecycle support to the Python scoring engine:

- Player-aware innings, over history, delivery validation, and scorecards.
- Retired-hurt batters vacate their position without adding a wicket and may return later.
- Retired-out batters count as wickets and cannot return.
- Replacement batters and returning retired-hurt batters must use vacant batting positions.
- Player-aware innings reject further deliveries while only one batting position is occupied.

Run-out end attribution and completed-run/strike edge cases remain planned work pending a more complete event model. The Scala statistics implementation, Rust run-rate helper, and SQLite-compatible schema remain separate supporting foundations. See [ROADMAP.md](ROADMAP.md).

## Getting started

Python development requires Python 3.11 or newer.

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
```

## License

License to be selected.
