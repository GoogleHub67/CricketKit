//> using dep org.scalameta::munit:1.3.7

package cricketkit

import munit.FunSuite

class MatchSuite extends FunSuite:
  private val india = Team("ind", "India", Vector(Player("p1", "Player One")))
  private val australia = Team("aus", "Australia")

  test("formats expose scheduled over limits"):
    assertEquals(MatchFormat.Test.scheduledOvers, None)
    assertEquals(MatchFormat.ODI.scheduledOvers, Some(50))
    assertEquals(MatchFormat.T20.scheduledOvers, Some(20))
    assertEquals(MatchFormat.T10.scheduledOvers, Some(10))

  test("a match stores teams, format, and toss"):
    val toss = Toss("ind", TossDecision.Bowl)
    val matchInfo = Match("match-1", india, australia, MatchFormat.T20, toss = Some(toss))
    assertEquals(matchInfo.toss, Some(toss))
    assertEquals(matchInfo.status, MatchStatus.Scheduled)

  test("a toss winner must be one of the match teams"):
    intercept[IllegalArgumentException] {
      Match(
        "match-2",
        india,
        australia,
        MatchFormat.ODI,
        toss = Some(Toss("eng", TossDecision.Bat))
      )
    }

  test("teams reject duplicate player IDs"):
    val player = Player("p1", "Player One")
    intercept[IllegalArgumentException] {
      Team("ind", "India", Vector(player, player))
    }

  test("matches reject identical teams"):
    intercept[IllegalArgumentException] {
      Match("match-3", india, india, MatchFormat.Test)
    }

  test("match officials can be assigned to roles"):
    val officials = MatchOfficials(
      onFieldUmpire1 = Some("Umpire One"),
      onFieldUmpire2 = Some("Umpire Two"),
      thirdUmpire = Some("Third Umpire"),
      matchReferee = Some("Match Referee")
    )
    val matchInfo = Match(
      "match-officials",
      india,
      australia,
      MatchFormat.ODI,
      officials = Some(officials)
    )
    assertEquals(matchInfo.officials, Some(officials))
    assertEquals(matchInfo.officials.flatMap(_.reserveUmpire), None)

  test("match officials reject blank role names"):
    intercept[IllegalArgumentException] {
      MatchOfficials(onFieldUmpire1 = Some(" "))
    }
