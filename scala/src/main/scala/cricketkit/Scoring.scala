package cricketkit

enum DismissalType:
  case Bowled, Caught, Lbw, RunOut, Stumped, HitWicket, HitBallTwice, ObstructingField

final case class Extras(
    wides: Int = 0,
    noBalls: Int = 0,
    byes: Int = 0,
    legByes: Int = 0,
    penaltyRuns: Int = 0
):
  require(List(wides, noBalls, byes, legByes, penaltyRuns).forall(_ >= 0),
    "Extras must be non-negative")
  require(wides == 0 || (noBalls == 0 && byes == 0 && legByes == 0),
    "Wides cannot be combined with no-balls, byes, or leg-byes")
  require(byes == 0 || legByes == 0, "Byes and leg-byes cannot be combined")

  def total: Int = wides + noBalls + byes + legByes + penaltyRuns

final case class Dismissal(
    kind: DismissalType,
    playerId: String,
    fielderId: Option[String] = None
):
  require(playerId.trim.nonEmpty, "Dismissed player ID cannot be empty")
  require(fielderId.forall(_.trim.nonEmpty), "Fielder ID cannot be empty")
  require(!fielderId.contains(playerId), "A batter cannot be their own assisting fielder")
  require(
    !Set(DismissalType.Caught, DismissalType.Stumped).contains(kind) || fielderId.nonEmpty,
    "Caught and stumped dismissals require a fielder"
  )

  def countsAsBowlerWicket: Boolean =
    Set(
      DismissalType.Bowled,
      DismissalType.Caught,
      DismissalType.Lbw,
      DismissalType.Stumped,
      DismissalType.HitWicket
    ).contains(kind)

  def isValidOn(extras: Extras): Boolean =
    kind match
      case DismissalType.RunOut | DismissalType.ObstructingField | DismissalType.HitBallTwice => true
      case DismissalType.Stumped => extras.noBalls == 0
      case DismissalType.Bowled | DismissalType.Caught | DismissalType.Lbw |
          DismissalType.HitWicket => extras.wides == 0 && extras.noBalls == 0

final case class RunOutDetails(
    completedRuns: Int,
    crossedAtDismissal: Boolean,
    ballTouchedFielder: Boolean = true,
    strikerAttemptingRun: Boolean = true,
    wicketkeeperOnly: Boolean = false
):
  require(completedRuns >= 0, "Completed runs cannot be negative")
  require(ballTouchedFielder, "A run-out requires prior contact between the delivered ball and a fielder")

final case class PreDeliveryRunOut(
    nonStrikerId: String,
    leftBeforeArmHighPoint: Boolean,
    wicketBrokenByBowler: Boolean,
    ballDelivered: Boolean,
    wicketBrokenBeforeArmHighPoint: Boolean = true,
    appealed: Boolean = true
):
  require(nonStrikerId.trim.nonEmpty, "Non-striker ID cannot be empty")
  require(leftBeforeArmHighPoint && wicketBrokenByBowler && wicketBrokenBeforeArmHighPoint && appealed,
    "The facts do not establish a Law 38.3 dismissal")

object RunOutRules:
  /** End occupied by the not-out batter under Law 18.12.1.2. */
  def notOutBatterEnd(wicketLeft: String, endReached: String, crossedAtDismissal: Boolean): String =
    if crossedAtDismissal then endReached else wicketLeft

final case class Delivery(
    batterRuns: Int = 0,
    extras: Extras = Extras(),
    dismissal: Option[Dismissal] = None,
    wicket: Boolean = false,
    strikerId: Option[String] = None,
    nonStrikerId: Option[String] = None,
    bowlerId: Option[String] = None,
    battersCrossed: Boolean = false,
    runOut: Option[RunOutDetails] = None,
    obstructionPreventedCatch: Boolean = false,
    obstructionNotOutEnd: Option[String] = None,
    runningRuns: Option[Int] = None
):
  require(batterRuns >= 0, "Batter runs cannot be negative")
  require(strikerId.forall(_.trim.nonEmpty), "Striker ID cannot be empty")
  require(nonStrikerId.forall(_.trim.nonEmpty), "Non-striker ID cannot be empty")
  require(bowlerId.forall(_.trim.nonEmpty), "Bowler ID cannot be empty")
  require(strikerId.isEmpty || nonStrikerId.isEmpty || strikerId != nonStrikerId,
    "Striker and non-striker must be different players")
  require(extras.byes == 0 && extras.legByes == 0 || batterRuns == 0,
    "Byes and leg-byes cannot be combined with batter runs")
  require(extras.wides == 0 || batterRuns == 0, "Wides cannot be combined with batter runs")
  require(runningRuns.forall(_ >= 0), "Running runs cannot be negative")
  require(obstructionNotOutEnd.forall(end => end == "striker" || end == "non_striker"),
    "Obstruction end must be striker or non-striker")
  require(!obstructionPreventedCatch || !dismissal.exists(_.kind == DismissalType.ObstructingField) || obstructionNotOutEnd.nonEmpty,
    "The fielding captain's end choice is required when obstruction prevents a catch")
  require(runOut.isEmpty || dismissal.exists(_.kind == DismissalType.RunOut),
    "Run-out details require a Run out dismissal")
  require(runOut.forall(details =>
    extras.noBalls == 0 || !details.wicketkeeperOnly || details.strikerAttemptingRun || (strikerId.nonEmpty && dismissal.exists(d => !strikerId.contains(d.playerId)))
  ), "The striker is not out Run out on this No-ball wicketkeeper-only exception")
  require(runOut.forall(_.completedRuns == batterRuns + extras.byes + extras.legByes + runningRuns.getOrElse(0)),
    "Completed runs must equal batter runs plus completed byes/leg-byes")
  require(!battersCrossed || dismissal.exists(d => Set(DismissalType.RunOut, DismissalType.ObstructingField).contains(d.kind)),
    "Crossing can only be recorded for Run out or Obstructing the field")
  require(dismissal.forall(_.isValidOn(extras)), "Dismissal is not valid for this delivery")

  private def penaltyRuns: Int = extras.wides + extras.noBalls + extras.penaltyRuns
  def totalRuns: Int = dismissal.map(_.kind) match
    case Some(DismissalType.RunOut) =>
      runOut.map(_.completedRuns).getOrElse(batterRuns + extras.byes + extras.legByes + runningRuns.getOrElse(0)) + penaltyRuns
    case Some(DismissalType.ObstructingField) =>
      if obstructionPreventedCatch then penaltyRuns
      else batterRuns + extras.byes + extras.legByes + runningRuns.getOrElse(0) + penaltyRuns
    case Some(_) => penaltyRuns
    case None => batterRuns + extras.total + runningRuns.getOrElse(0)
  def completedRunningRuns: Int = dismissal.map(_.kind) match
    case Some(DismissalType.RunOut) =>
      runOut.map(_.completedRuns).getOrElse(batterRuns + extras.byes + extras.legByes + runningRuns.getOrElse(0))
    case Some(DismissalType.ObstructingField) =>
      if obstructionPreventedCatch then 0 else batterRuns + extras.byes + extras.legByes + runningRuns.getOrElse(0)
    case Some(_) => 0
    case None => batterRuns + extras.byes + extras.legByes + runningRuns.getOrElse(0)
  def isWicket: Boolean = wicket || dismissal.nonEmpty
  def isLegal: Boolean = extras.wides == 0 && extras.noBalls == 0

final case class InningsTotals(
    runs: Int = 0,
    wickets: Int = 0,
    legalBalls: Int = 0
):
  require(runs >= 0 && wickets >= 0 && wickets <= 10 && legalBalls >= 0,
    "Innings totals are outside valid ranges")

  def record(delivery: Delivery): InningsTotals =
    val strikerOnly = Set(
      DismissalType.Bowled, DismissalType.Caught, DismissalType.Lbw,
      DismissalType.Stumped, DismissalType.HitWicket, DismissalType.HitBallTwice
    )
    delivery.dismissal.foreach { dismissal =>
      if strikerOnly.contains(dismissal.kind) then
        require(delivery.strikerId.contains(dismissal.playerId),
          "This dismissal type can only dismiss the striker")
    }
    val nextWickets = wickets + (if delivery.isWicket then 1 else 0)
    require(nextWickets <= 10, "An innings cannot exceed ten wickets")
    copy(
      runs = runs + delivery.totalRuns,
      wickets = nextWickets,
      legalBalls = legalBalls + (if delivery.isLegal then 1 else 0)
    )

  def recordPreDeliveryRunOut(event: PreDeliveryRunOut): InningsTotals =
    require(wickets < 10, "An innings cannot exceed ten wickets")
    copy(wickets = wickets + 1)

  def overs: String = s"${legalBalls / 6}.${legalBalls % 6}"
  def runRate: Double =
    if legalBalls == 0 then 0.0 else runs.toDouble * 6 / legalBalls
