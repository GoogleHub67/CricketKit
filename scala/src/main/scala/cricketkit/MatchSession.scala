package cricketkit

/** Coordinates innings transitions and immutable score snapshots for a match. */
final class MatchSession(initialMatch: Match):
  require(
    initialMatch.status == MatchStatus.Scheduled || initialMatch.status == MatchStatus.InProgress,
    "Only a scheduled or in-progress match can be opened"
  )

  private var currentMatch = initialMatch.copy(status = MatchStatus.InProgress)
  private var inningsTotals = Vector.empty[InningsTotals]
  private var battingTeams = Vector.empty[String]
  private var inningsOpen = false
  private var finalMatch: Option[Match] = None

  def matchInfo: Match = currentMatch
  def isComplete: Boolean = finalMatch.nonEmpty
  def completedMatch: Option[Match] = finalMatch
  def currentInnings: Option[InningsTotals] =
    if inningsOpen then inningsTotals.lastOption else None
  def innings: Vector[InningsTotals] = inningsTotals
  def battingTeamIds: Vector[String] = battingTeams

  def startInnings(battingTeamId: String, followOn: Boolean = false): Unit =
    require(!isComplete, "Cannot start an innings after match completion")
    require(!inningsOpen, "The previous innings must be closed first")
    val validTeams = Set(currentMatch.teamA.teamId, currentMatch.teamB.teamId)
    require(validTeams.contains(battingTeamId), "Batting team must be one of the match teams")
    if battingTeams.lastOption.contains(battingTeamId) then
      val validFollowOn =
        currentMatch.format == MatchFormat.Test &&
          followOn &&
          battingTeams.size == 2 &&
          battingTeams.head != battingTeamId
      require(validFollowOn, "A consecutive Test innings requires a valid follow-on")
    else
      require(!followOn, "A follow-on can only be applied when the same team bats again")
    val inningsLimit = if currentMatch.format == MatchFormat.Test then 4 else 2
    require(inningsTotals.size < inningsLimit, "The match has reached its innings limit")
    inningsTotals :+= InningsTotals()
    battingTeams :+= battingTeamId
    inningsOpen = true

  def record(delivery: Delivery): Unit =
    require(inningsOpen, "Start an innings before recording deliveries")
    inningsTotals = inningsTotals.updated(
      inningsTotals.size - 1,
      inningsTotals.last.record(delivery)
    )

  def closeInnings(): Unit =
    require(inningsOpen, "There is no active innings to close")
    inningsOpen = false

  def complete(result: MatchResult): Match =
    require(!isComplete, "The match is already completed")
    require(!inningsOpen, "Close the active innings before completing the match")
    require(inningsTotals.nonEmpty, "A match must contain at least one innings")
    val completed = currentMatch.copy(
      status = MatchStatus.Completed,
      result = Some(result)
    )
    finalMatch = Some(completed)
    currentMatch = completed
    completed
