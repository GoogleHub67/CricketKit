package cricketkit

import munit.FunSuite

class BackendSuite extends FunSuite:
  private val teamA = Team("a", "Alpha", Vector.tabulate(11)(i => Player(s"a$i", s"A $i")))
  private val teamB = Team("b", "Beta", Vector.tabulate(11)(i => Player(s"b$i", s"B $i")))
  private val xiA = PlayingXI("a", teamA.players.map(_.playerId), "a0", "a1")
  private val xiB = PlayingXI("b", teamB.players.map(_.playerId), "b0", "b1")

  test("venue requires complete location"):
    assertEquals(Venue("Ground", "Delhi", "India").country, "India")
    intercept[IllegalArgumentException](Venue("Ground", "", "India"))

  test("playing XI requires eleven unique players and valid roles"):
    assertEquals(xiA.playerIds.size, 11)
    intercept[IllegalArgumentException](PlayingXI("a", Vector("p1"), "p1", "p1"))
    intercept[IllegalArgumentException](
      PlayingXI("a", Vector.fill(11)("p1"), "p1", "p1")
    )
    intercept[IllegalArgumentException](
      PlayingXI("a", teamA.players.map(_.playerId), "outside", "a1")
    )

  test("match accepts structured venue and both lineups"):
    val matchInfo = Match(
      "m1", teamA, teamB, MatchFormat.T20,
      venueDetails = Some(Venue("Ground", "Delhi", "India")),
      lineups = Vector(xiA, xiB)
    )
    assertEquals(matchInfo.lineups.size, 2)

  test("match rejects incomplete lineups"):
    intercept[IllegalArgumentException](
      Match("m2", teamA, teamB, MatchFormat.T20, lineups = Vector(xiA))
    )

  test("win result requires a winner and exactly one margin"):
    assertEquals(MatchResult(MatchResultType.Win, Some("a"), marginRuns = 8).winnerTeamId, Some("a"))
    intercept[IllegalArgumentException](MatchResult(MatchResultType.Win))
    intercept[IllegalArgumentException](
      MatchResult(MatchResultType.Win, Some("a"), marginRuns = 8, marginWickets = 2)
    )
    intercept[IllegalArgumentException](
      MatchResult(MatchResultType.Tie, Some("a"))
    )

  test("completed match requires a result from one of its teams"):
    val result = MatchResult(MatchResultType.Win, Some("a"), marginWickets = 4)
    assertEquals(
      Match("m3", teamA, teamB, MatchFormat.T20,
        status = MatchStatus.Completed, result = Some(result)).result,
      Some(result)
    )
    intercept[IllegalArgumentException](
      Match("m4", teamA, teamB, MatchFormat.T20, status = MatchStatus.Completed)
    )
    intercept[IllegalArgumentException](
      Match("m5", teamA, teamB, MatchFormat.T20,
        status = MatchStatus.Completed,
        result = Some(MatchResult(MatchResultType.Win, Some("outside"), marginRuns = 2)))
    )

  test("extras enforce mutually exclusive combinations"):
    intercept[IllegalArgumentException](Extras(wides = 1, noBalls = 1))
    intercept[IllegalArgumentException](Extras(byes = 1, legByes = 1))
    assertEquals(Extras(noBalls = 1, byes = 2).total, 3)

  test("delivery validates runs, player identity, and run-out crossing"):
    assertEquals(Delivery(batterRuns = 4).totalRuns, 4)
    intercept[IllegalArgumentException](Delivery(batterRuns = -1))
    intercept[IllegalArgumentException](Delivery(strikerId = Some("p"), nonStrikerId = Some("p")))
    intercept[IllegalArgumentException](Delivery(battersCrossed = true))

  test("delivery legality and innings totals include extras correctly"):
    val first = Delivery(batterRuns = 4)
    val wide = Delivery(extras = Extras(wides = 1))
    val noBall = Delivery(extras = Extras(noBalls = 1, byes = 2))
    val totals = InningsTotals().record(first).record(wide).record(noBall)
    assertEquals(totals.runs, 8)
    assertEquals(totals.legalBalls, 1)
    assertEquals(totals.overs, "0.1")

  test("dismissal attribution follows bowler-credit rules"):
    val bowled = Dismissal(DismissalType.Bowled, "batter")
    val runOut = Dismissal(DismissalType.RunOut, "batter")
    assert(bowled.countsAsBowlerWicket)
    assert(!runOut.countsAsBowlerWicket)
    intercept[IllegalArgumentException](Dismissal(DismissalType.Caught, "batter"))
    intercept[IllegalArgumentException](
      Delivery(extras = Extras(noBalls = 1), dismissal = Some(bowled))
    )

  test("generic wicket events increment innings wickets"):
    val totals = InningsTotals().record(Delivery(wicket = true))
    assertEquals(totals.wickets, 1)


  test("run-out scoring retains completed runs and excludes the run in progress"):
    val details = RunOutDetails(completedRuns = 1, crossedAtDismissal = true)
    val delivery = Delivery(
      batterRuns = 1,
      dismissal = Some(Dismissal(DismissalType.RunOut, "a")),
      strikerId = Some("a"),
      nonStrikerId = Some("b"),
      runOut = Some(details)
    )
    assertEquals(delivery.totalRuns, 1)
    assertEquals(RunOutRules.notOutBatterEnd("bowler", "striker", crossedAtDismissal = false), "bowler")
    assertEquals(RunOutRules.notOutBatterEnd("bowler", "striker", crossedAtDismissal = true), "striker")

  test("run-out rejects a ball that has not contacted a fielder"):
    intercept[IllegalArgumentException](
      RunOutDetails(0, crossedAtDismissal = false, ballTouchedFielder = false)
    )

  test("no-ball wicketkeeper-only exception is not a run-out"):
    intercept[IllegalArgumentException](
      Delivery(
        extras = Extras(noBalls = 1),
        dismissal = Some(Dismissal(DismissalType.RunOut, "a")),
        strikerId = Some("a"),
        runOut = Some(RunOutDetails(
          0, crossedAtDismissal = false, strikerAttemptingRun = false, wicketkeeperOnly = true
        ))
      )
    )

  test("obstructing the field disallows runs when a catch is prevented"):
    val delivery = Delivery(
      batterRuns = 2,
      dismissal = Some(Dismissal(DismissalType.ObstructingField, "a")),
      strikerId = Some("a"),
      obstructionPreventedCatch = true,
      obstructionNotOutEnd = Some("striker")
    )
    assertEquals(delivery.totalRuns, 0)

  test("striker-only dismissals reject a non-striker"):
    intercept[IllegalArgumentException](
      InningsTotals().record(Delivery(
        dismissal = Some(Dismissal(DismissalType.Bowled, "b")),
        strikerId = Some("a"),
        nonStrikerId = Some("b")
      ))
    )

  test("Law 38.3 pre-delivery dismissal increments wicket without a ball"):
    val session = MatchSession(Match("m9", teamA, teamB, MatchFormat.T20))
    session.startInnings("a")
    session.recordPreDeliveryRunOut(PreDeliveryRunOut(
      "non-striker", leftBeforeArmHighPoint = true,
      wicketBrokenByBowler = true, ballDelivered = false
    ))
    assertEquals(session.currentInnings.map(_.wickets), Some(1))
    assertEquals(session.currentInnings.map(_.legalBalls), Some(0))


  test("dismissals score only the runs permitted by the Laws"):
    val bowled = Delivery(
      batterRuns = 4,
      dismissal = Some(Dismissal(DismissalType.Bowled, "striker")),
      strikerId = Some("striker")
    )
    assertEquals(bowled.totalRuns, 0)
    val runOut = Delivery(
      batterRuns = 1,
      extras = Extras(noBalls = 1),
      dismissal = Some(Dismissal(DismissalType.RunOut, "striker")),
      strikerId = Some("striker"),
      runOut = Some(RunOutDetails(1, crossedAtDismissal = true))
    )
    assertEquals(runOut.totalRuns, 2)


  test("No-ball wicketkeeper exception does not protect a non-striker run-out"):
    val delivery = Delivery(
      extras = Extras(noBalls = 1),
      strikerId = Some("striker"),
      nonStrikerId = Some("runner"),
      dismissal = Some(Dismissal(DismissalType.RunOut, "runner")),
      runOut = Some(RunOutDetails(
        0, crossedAtDismissal = false, strikerAttemptingRun = false, wicketkeeperOnly = true
      ))
    )
    assertEquals(delivery.totalRuns, 1)


  test("Law 38.3 rejects a wicket broken after the timing window"):
    intercept[IllegalArgumentException](
      PreDeliveryRunOut(
        "runner",
        leftBeforeArmHighPoint = true,
        wicketBrokenByBowler = true,
        ballDelivered = false,
        wicketBrokenBeforeArmHighPoint = false
      )
    )
