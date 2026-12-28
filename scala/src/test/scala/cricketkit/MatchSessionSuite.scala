package cricketkit

import munit.FunSuite

class MatchSessionSuite extends FunSuite:
  private val india = Team("ind", "India")
  private val australia = Team("aus", "Australia")

  test("session records deliveries and closes innings"):
    val session = MatchSession(Match("m1", india, australia, MatchFormat.T20))
    session.startInnings("ind")
    session.record(Delivery(batterRuns = 4))
    assertEquals(session.currentInnings.map(_.runs), Some(4))
    assertEquals(session.currentInnings.map(_.legalBalls), Some(1))
    session.closeInnings()
    assertEquals(session.currentInnings, None)

  test("session rejects unknown teams and delivery outside innings"):
    val session = MatchSession(Match("m2", india, australia, MatchFormat.ODI))
    intercept[IllegalArgumentException](session.record(Delivery()))
    intercept[IllegalArgumentException](session.startInnings("eng"))

  test("limited overs matches have two innings"):
    val session = MatchSession(Match("m3", india, australia, MatchFormat.T20))
    session.startInnings("ind")
    session.closeInnings()
    session.startInnings("aus")
    session.closeInnings()
    intercept[IllegalArgumentException](session.startInnings("ind"))

  test("Test matches support a follow-on"):
    val session = MatchSession(Match("m4", india, australia, MatchFormat.Test))
    session.startInnings("ind")
    session.closeInnings()
    session.startInnings("aus")
    session.closeInnings()
    intercept[IllegalArgumentException](session.startInnings("aus"))
    session.startInnings("aus", followOn = true)
    assertEquals(session.battingTeamIds, Vector("ind", "aus", "aus"))

  test("match completion requires closed innings and valid result"):
    val session = MatchSession(Match("m5", india, australia, MatchFormat.T20))
    session.startInnings("ind")
    val result = MatchResult(MatchResultType.Win, Some("ind"), marginRuns = 6)
    intercept[IllegalArgumentException](session.complete(result))
    session.closeInnings()
    val completed = session.complete(result)
    assertEquals(completed.status, MatchStatus.Completed)
    assertEquals(session.completedMatch, Some(completed))
    intercept[IllegalArgumentException](session.startInnings("aus"))


  test("limited-overs bowling allocation is one fifth of the innings") {
    val session = MatchSession(Match("m6", india, australia, MatchFormat.T20))
    session.startInnings("ind", maxOvers = Some(10))
    for (bowler <- Seq("a", "b", "a", "b")) {
      for (_ <- 1 to 6) session.record(Delivery(bowlerId = Some(bowler)))
    }
    intercept[IllegalArgumentException] {
      session.record(Delivery(bowlerId = Some("a")))
    }
  }

  test("a bowler cannot bowl consecutive overs") {
    val session = MatchSession(Match("m7", india, australia, MatchFormat.T20))
    session.startInnings("ind")
    for (_ <- 1 to 6) session.record(Delivery(bowlerId = Some("a")))
    intercept[IllegalArgumentException] {
      session.record(Delivery(bowlerId = Some("a")))
    }
    session.record(Delivery(extras = Extras(wides = 1), bowlerId = Some("b")))
    session.record(Delivery(bowlerId = Some("b")))
  }


  test("Test innings do not impose a limited-overs bowler cap") {
    val session = MatchSession(Match("m8", india, australia, MatchFormat.Test))
    session.startInnings("ind", maxOvers = Some(10))
    for (over <- 0 until 3) {
      val bowler = if (over % 2 == 0) "a" else "b"
      for (_ <- 1 to 6) session.record(Delivery(bowlerId = Some(bowler)))
    }
    assertEquals(session.currentInnings.map(_.legalBalls), Some(18))
  }
