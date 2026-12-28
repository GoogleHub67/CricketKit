package cricketkit

import munit.FunSuite

class StatisticsSuite extends FunSuite:
  test("batting strike rate handles normal and zero-ball innings"):
    assertEquals(BattingStats(45, 30, 5, 2).strikeRate, 150.0)
    assertEquals(BattingStats(0, 0).strikeRate, 0.0)

  test("batting statistics reject invalid boundaries"):
    intercept[IllegalArgumentException](BattingStats(10, 5, fours = 3))

  test("bowling overs and economy use legal balls"):
    val figures = BowlingStats(15, 24, wickets = 2)
    assertEquals(figures.overs, "2.3")
    assert(math.abs(figures.economy - 9.6) < 0.0001)

  test("bowling figures calculate wickets, wides, no-balls and maidens"):
    val maidenOver = Seq.fill(6)(Delivery(bowlerId = Some("bowler-a")))
    val mixedOver = Seq(
      Delivery(bowlerId = Some("bowler-b"), batterRuns = 1),
      Delivery(bowlerId = Some("bowler-b"), extras = Extras(wides = 1)),
      Delivery(bowlerId = Some("bowler-b")),
      Delivery(bowlerId = Some("bowler-b")),
      Delivery(bowlerId = Some("bowler-b")),
      Delivery(bowlerId = Some("bowler-b")),
      Delivery(bowlerId = Some("bowler-b"))
    )
    val wicketBall = Delivery(
      bowlerId = Some("bowler-b"),
      dismissal = Some(Dismissal(DismissalType.Caught, "batter", Some("fielder")))
    )
    val figures = BowlingFigures.calculate(maidenOver ++ mixedOver ++ Seq(wicketBall))
    assertEquals(figures("bowler-a"), BowlingStats(6, 0, maidens = 1))
    assertEquals(figures("bowler-b").ballsBowled, 12)
    assertEquals(figures("bowler-b").runsConceded, 2)
    assertEquals(figures("bowler-b").wickets, 1)
    assertEquals(figures("bowler-b").maidens, 0)

  test("run rate validates inputs and handles zero legal balls"):
    assertEquals(Statistics.runRate(30, 20), 9.0)
    assertEquals(Statistics.runRate(0, 0), 0.0)
    intercept[IllegalArgumentException](Statistics.runRate(-1, 6))
