package cricketkit

import java.nio.file.Files
import munit.FunSuite
import ujson.*

final class PythonBridgeSuite extends FunSuite:
  test("Scala client creates, scores, and resumes a match through Python and SQLite"):
    val database = Files.createTempFile("cricketkit-bridge-", ".sqlite3")
    Files.deleteIfExists(database)
    val playersA = Arr.from((1 to 11).map(i => Str(s"A$i")))
    val playersB = Arr.from((1 to 11).map(i => Str(s"B$i")))

    val created = {
      val client = new PythonBridge(database)
      try
        val ping = client.ping()
        assertEquals(ping("engine").str, "python")
        client.request(Obj(
          "command" -> "create_match",
          "team_a_name" -> "Falcons",
          "team_b_name" -> "Tigers",
          "team_a_players" -> playersA,
          "team_b_players" -> playersB,
          "format" -> "t20",
          "toss_winner" -> "team-a",
          "toss_decision" -> "bat"
        ))
      finally client.close()
    }
    val matchId = created("match_id").str

    val reopened = new PythonBridge(database)
    try
      reopened.request(Obj(
        "command" -> "start_innings", "match_id" -> matchId,
        "batting_team_id" -> "team-a", "striker_id" -> "a-1",
        "non_striker_id" -> "a-2", "max_overs" -> 20
      ))
      val scored = reopened.request(Obj(
        "command" -> "delivery", "match_id" -> matchId,
        "batter_runs" -> 4, "bowler_id" -> "b-1"
      ))
      assertEquals(scored("innings")(0)("runs").num, 4.0)
      assert(scored("innings")(0)("analytics")("overs").arr.nonEmpty)
      assert(scored("innings")(0)("analytics")("bowling_spells").arr.nonEmpty)
      assert(scored("player_of_match").arr.exists(row => row("player_id").str == "a-1"))
    finally reopened.close()

    val resumed = new PythonBridge(database)
    try
      val snapshot = resumed.request(Obj("command" -> "open_match", "match_id" -> matchId))
      assertEquals(snapshot("innings")(0)("runs").num, 4.0)
      assertEquals(snapshot("innings")(0)("legal_balls").num, 1.0)
      assert(snapshot("can_undo").bool)
      val undone = resumed.request(Obj("command" -> "undo", "match_id" -> matchId))
      assertEquals(undone("innings")(0)("runs").num, 0.0)
    finally resumed.close()
    Files.deleteIfExists(database)
