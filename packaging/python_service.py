"""PyInstaller entry point for the bundled CricketKit JSON-lines service."""

from cricketkit.bridge import main


if __name__ == "__main__":
    raise SystemExit(main())
