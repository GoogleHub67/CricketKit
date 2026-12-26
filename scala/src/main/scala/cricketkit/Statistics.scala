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

object Statistics:
  def runRate(runs: Int, legalBalls: Int): Double =
    require(runs >= 0 && legalBalls >= 0, "Runs and legal balls cannot be negative")
    if legalBalls == 0 then 0.0 else runs.toDouble * 6 / legalBalls
