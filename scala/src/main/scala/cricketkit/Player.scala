package cricketkit

final case class Player(playerId: String, name: String):
  require(playerId.trim.nonEmpty, "Player ID cannot be empty")
  require(name.trim.nonEmpty, "Player name cannot be empty")
