package cricketkit

enum MatchFormat(val scheduledOvers: Option[Int]):
  case Test extends MatchFormat(None)
  case ODI extends MatchFormat(Some(50))
  case T20 extends MatchFormat(Some(20))
  case T10 extends MatchFormat(Some(10))

enum TossDecision:
  case Bat, Bowl

enum MatchStatus:
  case Scheduled, InProgress, Completed, Abandoned

enum MatchResultType:
  case Win, Tie, Draw, NoResult

final case class Venue(name: String, city: String, country: String, venueId: Option[String] = None):
  require(name.trim.nonEmpty, "Venue name cannot be empty")
  require(city.trim.nonEmpty, "Venue city cannot be empty")
  require(country.trim.nonEmpty, "Venue country cannot be empty")
  require(venueId.forall(_.trim.nonEmpty), "Venue ID cannot be empty when provided")

final case class Team(
    teamId: String,
    name: String,
    players: Vector[Player] = Vector.empty
):
  require(teamId.trim.nonEmpty, "Team ID cannot be empty")
  require(name.trim.nonEmpty, "Team name cannot be empty")
  require(players.map(_.playerId).distinct.size == players.size,
    "A team cannot contain duplicate player IDs")

final case class PlayingXI(
    teamId: String,
    playerIds: Vector[String],
    captainId: String,
    wicketkeeperId: String
):
  require(teamId.trim.nonEmpty, "Line-up team ID cannot be empty")
  require(playerIds.size == 11, "A playing XI must contain exactly 11 players")
  require(playerIds.forall(_.trim.nonEmpty), "Line-up player IDs cannot be empty")
  require(playerIds.distinct.size == 11, "A playing XI cannot contain duplicate players")
  require(playerIds.contains(captainId), "Captain must be included in the playing XI")
  require(playerIds.contains(wicketkeeperId), "Wicketkeeper must be included in the playing XI")

final case class Toss(winnerTeamId: String, decision: TossDecision):
  require(winnerTeamId.trim.nonEmpty, "Toss winner team ID cannot be empty")

final case class MatchOfficials(
    onFieldUmpire1: Option[String] = None,
    onFieldUmpire2: Option[String] = None,
    thirdUmpire: Option[String] = None,
    reserveUmpire: Option[String] = None,
    matchReferee: Option[String] = None
):
  require(onFieldUmpire1.forall(_.trim.nonEmpty), "On-field umpire 1 must be non-empty when provided")
  require(onFieldUmpire2.forall(_.trim.nonEmpty), "On-field umpire 2 must be non-empty when provided")
  require(thirdUmpire.forall(_.trim.nonEmpty), "Third umpire must be non-empty when provided")
  require(reserveUmpire.forall(_.trim.nonEmpty), "Reserve umpire must be non-empty when provided")
  require(matchReferee.forall(_.trim.nonEmpty), "Match referee must be non-empty when provided")

final case class MatchResult(
    resultType: MatchResultType,
    winnerTeamId: Option[String] = None,
    marginRuns: Int = 0,
    marginWickets: Int = 0,
    description: Option[String] = None
):
  require(marginRuns >= 0 && marginWickets >= 0, "Result margins cannot be negative")
  require(!(marginRuns > 0 && marginWickets > 0), "A result cannot have both run and wicket margins")
  if resultType == MatchResultType.Win then
    require(winnerTeamId.exists(_.trim.nonEmpty), "A win must identify its winning team")
    require((marginRuns > 0) != (marginWickets > 0), "A win must specify exactly one positive margin")
  else
    require(winnerTeamId.isEmpty && marginRuns == 0 && marginWickets == 0,
      "Tie, draw, and no-result outcomes cannot have a winner or margin")
  require(description.forall(_.trim.nonEmpty), "Result description cannot be blank when provided")

final case class Match(
    matchId: String,
    teamA: Team,
    teamB: Team,
    format: MatchFormat,
    venue: Option[String] = None,
    scheduledDate: Option[String] = None,
    toss: Option[Toss] = None,
    status: MatchStatus = MatchStatus.Scheduled,
    officials: Option[MatchOfficials] = None,
    venueDetails: Option[Venue] = None,
    lineups: Vector[PlayingXI] = Vector.empty,
    result: Option[MatchResult] = None
):
  require(matchId.trim.nonEmpty, "Match ID cannot be empty")
  require(teamA.teamId != teamB.teamId, "A match must have two different teams")
  require(!teamA.name.equalsIgnoreCase(teamB.name),
    "A match must have two differently named teams")
  require(venue.forall(_.trim.nonEmpty), "Venue must be non-empty when provided")
  require(scheduledDate.forall(_.trim.nonEmpty),
    "Scheduled date must be non-empty when provided")
  require(toss.forall(t => Set(teamA.teamId, teamB.teamId).contains(t.winnerTeamId)),
    "Toss winner must be one of the match teams")
  if lineups.nonEmpty then
    require(lineups.size == 2 && lineups.map(_.teamId).toSet == Set(teamA.teamId, teamB.teamId),
      "A complete match line-up must contain one XI for each match team")
    val rosters = Map(
      teamA.teamId -> teamA.players.map(_.playerId).toSet,
      teamB.teamId -> teamB.players.map(_.playerId).toSet
    )
    lineups.foreach { lineup =>
      val roster = rosters(lineup.teamId)
      require(roster.isEmpty || lineup.playerIds.toSet.subsetOf(roster),
        "Every selected player must belong to that team's roster")
    }
  if result.nonEmpty then
    require(status == MatchStatus.Completed, "A match result requires completed match status")
    require(result.flatMap(_.winnerTeamId).forall(id => Set(teamA.teamId, teamB.teamId).contains(id)),
      "Winning team must be one of the match teams")
  require(status != MatchStatus.Completed || result.nonEmpty,
    "A completed match must have a result")
