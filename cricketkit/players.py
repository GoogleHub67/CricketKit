"""Player identity models used by scoring and scorecards."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Player:
    """A player with a stable identifier and display name."""

    player_id: str
    name: str

    def __post_init__(self) -> None:
        if not self.player_id.strip():
            raise ValueError("Player ID cannot be empty.")
        if not self.name.strip():
            raise ValueError("Player name cannot be empty.")
