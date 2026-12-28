# CricketKit application architecture

## Decision

CricketKit uses the **Python application service and versioned SQLite repository as the single authoritative application workflow**. The Scala Swing application is a native desktop frontend only. It no longer owns a duplicate scoring model, active-match file or match-history file.

## Local process protocol

- `python -m cricketkit.bridge` runs an offline JSON-lines process. It accepts one JSON object per stdin line and emits one structured response per line.
- The protocol exposes `ping`, `create_match`, `start_innings`, `delivery`, `pre_delivery_run_out`, `replace_batter`, `undo`, `close_innings`, `complete_match`, `open_match`, `snapshot` and `list_matches`.
- `scala/.../PythonBridge.scala` launches and owns the Python process. Requests are serialized over stdin/stdout; diagnostics are kept on stderr. No network listener is opened.
- The Swing UI routes match creation, innings setup, scoring, dismissal, batter replacement, undo, innings closure, Test follow-on decisions, match-result entry and history/resume through this client.
- The Python service owns scoring validation, persistence, scorecard calculation and analytics. Scala renders the returned snapshot rather than recalculating totals or analytics.

## Persistence and session reconstruction

The default database is `~/.cricketkit/cricketkit.db` (Windows: `%USERPROFILE%\\.cricketkit\\cricketkit.db`). Both desktop frontends use this same file. Override it for a service process with `CRICKETKIT_DATABASE`.

SQLite schema version 2 added `match_session_snapshots`, which stores the complete serializable match session and undo stack. Schema version 3 stores innings configuration and active batter positions in the normalized innings rows.

The Python `CricketScorer` writes session snapshots after every application-service mutation. This applies to both the Tkinter UI and the JSON-lines bridge. The bridge can therefore reopen a session created by either frontend after the original process has exited.

For older Python matches that predate session snapshots, the bridge reconstructs match metadata, lineups, innings and deliveries from the normalized relational tables, then writes a new session snapshot. Stored innings limits and active batter positions are used when available. Delivery records created by older schema versions do not contain every Laws adjudication fact, so fields that were never persisted by those older versions cannot be recovered retroactively.

The bridge snapshot includes match metadata, team/player records, all innings and active batter positions, delivery events and totals, batting and bowling scorecards, partnerships, fall of wickets, fielding figures, over summaries, bowling spells, player-of-the-match candidates, innings comparison, chase progress and undo state.

## Scala desktop sidecar packaging

The release workflow builds the service separately for each runner OS using PyInstaller's one-folder mode:

1. `packaging/python_service.py` is the frozen-service entry point and calls `cricketkit.bridge.main`.
2. CI installs the project into its Python 3.11 environment, runs the Python test suite, and invokes PyInstaller with `--onedir --console --collect-all cricketkit`.
3. The complete generated `cricketkit-service` directory is copied into `dist/scala-input/python-service/` before invoking `jpackage`. Since jpackage includes the full input directory in its application image, the sidecar and its embedded Python runtime are carried into MSI, DEB, RPM, DMG and portable archive outputs.
4. The Scala client resolves `python-service/cricketkit-service[.exe]` relative to the packaged application's JAR directory. The process is launched directly, with the same `CRICKETKIT_DATABASE` environment variable used in source mode.
5. When no packaged sidecar is found, the client falls back to `py -3.11` on Windows or `python3` on Linux/macOS. This preserves Scala CLI development from a source checkout.

The bundled service is a local child process communicating over stdin/stdout JSON-lines. It opens no network port. The user database remains outside the application bundle in the normal per-user `.cricketkit` data directory, so application upgrades do not replace match data.

## Migration status

- Python is the authoritative scoring and persistence engine.
- Scala Swing screens use the local Python process client for scoring and render Python-generated snapshots.
- Scala no longer persists active matches or history in separate serialized files.
- Python/Tkinter history can reopen matches created in Scala; Scala history can reopen matches created in Python.
- Cross-process integration tests exercise Scala client requests, Python service restart, SQLite reconstruction and undo.
- Release workflow now embeds a per-platform Python service sidecar in every Scala desktop app image and installer. The release workflow verifies the expected executable path in each app image.

## Acceptance criteria

- [x] Match creation, innings start, delivery entry, dismissal entry, batter replacement, undo and innings close from Scala execute through Python application services.
- [x] Both frontends read and write the same versioned SQLite database.
- [x] Restarting either frontend can reopen a match created by the other.
- [x] Scoring validation and analytics are owned by Python, not independently reimplemented in the Scala UI.
- [x] Integration tests cover protocol errors, process shutdown, session reconstruction and persistence round trips.
- [x] Bundle the Python service/runtime with Scala release artifacts so downloaded Scala packages are self-contained.
- [ ] Validate Windows, Linux and macOS release artifacts through successful CI runs.
