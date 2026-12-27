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

final case class Delivery(
    batterRuns: Int = 0,
    extras: Extras = Extras(),
    dismissal: Option[Dismissal] = None,
    wicket: Boolean = false,
    strikerId: Option[String] = None,
    nonStrikerId: Option[String] = None,
    bowlerId: Option[String] = None,
    battersCrossed: Boolean = false
):
  require(batterRuns >= 0, "Batter runs cannot be negative")
  require(strikerId.forall(_.trim.nonEmpty), "Striker ID cannot be empty")
  require(nonStrikerId.forall(_.trim.nonEmpty), "Non-striker ID cannot be empty")
  require(bowlerId.forall(_.trim.nonEmpty), "Bowler ID cannot be empty")
  require(strikerId.isEmpty || nonStrikerId.isEmpty || strikerId != nonStrikerId,
    "Striker and non-striker must be different players")
  require(extras.byes == 0 && extras.legByes == 0 || batterRuns == 0,
    "Byes and leg-byes cannot be combined with batter runs")
  require(!battersCrossed || dismissal.exists(_.kind == DismissalType.RunOut),
    "Batters can only be marked as crossed on a run-out")
  require(dismissal.forall(_.isValidOn(extras)), "Dismissal is not valid for this delivery")

  def totalRuns: Int = batterRuns + extras.total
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
    val nextWickets = wickets + (if delivery.isWicket then 1 else 0)
    require(nextWickets <= 10, "An innings cannot exceed ten wickets")
    copy(
      runs = runs + delivery.totalRuns,
      wickets = nextWickets,
      legalBalls = legalBalls + (if delivery.isLegal then 1 else 0)
    )

  def overs: String = s"${legalBalls / 6}.${legalBalls % 6}"
  def runRate: Double =
    if legalBalls == 0 then 0.0 else runs.toDouble * 6 / legalBalls
