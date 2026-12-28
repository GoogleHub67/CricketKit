# CricketKit application architecture

## Decision

CricketKit uses the **Python application service and versioned SQLite repository as the single authoritative application workflow**. The Scala Swing application is intended to become the native desktop presentation layer. Its duplicate in-process scoring and file-based persistence are transitional and are not a second source of truth.

## Local process protocol

The first transport layer is now present:

- `python -m cricketkit.bridge` runs an offline JSON-lines process. It accepts one JSON object per stdin line and emits one structured response per line.
- The protocol currently exposes `ping`, `create_match`, `start_innings`, `delivery`, `undo`, `close_innings`, `snapshot`, and `list_matches`.
- The process delegates match creation and scoring to `cricketkit.application.CricketScorer`; durable writes go through `SQLiteStore`.
- `scala/.../PythonBridge.scala` provides a Scala process client with structured responses and error propagation.
- The bridge is local and offline. It does not open a network listener.

Example from the repository root:

```cmd
py -3.11 -m cricketkit.bridge
```

The process accepts JSON-lines requests on standard input. Set `CRICKETKIT_DATABASE` to select the SQLite file; otherwise it uses `~/.cricketkit/cricketkit.sqlite3`.

## Migration status

- Python remains the authoritative application service, scoring orchestration and SQLite persistence implementation.
- Python bridge commands and a Scala process client now exist, and Python protocol tests cover match creation, persistence, scoring and undo.
- **The Scala Swing screens are not yet wired to call the bridge.** They still use the transitional in-process scorer and separate serialized active-match/history files.
- Full UI command routing, snapshot hydration, persisted-session reconstruction, resume/undo parity, analytics rendering from service responses, and removal of Scala-owned scoring/persistence are still outstanding.
- The bridge currently keeps live `CricketScorer` objects in the service process. Restart-safe reconstruction of the complete scoring session is not implemented yet.

Until the UI routing and session hydration steps are complete, the Scala app must not be described as sharing the Python SQLite database.

## Acceptance criteria

- Match creation, innings start, delivery entry, dismissal entry, undo and innings close from Scala all execute through Python application services.
- Both frontends read and write the same versioned SQLite database.
- Restarting either frontend can reopen a match created by the other.
- Scoring validation and analytics are not independently reimplemented in the Scala UI.
- Integration tests cover protocol errors, process shutdown, session reconstruction and persistence round trips.
