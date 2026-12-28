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
  private var inningsDeliveries = Vector.empty[Vector[Delivery]]
  private var inningsMaxOvers = Vector.empty[Option[Int]]
  private var inningsOpen = false
  private var finalMatch: Option[Match] = None

  def matchInfo: Match = currentMatch
  def isComplete: Boolean = finalMatch.nonEmpty
  def completedMatch: Option[Match] = finalMatch
  def currentInnings: Option[InningsTotals] =
    if inningsOpen then inningsTotals.lastOption else None
  def innings: Vector[InningsTotals] = inningsTotals
  def battingTeamIds: Vector[String] = battingTeams

  def startInnings(
      battingTeamId: String,
      followOn: Boolean = false,
      maxOvers: Option[Int] = None
  ): Unit =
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
    val inningsLimitOvers = maxOvers.orElse(currentMatch.format.scheduledOvers)
    require(inningsLimitOvers.forall(_ > 0), "Maximum overs must be positive")
    require(currentMatch.format.scheduledOvers.forall(limit => inningsLimitOvers.forall(_ <= limit)),
      "Innings cannot exceed the format's scheduled overs")
    inningsTotals :+= InningsTotals()
    inningsDeliveries :+= Vector.empty
    inningsMaxOvers :+= (if currentMatch.format == MatchFormat.Test then None else inningsLimitOvers)
    battingTeams :+= battingTeamId
    inningsOpen = true

  def recordPreDeliveryRunOut(event: PreDeliveryRunOut): Unit =
    require(inningsOpen, "Start an innings before recording a pre-delivery dismissal")
    inningsTotals = inningsTotals.updated(
      inningsTotals.size - 1,
      inningsTotals.last.recordPreDeliveryRunOut(event)
    )

  def record(delivery: Delivery): Unit =
    require(inningsOpen, "Start an innings before recording deliveries")
    val history = inningsDeliveries.last
    delivery.bowlerId.foreach { bowler =>
      val bowlerLegalBalls = history.count(item => item.bowlerId.contains(bowler) && item.isLegal)
      val maxBowlerOvers = inningsMaxOvers.last.map(overs => math.max(1, (overs + 4) / 5))
      maxBowlerOvers.foreach { limit =>
        require(bowlerLegalBalls < limit * 6,
          s"Bowler has reached the maximum allocation of $limit overs")
      }
      if inningsTotals.last.legalBalls > 0 && inningsTotals.last.legalBalls % 6 == 0 &&
          history.lastOption.exists(_.isLegal) then
        require(!history.lastOption.flatMap(_.bowlerId).contains(bowler),
          "A bowler cannot bowl consecutive overs")
    }
    inningsTotals = inningsTotals.updated(
      inningsTotals.size - 1,
      inningsTotals.last.record(delivery)
    )
    inningsDeliveries = inningsDeliveries.updated(inningsDeliveries.size - 1, history :+ delivery)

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
