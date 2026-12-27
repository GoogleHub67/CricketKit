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

final case class Team(
    teamId: String,
    name: String,
    players: Vector[Player] = Vector.empty
):
  require(teamId.trim.nonEmpty, "Team ID cannot be empty")
  require(name.trim.nonEmpty, "Team name cannot be empty")
  require(players.map(_.playerId).distinct.size == players.size,
    "A team cannot contain duplicate player IDs")

final case class Toss(
    winnerTeamId: String,
    decision: TossDecision
):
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

final case class Match(
    matchId: String,
    teamA: Team,
    teamB: Team,
    format: MatchFormat,
    venue: Option[String] = None,
    scheduledDate: Option[String] = None,
    toss: Option[Toss] = None,
    status: MatchStatus = MatchStatus.Scheduled,
    officials: Option[MatchOfficials] = None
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
