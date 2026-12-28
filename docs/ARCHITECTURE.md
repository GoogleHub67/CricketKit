# CricketKit application architecture

## Decision

CricketKit will use the **Python application service and versioned SQLite repository as the single authoritative application workflow**. The Scala Swing application remains the native desktop presentation layer. Its duplicate in-process scoring and file-based persistence are transitional and must not be treated as a second source of truth.

This chooses the shared-service integration route rather than maintaining two independently evolving application engines.

## Target workflow

1. The Scala Swing frontend sends typed match and scoring commands to a local Python service process.
2. The Python `CricketScorer` application service validates match lifecycle and Laws-aware scoring.
3. The Python `SQLiteStore` owns durable match, innings and delivery persistence.
4. The Scala frontend renders responses and refreshes scorecards/analytics from service snapshots.
5. The Python/Tkinter frontend continues to use the same service and repository directly.

The local process boundary must remain offline, user-local and explicit. It must not expose a network listener by default.

## Migration status

- Python is already the authoritative implementation for application services, scoring orchestration and SQLite persistence.
- Scala still has a duplicate in-process scoring workflow and separate serialized active-match/history files.
- Swing home-screen controls now have an automated interaction smoke test under a virtual display.
- Full Scala-to-Python command transport, snapshot hydration, resume/undo parity and removal of Scala-owned persistence are **not yet complete**. Until those steps land, the Scala app is a transitional standalone scorer and must not be described as sharing the SQLite database.

## Acceptance criteria

- Match creation, innings start, delivery entry, dismissal entry, undo and innings close from Scala all execute through Python application services.
- Both frontends read and write the same versioned SQLite database.
- Restarting either frontend can reopen a match created by the other, subject to persisted session capabilities.
- Scoring validation and analytics are not independently reimplemented in the Scala UI.
- Integration tests cover the local process protocol, errors, process shutdown and persistence round trips.
