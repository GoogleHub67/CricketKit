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

Version 1.1.0 includes a Python scoring foundation:

- Validated delivery and extras models.
- Legal-ball tracking for wides and no-balls.
- Innings totals, wickets, overs, and configurable completion limits.

The Scala statistics implementation, Rust run-rate helper, and SQLite-compatible schema remain separate supporting foundations. See [ROADMAP.md](ROADMAP.md) for the implementation status and next milestones.

## Getting started

Python development requires Python 3.11 or newer.

```bash
python -m venv .venv
```

Activate the environment, then install the package in editable mode:

```bash
python -m pip install -e ".[dev]"
```

Run the test suite:

```bash
python -m pytest
```

## License

License to be selected.
