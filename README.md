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

Version 1.8.0 extends the paired Python and Scala match-domain models with match officials:

- Teams contain player identities and reject duplicate player IDs.
- Match formats include Test, ODI, T20, and T10, with scheduled over limits for limited-overs formats.
- Toss records capture the winning team and whether it chose to bat or bowl.
- Match metadata tracks the two teams, format, optional venue and date, toss, lifecycle status, and assigned officials.
- Officials can be assigned as either on-field umpire, third umpire, reserve umpire, or match referee. Unassigned roles remain optional, and provided names cannot be blank.
- Validation prevents a match from containing the same team twice or naming a toss winner outside the match.

The Python scoring engine also supports player-aware innings, over history, delivery validation, scorecards, batter retirement, and explicit run-out crossing metadata. Full Laws of Cricket edge-case validation remains ongoing. The Scala statistics implementation, Rust run-rate helper, and SQLite-compatible schema remain supporting foundations. See [ROADMAP.md](ROADMAP.md).

## Getting started

Python development requires Python 3.11 or newer.

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
```

### Scala development

The Scala module supports Scala CLI as its primary build and test workflow. Install Scala CLI and a JDK 17 or newer.

From the repository's `scala` directory:

```bash
scala-cli compile .
scala-cli test .
```

The shared Scala CLI configuration in `project.scala` pins Scala 3.8.4. The MUnit test dependency is declared directly in the test suite, so Scala CLI does not need to interpret the SBT build file. The `build.sbt` file is kept in sync for SBT users.

## License

License to be selected.
