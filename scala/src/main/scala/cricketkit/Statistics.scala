package cricketkit

final case class BattingStats(
    runs: Int,
    ballsFaced: Int,
    fours: Int = 0,
    sixes: Int = 0
):
  require(runs >= 0 && ballsFaced >= 0 && fours >= 0 && sixes >= 0,
    "Batting statistics cannot be negative")
  require(fours * 4 + sixes * 6 <= runs,
    "Boundary runs cannot exceed total runs")

  def strikeRate: Double =
    if ballsFaced == 0 then 0.0 else runs.toDouble * 100 / ballsFaced

final case class BowlingStats(
    ballsBowled: Int,
    runsConceded: Int,
    wickets: Int = 0,
    maidens: Int = 0
):
  require(ballsBowled >= 0 && runsConceded >= 0 && wickets >= 0 && maidens >= 0,
    "Bowling statistics cannot be negative")
  require(maidens * 6 <= ballsBowled,
    "Maidens cannot exceed completed overs")

  def overs: String = s"${ballsBowled / 6}.${ballsBowled % 6}"

  def economy: Double =
    if ballsBowled == 0 then 0.0 else runsConceded.toDouble * 6 / ballsBowled

object BowlingFigures:
  /** Aggregate figures by bowler ID. A maiden is credited only when one bowler
    * delivers an entire completed six-legal-ball over without conceding runs.
    * Incomplete overs and overs shared between bowlers are not maidens.
    */
  def calculate(deliveries: Seq[Delivery]): Map[String, BowlingStats] =
    val figures = scala.collection.mutable.Map.empty[String, BowlingStats]
    var overBowlers = Set.empty[String]
    var overRunsConceded = 0
    var legalBallsInOver = 0

    deliveries.foreach { delivery =>
      val bowler = delivery.bowlerId
      bowler.foreach { id =>
        val previous = figures.getOrElse(id, BowlingStats(0, 0))
        val conceded = delivery.batterRuns + delivery.extras.wides + delivery.extras.noBalls
        val legal = if delivery.isLegal then 1 else 0
        val wicket = delivery.dismissal.exists(_.countsAsBowlerWicket)
        figures.update(id, previous.copy(
          ballsBowled = previous.ballsBowled + legal,
          runsConceded = previous.runsConceded + conceded,
          wickets = previous.wickets + (if wicket then 1 else 0)
        ))
        overBowlers += id
        overRunsConceded += conceded
      }
      if delivery.isLegal then legalBallsInOver += 1
      if legalBallsInOver == 6 then
        if overRunsConceded == 0 && overBowlers.size == 1 then
          val id = overBowlers.head
          val previous = figures.getOrElse(id, BowlingStats(0, 0))
          figures.update(id, previous.copy(maidens = previous.maidens + 1))
        overBowlers = Set.empty
        overRunsConceded = 0
        legalBallsInOver = 0
    }
    figures.toMap

object Statistics:
  def runRate(runs: Int, legalBalls: Int): Double =
    require(runs >= 0 && legalBalls >= 0, "Runs and legal balls cannot be negative")
    if legalBalls == 0 then 0.0 else runs.toDouble * 6 / legalBalls
