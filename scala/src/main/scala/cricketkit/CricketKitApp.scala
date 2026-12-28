package cricketkit

import java.awt.{BorderLayout, Dimension, Font, GridLayout}
import java.awt.event.{ActionEvent, ActionListener}
import java.io.{ObjectInputStream, ObjectOutputStream}
import java.nio.charset.StandardCharsets
import java.nio.file.{Files, Path, Paths, StandardOpenOption}
import java.time.LocalDate
import java.util.Base64
import javax.swing.*
import javax.swing.border.EmptyBorder
import scala.collection.mutable

/** Native Swing desktop scorer. Uses only the JDK and the Scala cricket domain. */
object CricketKitApp {
  def main(args: Array[String]): Unit = SwingUtilities.invokeLater(() => new CricketKitApp().show())
}

private final case class Ball(
    batterRuns: Int,
    extras: Extras,
    dismissal: Option[DismissalType],
    dismissedPlayer: Option[String],
    fielder: Option[String],
    bowler: String,
    striker: String,
    nonStriker: String,
    runOut: Option[RunOutDetails] = None,
    obstructionPreventedCatch: Boolean = false,
    obstructionNotOutEnd: Option[String] = None,
    battersCrossed: Boolean = false,
    runningRuns: Int = 0
) {
  private def penaltyRuns: Int = extras.wides + extras.noBalls + extras.penaltyRuns
  def total: Int = dismissal match {
    case Some(DismissalType.RunOut) => runOut.map(_.completedRuns).getOrElse(batterRuns + extras.byes + extras.legByes + runningRuns) + penaltyRuns
    case Some(DismissalType.ObstructingField) =>
      if (obstructionPreventedCatch) penaltyRuns else batterRuns + extras.byes + extras.legByes + runningRuns + penaltyRuns
    case Some(_) => penaltyRuns
    case None => batterRuns + extras.total + runningRuns
  }
  def creditedBatterRuns: Int = dismissal match {
    case Some(DismissalType.RunOut) => batterRuns
    case Some(DismissalType.ObstructingField) => if (obstructionPreventedCatch) 0 else batterRuns
    case Some(_) => 0
    case None => batterRuns
  }
  def completedRunningRuns: Int = dismissal match {
    case Some(DismissalType.RunOut) => runOut.map(_.completedRuns).getOrElse(batterRuns + extras.byes + extras.legByes + runningRuns)
    case Some(DismissalType.ObstructingField) => if (obstructionPreventedCatch) 0 else batterRuns + extras.byes + extras.legByes + runningRuns
    case Some(_) => 0
    case None => batterRuns + extras.byes + extras.legByes + runningRuns
  }
  def legal: Boolean = extras.wides == 0 && extras.noBalls == 0
  def wicket: Boolean = dismissal.nonEmpty
  def label: String = {
    val extraText =
      if (extras.wides > 0) s" wd+${extras.wides}"
      else if (extras.noBalls > 0) s" nb+${extras.noBalls}"
      else if (extras.byes > 0) s" b+${extras.byes}"
      else if (extras.legByes > 0) s" lb+${extras.legByes}"
      else ""
    s"${batterRuns}${extraText}${if (wicket) " W" else ""}"
  }
}

private final case class InningsData(
    battingTeam: String,
    striker: String,
    nonStriker: String,
    bowler: String,
    maxOvers: Int,
    balls: Vector[Ball] = Vector.empty,
    dismissed: Set[String] = Set.empty,
    closed: Boolean = false,
    limitedOvers: Boolean = true,
    preDeliveryWickets: Int = 0
) {
  def runs: Int = balls.map(_.total).sum
  def wickets: Int = balls.count(_.wicket) + preDeliveryWickets
  def legalBalls: Int = balls.count(_.legal)
  def overs: String = s"${legalBalls / 6}.${legalBalls % 6}"
  def runRate: Double = if (legalBalls == 0) 0.0 else runs.toDouble * 6 / legalBalls
  def overComplete: Boolean = legalBalls > 0 && legalBalls % 6 == 0
  def allOut: Boolean = wickets >= 10
  def maxReached: Boolean = maxOvers > 0 && legalBalls >= maxOvers * 6
  def maxBowlerOvers: Option[Int] =
    if !limitedOvers || maxOvers <= 0 then None else Some(math.max(1, (maxOvers + 4) / 5))
}

private final case class MatchData(
    teamA: Team,
    teamB: Team,
    format: MatchFormat,
    venue: String,
    tossWinner: String,
    tossDecision: String,
    var innings: Vector[InningsData] = Vector.empty,
    var resultDescription: String = ""
) {
  def team(id: String): Team = if (teamA.teamId == id) teamA else teamB
  def opponent(id: String): Team = if (teamA.teamId == id) teamB else teamA
}

private[cricketkit] final class CricketKitApp {
  private val frame = new JFrame("CricketKit | Match Centre")
  private val databaseDir = Paths.get(System.getProperty("user.home"), ".cricketkit")
  private val historyFile = databaseDir.resolve("scala-match-history.tsv")
  private val activeMatchFile = databaseDir.resolve("active-match.bin")
  private var activeMatch: Option[MatchData] = None
  private var undoStack = List.empty[Vector[InningsData]]
  private val status = new JLabel("Ready to score.")
  private val scoreTitle = new JLabel("No match in progress")
  private val scoreDetails = new JLabel("Create a match to begin.")
  private val overText = new JTextArea(4, 36)
  private val historyModel = new DefaultListModel[String]()
  private val historyList = new JList[String](historyModel)
  private val scorecardModel = new DefaultListModel[String]()
  private val scorecardList = new JList[String](scorecardModel)
  private val strikerLabel = new JLabel("Striker: —")
  private val nonStrikerLabel = new JLabel("Non-striker: —")
  private val bowlerLabel = new JLabel("Bowler: —")
  private val runButtons = new JPanel(new GridLayout(1, 6, 6, 6))
  private val deliveryPanel = new JPanel()
  private var inningsHeading = new JLabel("Live scoring")

  private[cricketkit] def frameForAutomation: JFrame = frame

  private[cricketkit] def showForAutomation(): Unit = show()

  def show(): Unit = {
    frame.setDefaultCloseOperation(WindowConstants.EXIT_ON_CLOSE)
    frame.setMinimumSize(new Dimension(1000, 720))
    frame.setSize(1180, 820)
    frame.setLocationRelativeTo(null)
    frame.setContentPane(buildHome())
    frame.setVisible(true)
  }

  private def buildHome(): JPanel = {
    val root = new JPanel(new BorderLayout(12, 12))
    root.setBorder(new EmptyBorder(22, 24, 18, 24))
    val header = new JPanel(new BorderLayout())
    val title = new JLabel("CRICKETKIT")
    title.setFont(new Font("SansSerif", Font.BOLD, 28))
    header.add(title, BorderLayout.WEST)
    header.add(new JLabel("OFFLINE MATCH CENTRE  •  SCALA EDITION"), BorderLayout.EAST)
    root.add(header, BorderLayout.NORTH)

    val center = new JPanel(new GridLayout(1, 2, 18, 0))
    val left = new JPanel()
    left.setLayout(new BoxLayout(left, BoxLayout.Y_AXIS))
    val intro = new JLabel("<html><h1>Score the game.<br/>Not the spreadsheet.</h1><p>Native desktop scoring, local history and proper scorecards.</p></html>")
    left.add(intro)
    left.add(Box.createVerticalStrut(20))
    val create = new JButton("＋  Create new match")
    create.setName("create-match")
    create.setAlignmentX(0f)
    create.addActionListener(_ => showSetup())
    left.add(create)
    left.add(Box.createVerticalStrut(10))
    val resume = new JButton("▶  Resume saved match")
    resume.setName("resume-match")
    resume.setAlignmentX(0f)
    resume.addActionListener(_ => resumeSavedMatch())
    left.add(resume)
    left.add(Box.createVerticalStrut(10))
    val openHistory = new JButton("↻  Refresh match history")
    openHistory.setName("refresh-history")
    openHistory.setAlignmentX(0f)
    openHistory.addActionListener(_ => refreshHistory())
    left.add(openHistory)
    left.add(Box.createVerticalStrut(22))
    val historyTitle = new JLabel("RECENT MATCHES")
    historyTitle.setFont(new Font("SansSerif", Font.BOLD, 13))
    left.add(historyTitle)
    historyList.setVisibleRowCount(10)
    left.add(JScrollPane(historyList))
    center.add(left)

    val right = new JPanel(new BorderLayout(8, 8))
    val featureTitle = new JLabel("MATCH-DAY TOOLKIT")
    featureTitle.setFont(new Font("SansSerif", Font.BOLD, 15))
    right.add(featureTitle, BorderLayout.NORTH)
    val features = new JTextArea(
      "• Match setup: teams, squads, format, toss and venue\n" +
      "• T10, T20, ODI and Test scoring\n" +
      "• Ball-by-ball runs and all common extras\n" +
      "• Wicket entry, fielder attribution and batter replacement\n" +
      "• Bowler changes, strike rotation and over tracking\n" +
      "• Undo, batting/bowling scorecards and over summaries\n" +
      "• Local match history and automatic save"
    )
    features.setEditable(false)
    features.setOpaque(false)
    features.setFont(new Font("SansSerif", Font.PLAIN, 15))
    right.add(features, BorderLayout.CENTER)
    center.add(right)
    root.add(center, BorderLayout.CENTER)
    root.add(status, BorderLayout.SOUTH)
    refreshHistory()
    root
  }

  private def textField(value: String = ""): JTextField = new JTextField(value, 18)
  private def labeled(label: String, component: java.awt.Component): JPanel = {
    val p = new JPanel(new BorderLayout(4, 4))
    p.add(new JLabel(label), BorderLayout.NORTH)
    p.add(component, BorderLayout.CENTER)
    p
  }
  private def playerNames(area: JTextArea): Vector[String] =
    area.getText.split("\\r?\\n").toVector.map(_.trim).filter(_.nonEmpty)

  private def showSetup(): Unit = {
    val teamA = textField("Team A")
    val teamB = textField("Team B")
    val venue = textField()
    val format = new JComboBox[String](Array("T20", "T10", "ODI", "Test"))
    val tossWinner = new JComboBox[String](Array("Team A", "Team B"))
    val tossDecision = new JComboBox[String](Array("Bat", "Bowl"))
    val playersA = new JTextArea((1 to 11).map(i => s"Player A$i").mkString("\n"), 11, 22)
    val playersB = new JTextArea((1 to 11).map(i => s"Player B$i").mkString("\n"), 11, 22)
    val panel = new JPanel(new BorderLayout(8, 8))
    val top = new JPanel(new GridLayout(2, 3, 8, 8))
    top.add(labeled("Team A", teamA)); top.add(labeled("Team B", teamB))
    top.add(labeled("Format", format)); top.add(labeled("Venue (optional)", venue))
    top.add(labeled("Toss winner", tossWinner)); top.add(labeled("Toss decision", tossDecision))
    panel.add(top, BorderLayout.NORTH)
    val squads = new JPanel(new GridLayout(1, 2, 8, 8))
    squads.add(labeled("Team A squad (11 names, one per line)", new JScrollPane(playersA)))
    squads.add(labeled("Team B squad (11 names, one per line)", new JScrollPane(playersB)))
    panel.add(squads, BorderLayout.CENTER)
    val result = JOptionPane.showConfirmDialog(frame, panel, "Create match", JOptionPane.OK_CANCEL_OPTION, JOptionPane.PLAIN_MESSAGE)
    if (result == JOptionPane.OK_OPTION) {
      try {
        val aNames = playerNames(playersA); val bNames = playerNames(playersB)
        require(teamA.getText.trim.nonEmpty && teamB.getText.trim.nonEmpty, "Enter both team names.")
        require(!teamA.getText.trim.equalsIgnoreCase(teamB.getText.trim), "Team names must be different.")
        require(aNames.size == 11 && bNames.size == 11, "Enter exactly 11 player names for each team.")
        require(aNames.map(_.toLowerCase).distinct.size == 11 && bNames.map(_.toLowerCase).distinct.size == 11, "Player names must be unique within each team.")
        val a = Team("team-a", teamA.getText.trim, aNames.zipWithIndex.map((n, i) => Player(s"a-${i+1}", n)))
        val b = Team("team-b", teamB.getText.trim, bNames.zipWithIndex.map((n, i) => Player(s"b-${i+1}", n)))
        val fmt = format.getSelectedItem.toString match {
          case "T10" => MatchFormat.T10
          case "ODI" => MatchFormat.ODI
          case "Test" => MatchFormat.Test
          case _ => MatchFormat.T20
        }
        val winner = if (tossWinner.getSelectedIndex == 0) a.teamId else b.teamId
        activeMatch = Some(MatchData(a, b, fmt, venue.getText.trim, winner, tossDecision.getSelectedItem.toString))
        undoStack = Nil
        val battingFirst = if ((winner == a.teamId && tossDecision.getSelectedIndex == 0) || (winner == b.teamId && tossDecision.getSelectedIndex == 1)) a else b
        val firstBowling = if (battingFirst.teamId == a.teamId) b else a
        startInningsDialog(battingFirst.teamId, firstBowling.teamId)
      } catch {
        case e: IllegalArgumentException => showError(e.getMessage)
      }
    }
  }

  private def startInningsDialog(defaultBatting: String, defaultBowling: String): Unit = {
    val m = activeMatch.get
    val batting = new JComboBox[String](Array(m.teamA, m.teamB).map(t => s"${t.name} [${t.teamId}]"))
    batting.setSelectedIndex(if (defaultBatting == m.teamA.teamId) 0 else 1)
    val batTeam = m.team(defaultBatting)
    val bowlTeam = m.team(defaultBowling)
    val striker = new JComboBox[String](batTeam.players.map(_.name).toArray)
    val nonStriker = new JComboBox[String](batTeam.players.map(_.name).toArray)
    nonStriker.setSelectedIndex(1)
    val bowler = new JComboBox[String](bowlTeam.players.map(_.name).toArray)
    val overs = textField(m.format.scheduledOvers.map(_.toString).getOrElse("0"))
    batting.addActionListener(_ => {
      val selectedTeamId = if (batting.getSelectedIndex == 0) m.teamA.teamId else m.teamB.teamId
      val selectedBattingTeam = m.team(selectedTeamId)
      val selectedBowlingTeam = m.opponent(selectedTeamId)
      striker.setModel(new DefaultComboBoxModel[String](selectedBattingTeam.players.map(_.name).toArray))
      nonStriker.setModel(new DefaultComboBoxModel[String](selectedBattingTeam.players.map(_.name).toArray))
      if (nonStriker.getItemCount > 1) nonStriker.setSelectedIndex(1)
      bowler.setModel(new DefaultComboBoxModel[String](selectedBowlingTeam.players.map(_.name).toArray))
    })
    val panel = new JPanel(new GridLayout(5, 2, 8, 8))
    panel.add(new JLabel("Batting team")); panel.add(batting)
    panel.add(new JLabel("Striker")); panel.add(striker)
    panel.add(new JLabel("Non-striker")); panel.add(nonStriker)
    panel.add(new JLabel("Opening bowler")); panel.add(bowler)
    panel.add(new JLabel("Over limit (0 = unlimited)")); panel.add(overs)
    val result = JOptionPane.showConfirmDialog(frame, panel, "Start innings", JOptionPane.OK_CANCEL_OPTION)
    if (result == JOptionPane.OK_OPTION) {
      try {
        val teamId = if (batting.getSelectedIndex == 0) m.teamA.teamId else m.teamB.teamId
        val selectedBatting = m.team(teamId)
        val selectedBowling = m.opponent(teamId)
        val s = selectedBatting.players.find(_.name == striker.getSelectedItem.toString).get
        val ns = selectedBatting.players.find(_.name == nonStriker.getSelectedItem.toString).get
        require(s.playerId != ns.playerId, "Choose two different opening batters.")
        val b = selectedBowling.players.find(_.name == bowler.getSelectedItem.toString).get
        val max = overs.getText.trim.toInt
        require(max >= 0, "Over limit cannot be negative.")
        require(m.format == MatchFormat.Test || max > 0, "Limited-overs innings must have a positive over limit.")
        require(m.format.scheduledOvers.forall(max <= _), "Innings cannot exceed the format's scheduled overs.")
        val innings = InningsData(teamId, s.name, ns.name, b.name, max, limitedOvers = m.format != MatchFormat.Test)
        m.innings = m.innings :+ innings
        undoStack = Nil
        showScoring()
        persistHistory()
      } catch {
        case e: Exception => showError(Option(e.getMessage).getOrElse("Invalid innings setup."))
      }
    }
  }

  private def showScoring(): Unit = {
    val root = new JPanel(new BorderLayout(12, 12))
    root.setBorder(new EmptyBorder(18, 20, 16, 20))
    val m = activeMatch.get
    val current = m.innings.last
    val header = new JPanel(new BorderLayout())
    val heading = new JLabel(s"${m.teamA.name}  vs  ${m.teamB.name}   •   ${m.format}")
    heading.setFont(new Font("SansSerif", Font.BOLD, 22))
    header.add(heading, BorderLayout.NORTH)
    scoreTitle.setFont(new Font("SansSerif", Font.BOLD, 34))
    scoreDetails.setFont(new Font("SansSerif", Font.PLAIN, 14))
    val scoreBox = new JPanel()
    scoreBox.setLayout(new BoxLayout(scoreBox, BoxLayout.Y_AXIS))
    scoreBox.add(scoreTitle); scoreBox.add(scoreDetails)
    header.add(scoreBox, BorderLayout.CENTER)
    root.add(header, BorderLayout.NORTH)

    val tabs = new JTabbedPane()
    val live = new JPanel(new BorderLayout(10, 10))
    val players = new JPanel(new GridLayout(1, 3, 8, 8))
    players.add(strikerLabel); players.add(nonStrikerLabel); players.add(bowlerLabel)
    live.add(players, BorderLayout.NORTH)
    val scoring = new JPanel()
    scoring.setLayout(new BoxLayout(scoring, BoxLayout.Y_AXIS))
    val runs = new JPanel(new GridLayout(1, 6, 6, 6))
    for (r <- Seq(0, 1, 2, 3, 4, 6)) {
      val button = new JButton(r.toString)
      button.setFont(new Font("SansSerif", Font.BOLD, 18))
      button.addActionListener(_ => recordBall(r, Extras(), None))
      runs.add(button)
    }
    scoring.add(new JLabel("BATTER RUNS"))
    scoring.add(runs)
    val extras = new JPanel(new GridLayout(1, 4, 6, 6))
    Seq(("Wide", Extras(wides = 1)), ("No-ball", Extras(noBalls = 1)), ("Bye", Extras(byes = 1)), ("Leg-bye", Extras(legByes = 1))).foreach { case (label, ex) =>
      val b = new JButton(label)
      b.addActionListener(_ => recordBall(0, ex, None))
      extras.add(b)
    }
    scoring.add(Box.createVerticalStrut(12)); scoring.add(new JLabel("EXTRAS")); scoring.add(extras)
    val actions = new JPanel(new GridLayout(1, 5, 6, 6))
    val wicket = new JButton("Wicket…")
    wicket.addActionListener(_ => wicketDialog())
    val changeBowler = new JButton("Change bowler…")
    changeBowler.addActionListener(_ => bowlerDialog())
    val undoButton = new JButton("Undo last ball")
    undoButton.addActionListener(_ => undo())
    val preDelivery = new JButton("Non-striker leaving early…")
    preDelivery.addActionListener(_ => preDeliveryRunOutDialog())
    val close = new JButton("Close innings")
    close.addActionListener(_ => closeInnings())
    actions.add(wicket); actions.add(preDelivery); actions.add(changeBowler); actions.add(undoButton); actions.add(close)
    scoring.add(Box.createVerticalStrut(12)); scoring.add(actions)
    overText.setEditable(false); overText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    scoring.add(Box.createVerticalStrut(12)); scoring.add(new JLabel("OVER-BY-OVER"))
    scoring.add(new JScrollPane(overText))
    live.add(scoring, BorderLayout.CENTER)
    tabs.addTab("Live scoring", live)

    val cardPanel = new JPanel(new BorderLayout())
    cardPanel.add(new JScrollPane(scorecardList), BorderLayout.CENTER)
    val refreshCard = new JButton("Refresh scorecard")
    refreshCard.addActionListener(_ => refreshScorecard())
    cardPanel.add(refreshCard, BorderLayout.SOUTH)
    tabs.addTab("Scorecard", cardPanel)

    val fieldingPanel = new JPanel(new BorderLayout())
    fieldingTextArea.setEditable(false)
    fieldingTextArea.setFont(new Font("Monospaced", Font.PLAIN, 13))
    fieldingPanel.add(new JScrollPane(fieldingTextArea), BorderLayout.CENTER)
    tabs.addTab("Fielding", fieldingPanel)

    val fallPanel = new JPanel(new BorderLayout())
    fallTextArea.setEditable(false)
    fallTextArea.setFont(new Font("Monospaced", Font.PLAIN, 13))
    fallPanel.add(new JScrollPane(fallTextArea), BorderLayout.CENTER)
    tabs.addTab("Fall of wickets", fallPanel)

    val awardsPanel = new JPanel(new BorderLayout())
    awardsTextArea.setEditable(false)
    awardsTextArea.setFont(new Font("Monospaced", Font.PLAIN, 13))
    awardsPanel.add(new JScrollPane(awardsTextArea), BorderLayout.CENTER)
    tabs.addTab("Player of the match", awardsPanel)

    val historyPanel = new JPanel(new BorderLayout())
    val historyRefresh = new JButton("Refresh local history")
    historyRefresh.addActionListener(_ => refreshHistory())
    historyPanel.add(new JScrollPane(historyList), BorderLayout.CENTER)
    historyPanel.add(historyRefresh, BorderLayout.SOUTH)
    tabs.addTab("Match history", historyPanel)

    root.add(tabs, BorderLayout.CENTER)
    root.add(status, BorderLayout.SOUTH)
    frame.setContentPane(root)
    refreshScore()
  }

  private def recordBall(runs: Int, extras: Extras, dismissal: Option[(DismissalType, String, Option[String])]): Unit = {
    val m = activeMatch.get
    val before = m.innings
    val current = m.innings.last
    try {
      val wicket = dismissal.map(_._2)
      val dismissalType = dismissal.map(_._1)
      if (extras.byes > 0 || extras.legByes > 0) require(runs == 0, "Byes and leg-byes cannot be combined with batter runs.")
      if (current.overComplete && current.balls.lastOption.exists(ball => ball.legal && ball.bowler == current.bowler))
        throw new IllegalArgumentException("A bowler cannot bowl consecutive overs. Select a different bowler.")
      val legalByBowler = current.balls.count(b => b.bowler == current.bowler && b.legal)
      current.maxBowlerOvers.foreach { limit =>
        require(legalByBowler < limit * 6,
          s"Bowler has reached the maximum allocation of $limit overs.")
      }
      val runningRuns = if (extras.wides > 0) {
        val entered = JOptionPane.showInputDialog(frame, "Completed runs by running, excluding the Wide penalty:", "Wide", JOptionPane.QUESTION_MESSAGE)
        if (entered == null) return
        entered.trim.toInt
      } else 0
      require(runningRuns >= 0, "Running runs cannot be negative.")
      var runOutDetails: Option[RunOutDetails] = None
      var obstructionPreventedCatch = false
      var obstructionCrossed = false
      var obstructionNotOutEnd: Option[String] = None
      if (dismissalType.exists(Set(DismissalType.Bowled, DismissalType.Caught, DismissalType.Lbw, DismissalType.Stumped, DismissalType.HitWicket, DismissalType.HitBallTwice).contains) && !dismissal.exists(_._2 == current.striker))
        throw new IllegalArgumentException("This dismissal type can only dismiss the striker.")
      if (dismissalType.contains(DismissalType.RunOut)) {
        val crossed = JOptionPane.showConfirmDialog(frame, "Had the batters crossed when the wicket was broken?", "Run out", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
        val touched = JOptionPane.showConfirmDialog(frame, "Had the delivered ball contacted a fielder before the wicket was broken?", "Run out", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
        val keeperOnly = extras.noBalls > 0 && wicket.contains(current.striker) &&
          JOptionPane.showConfirmDialog(frame, "Was the wicket broken by the wicket-keeper alone, without another fielder intervening?", "No-ball exception", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
        val attempting = !keeperOnly || JOptionPane.showConfirmDialog(frame, "Was the striker attempting a run?", "No-ball exception", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
        runOutDetails = Some(RunOutDetails(runs + extras.byes + extras.legByes + runningRuns, crossed, touched, attempting, keeperOnly))
      }
      if (dismissalType.contains(DismissalType.ObstructingField)) {
        obstructionCrossed = JOptionPane.showConfirmDialog(frame, "Had the batters crossed at the instant of the obstruction?", "Obstructing the field", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
        obstructionPreventedCatch = JOptionPane.showConfirmDialog(frame, "Did the obstruction prevent the striker being caught?", "Obstructing the field", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
        if (obstructionPreventedCatch) {
          val strikerEnd = JOptionPane.showConfirmDialog(frame, "Did the fielding captain choose the striker's end for the not-out batter?", "Obstructing the field", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
          obstructionNotOutEnd = Some(if (strikerEnd) "striker" else "non_striker")
        }
      }
      val modelDismissal = dismissal.map { case (kind, player, fielderId) => Dismissal(kind, player, fielderId) }
      val _validated = Delivery(
        batterRuns = runs,
        extras = extras,
        dismissal = modelDismissal,
        strikerId = Some(current.striker),
        nonStrikerId = Some(current.nonStriker),
        bowlerId = Some(current.bowler),
        battersCrossed = runOutDetails.exists(_.crossedAtDismissal) || obstructionCrossed,
        runOut = runOutDetails,
        obstructionPreventedCatch = obstructionPreventedCatch,
        obstructionNotOutEnd = obstructionNotOutEnd,
        runningRuns = Some(runningRuns)
      )
      val ball = Ball(runs, extras, dismissalType, wicket, dismissal.flatMap(_._3), current.bowler, current.striker, current.nonStriker,
        runOutDetails, obstructionPreventedCatch, obstructionNotOutEnd, obstructionCrossed, runningRuns)
      var next = current.copy(balls = current.balls :+ ball)
      if (wicket.nonEmpty) next = next.copy(dismissed = next.dismissed + wicket.get)
      val rotate = ball.completedRunningRuns % 2 == 1
      if (rotate) next = next.copy(striker = next.nonStriker, nonStriker = next.striker)
      if ((dismissalType.contains(DismissalType.RunOut) && runOutDetails.exists(_.crossedAtDismissal)) ||
          (dismissalType.contains(DismissalType.ObstructingField) && obstructionCrossed && !obstructionPreventedCatch))
        next = next.copy(striker = next.nonStriker, nonStriker = next.striker)
      if (ball.legal && next.overComplete) next = next.copy(striker = next.nonStriker, nonStriker = next.striker)
      if (wicket.nonEmpty) {
        val dismissedAtStriker = next.striker == wicket.get
        val dismissedAtNonStriker = next.nonStriker == wicket.get
        val survivor = if (dismissedAtStriker) next.nonStriker else next.striker
        next = if (dismissalType.contains(DismissalType.ObstructingField) && obstructionPreventedCatch) {
          next.copy(
            striker = if (obstructionNotOutEnd.contains("striker")) survivor else "",
            nonStriker = if (obstructionNotOutEnd.contains("non_striker")) survivor else ""
          )
        } else next.copy(
          striker = if (dismissedAtStriker) "" else next.striker,
          nonStriker = if (dismissedAtNonStriker) "" else next.nonStriker
        )
        val team = m.team(current.battingTeam)
        val replacement = team.players.map(_.name).filterNot(n => next.dismissed.contains(n) || n == next.striker || n == next.nonStriker)
        if (replacement.nonEmpty) {
          val replacementEnd =
            if (dismissalType.contains(DismissalType.ObstructingField) && obstructionPreventedCatch)
              obstructionNotOutEnd.get
            else if (dismissedAtStriker) "striker" else "non_striker"
          val selected = JOptionPane.showInputDialog(frame, "Select replacement batter", "Wicket", JOptionPane.PLAIN_MESSAGE, null, replacement.toArray, replacement.head)
          if (selected != null) {
            if (replacementEnd == "striker") next = next.copy(striker = selected.toString)
            else next = next.copy(nonStriker = selected.toString)
          }
        }
      }
      undoStack = before :: undoStack
      m.innings = m.innings.updated(m.innings.size - 1, next)
      persistHistory()
      refreshScore()
      status.setText(s"Recorded: ${ball.label}")
    } catch {
      case e: Exception => showError(Option(e.getMessage).getOrElse("Delivery rejected."))
    }
  }

  private def wicketDialog(): Unit = {
    val current = activeMatch.get.innings.last
    val team = activeMatch.get.team(current.battingTeam)
    val kind = new JComboBox[String](Array("Bowled", "Caught", "LBW", "Run out", "Stumped", "Hit wicket", "Obstructing the field"))
    val batter = new JComboBox[String](Array(current.striker, current.nonStriker))
    val fielder = new JComboBox[String](activeMatch.get.opponent(current.battingTeam).players.map(_.name).toArray)
    val deliveryType = new JComboBox[String](Array("Normal", "Wide", "No-ball"))
    val panel = new JPanel(new GridLayout(4, 2, 8, 8))
    panel.add(new JLabel("Dismissal")); panel.add(kind)
    panel.add(new JLabel("Dismissed batter")); panel.add(batter)
    panel.add(new JLabel("Fielder (if applicable)")); panel.add(fielder)
    panel.add(new JLabel("Delivery type")); panel.add(deliveryType)
    if (JOptionPane.showConfirmDialog(frame, panel, "Record wicket", JOptionPane.OK_CANCEL_OPTION) == JOptionPane.OK_OPTION) {
      val dismissal = kind.getSelectedItem.toString match {
        case "Bowled" => DismissalType.Bowled
        case "Caught" => DismissalType.Caught
        case "LBW" => DismissalType.Lbw
        case "Run out" => DismissalType.RunOut
        case "Stumped" => DismissalType.Stumped
        case "Hit wicket" => DismissalType.HitWicket
        case _ => DismissalType.ObstructingField
      }
      val f = if (Set(DismissalType.Caught, DismissalType.Stumped, DismissalType.RunOut).contains(dismissal)) Some(fielder.getSelectedItem.toString) else None
      val extras = deliveryType.getSelectedItem.toString match {
        case "Wide" => Extras(wides = 1)
        case "No-ball" => Extras(noBalls = 1)
        case _ => Extras()
      }
      recordBall(0, extras, Some((dismissal, batter.getSelectedItem.toString, f)))
    }
  }

  private def preDeliveryRunOutDialog(): Unit = {
    val current = activeMatch.get.innings.last
    if (current.nonStriker.isEmpty) { showError("There is no active non-striker."); return }
    val leftEarly = JOptionPane.showConfirmDialog(frame,
      "Was the non-striker out of their ground before the bowler's arm reached its highest point?",
      "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
    if (!leftEarly) return
    val wicketBroken = JOptionPane.showConfirmDialog(frame,
      "Did the bowler break the non-striker's wicket while holding or throwing the ball?",
      "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
    if (!wicketBroken) return
    val brokenInWindow = JOptionPane.showConfirmDialog(frame,
      "Was the wicket broken before the bowler's arm reached its highest point?",
      "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
    if (!brokenInWindow) return
    val delivered = JOptionPane.showConfirmDialog(frame, "Was the ball subsequently delivered?", "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
    val appealed = JOptionPane.showConfirmDialog(frame, "Was an appeal made?", "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
    if (!appealed) { JOptionPane.showMessageDialog(frame, "No dismissal recorded. If the ball was delivered, record it normally; if not, apply the Dead ball procedure."); return }
    try {
      val event = PreDeliveryRunOut(
        current.nonStriker,
        leftBeforeArmHighPoint = true,
        wicketBrokenByBowler = true,
        ballDelivered = delivered,
        wicketBrokenBeforeArmHighPoint = true,
        appealed = true
      )
      undoStack = activeMatch.get.innings :: undoStack
      var next = current.copy(
        nonStriker = "",
        dismissed = current.dismissed + current.nonStriker,
        preDeliveryWickets = current.preDeliveryWickets + 1
      )
      val replacement = activeMatch.get.team(current.battingTeam).players.map(_.name)
        .filterNot(n => next.dismissed.contains(n) || n == next.striker || n == next.nonStriker)
      if (replacement.nonEmpty) {
        val selected = JOptionPane.showInputDialog(frame, "Select replacement non-striker", "Law 38.3", JOptionPane.PLAIN_MESSAGE, null, replacement.toArray, replacement.head)
        if (selected != null) next = next.copy(nonStriker = selected.toString)
      }
      activeMatch.get.innings = activeMatch.get.innings.updated(activeMatch.get.innings.size - 1, next)
      persistHistory()
      refreshScore()
      status.setText("Recorded Law 38.3 non-striker run out. No ball counted in the over.")
    } catch { case e: Exception => showError(Option(e.getMessage).getOrElse("Pre-delivery run out rejected.")) }
  }

  private def bowlerDialog(): Unit = {
    val current = activeMatch.get.innings.last
    if (current.balls.nonEmpty && !(current.overComplete && current.balls.last.legal)) {
      showError("A bowler can only be changed between completed overs.")
      return
    }
    val previousBowler = current.balls.lastOption.map(_.bowler)
    val bowlers = activeMatch.get.opponent(current.battingTeam).players.map(_.name)
      .filterNot(name => previousBowler.contains(name)).toArray
    if (bowlers.isEmpty) { showError("No eligible bowler is available for the next over."); return }
    val selected = JOptionPane.showInputDialog(frame, "Select next bowler", "Bowler", JOptionPane.PLAIN_MESSAGE, null, bowlers.map(_.asInstanceOf[Object]), bowlers.head)
    if (selected != null) {
      val m = activeMatch.get
      m.innings = m.innings.updated(m.innings.size - 1, current.copy(bowler = selected.toString))
      persistHistory(); refreshScore()
    }
  }

  private def undo(): Unit = {
    if (undoStack.isEmpty) { status.setText("Nothing to undo."); return }
    activeMatch.get.innings = undoStack.head
    undoStack = undoStack.tail
    persistHistory(); refreshScore()
    status.setText("Last delivery undone.")
  }

  private def closeInnings(): Unit = {
    val m = activeMatch.get
    val current = m.innings.last
    m.innings = m.innings.updated(m.innings.size - 1, current.copy(closed = true))
    persistHistory()
    val nextTeam = m.opponent(current.battingTeam)
    val inningsLimit = if (m.format == MatchFormat.Test) 4 else 2
    if (m.innings.size < inningsLimit) {
      val canFollowOn = m.format == MatchFormat.Test && m.innings.size == 2 &&
        m.innings.head.battingTeam != current.battingTeam
      val options = if (canFollowOn) Array("Normal innings", "Enforce follow-on", "Finish match")
                    else Array("Start next innings", "Finish match")
      val choice = JOptionPane.showOptionDialog(frame,
        s"Innings closed at ${current.runs}/${current.wickets}.",
        "Innings complete", JOptionPane.DEFAULT_OPTION, JOptionPane.QUESTION_MESSAGE,
        null, options.asInstanceOf[Array[Object]], options.head)
      if (canFollowOn && choice == 1) startInningsDialog(m.innings.head.battingTeam, current.battingTeam)
      else if (choice == 0) startInningsDialog(nextTeam.teamId, current.battingTeam)
      else finishMatchDialog()
    } else finishMatchDialog()
  }

  private def refreshScore(): Unit = {
    val m = activeMatch.get
    val i = m.innings.last
    scoreTitle.setText(s"${i.runs}/${i.wickets}   (${i.overs} ov)")
    scoreDetails.setText(s"${m.team(i.battingTeam).name}  •  RR ${"%.2f".format(i.runRate)}  •  ${m.format}  •  ${m.venue}")
    strikerLabel.setText(s"Striker: ${i.striker}")
    nonStrikerLabel.setText(s"Non-striker: ${i.nonStriker}")
    bowlerLabel.setText(s"Bowler: ${i.bowler}")
    val overs = i.balls.grouped(6).zipWithIndex.map { case (balls, n) =>
      s"${n + 1}: " + balls.map(_.label).mkString("  ")
    }.mkString("\n")
    overText.setText(overs)
    refreshScorecard()
    refreshAnalytics()
  }

  private val fieldingTextArea = new JTextArea()
  private val fallTextArea = new JTextArea()
  private val awardsTextArea = new JTextArea()

  private def refreshAnalytics(): Unit = {
    activeMatch.foreach { m =>
      val fielding = mutable.LinkedHashMap.empty[String, Array[Int]]
      val fall = mutable.ArrayBuffer.empty[String]
      val candidates = mutable.LinkedHashMap.empty[String, Array[Int]]
      m.innings.zipWithIndex.foreach { case (inn, inningsIndex) =>
        var runsAtWicket = 0
        var wicketNumber = 0
        fall += s"INNINGS ${inningsIndex + 1}: ${m.team(inn.battingTeam).name}"
        inn.balls.zipWithIndex.foreach { case (ball, ballIndex) =>
          runsAtWicket += ball.total
          val batting = candidates.getOrElseUpdate(ball.striker, Array(0, 0, 0))
          batting(0) += ball.creditedBatterRuns
          ball.dismissal.foreach { kind =>
            wicketNumber += 1
            fall += f"  $wicketNumber%2d  $runsAtWicket%3d/${wicketNumber}%d  ${ball.dismissedPlayer.getOrElse("Unknown")}  (${ballIndex / 6 + 1}.${ballIndex % 6 + 1} ov)"
            if (Set(DismissalType.Bowled, DismissalType.Caught, DismissalType.Lbw, DismissalType.Stumped, DismissalType.HitWicket).contains(kind))
              candidates.getOrElseUpdate(ball.bowler, Array(0, 0, 0))(1) += 1
            ball.fielder.foreach { name =>
              if (Set(DismissalType.Caught, DismissalType.Stumped, DismissalType.RunOut).contains(kind)) {
                val row = fielding.getOrElseUpdate(name, Array(0, 0, 0))
                val award = candidates.getOrElseUpdate(name, Array(0, 0, 0))
                kind match {
                  case DismissalType.Caught => row(0) += 1
                  case DismissalType.Stumped => row(1) += 1
                  case DismissalType.RunOut => row(2) += 1
                  case _ => ()
                }
                award(2) += 1
              }
            }
          }
        }
        if (wicketNumber == 0) fall += "  No wickets"
      }
      val fieldRows = Vector("PLAYER                  C   ST  RO  TOTAL", "------------------------------------------") ++
        fielding.toVector.sortBy { case (_, v) => -v.sum }.map { case (name, v) =>
          f"$name%-22s ${v(0)}%3d ${v(1)}%3d ${v(2)}%3d ${v.sum}%5d"
        }
      fieldingTextArea.setText(fieldRows.mkString("\n"))
      fallTextArea.setText(fall.mkString("\n"))
      val ranked = candidates.toVector.map { case (name, v) =>
        (name, v(0), v(1), v(2), v(0) + 20 * v(1) + 10 * v(2))
      }.sortBy(x => (-x._5, x._1))
      val awardRows = Vector("EXPLAINABLE SHORTLIST (heuristic, not an official award)",
        "Points = batting runs + 20 x bowler wickets + 10 x fielding dismissals", "",
        "PLAYER                  RUNS  WKTS  FIELD  POINTS", "-----------------------------------------------") ++
        ranked.map { case (name, bat, wkts, catches, points) =>
          f"$name%-22s $bat%4d $wkts%5d $catches%6d $points%7d"
        }
      awardsTextArea.setText(awardRows.mkString("\n"))
    }
  }

  private def refreshScorecard(): Unit = {
    scorecardModel.clear()
    activeMatch.foreach { m =>
      m.innings.zipWithIndex.foreach { case (inn, idx) =>
        scorecardModel.addElement(s"INNINGS ${idx + 1}: ${m.team(inn.battingTeam).name}  ${inn.runs}/${inn.wickets} (${inn.overs} ov)")
        val batters = (inn.balls.flatMap(b => Vector(b.striker, b.nonStriker)) ++ Vector(inn.striker, inn.nonStriker) ++ inn.dismissed.toVector).filter(_.nonEmpty).distinct
        batters.foreach { name =>
          val faced = inn.balls.filter(b => b.striker == name && b.legal)
          val scored = inn.balls.filter(_.striker == name).map(_.creditedBatterRuns).sum
          val out = inn.dismissed.contains(name)
          scorecardModel.addElement(f"  BAT  $name%-22s  $scored%3d  balls ${faced.size}%3d  SR ${(if (faced.isEmpty) 0.0 else scored * 100.0 / faced.size)}%.1f  ${if (out) "out" else "not out"}")
        }
        var standRuns = 0
        var standNumber = 1
        inn.balls.foreach { ball =>
          standRuns += ball.total
          if (ball.dismissedPlayer.nonEmpty) {
            scorecardModel.addElement(s"  PARTNERSHIP $standNumber: $standRuns runs")
            standNumber += 1
            standRuns = 0
          }
        }
        if (standRuns > 0 || standNumber == 1) scorecardModel.addElement(s"  PARTNERSHIP $standNumber: $standRuns runs (current)")
        val spellGroups = scala.collection.mutable.ArrayBuffer.empty[(String, Vector[Ball])]
        inn.balls.foreach { ball =>
          if (spellGroups.isEmpty || spellGroups.last._1 != ball.bowler) spellGroups += ((ball.bowler, Vector(ball)))
          else spellGroups(spellGroups.size - 1) = (ball.bowler, spellGroups.last._2 :+ ball)
        }
        spellGroups.foreach { case (bowler, balls) =>
          val legal = balls.count(_.legal)
          val conceded = balls.map(b => b.creditedBatterRuns + b.extras.wides + b.extras.noBalls + (if (b.extras.wides > 0) b.runningRuns else 0)).sum
          val wickets = balls.count(b => b.dismissal.exists(k => Set(DismissalType.Bowled, DismissalType.Caught, DismissalType.Lbw, DismissalType.Stumped, DismissalType.HitWicket).contains(k)))
          scorecardModel.addElement(s"  SPELL $bowler: ${legal / 6}.${legal % 6} ov, $conceded runs, $wickets wickets")
        }
        val figures = mutable.LinkedHashMap.empty[String, Array[Int]]
        var overBowler: Option[String] = None
        var overRunsConceded = 0
        var overLegalBalls = 0
        inn.balls.foreach { ball =>
          val values = figures.getOrElseUpdate(ball.bowler, Array(0, 0, 0, 0, 0, 0))
          val conceded = ball.creditedBatterRuns + ball.extras.wides + ball.extras.noBalls + (if (ball.extras.wides > 0) ball.runningRuns else 0)
          values(0) += (if (ball.legal) 1 else 0)
          values(1) += conceded
          values(2) += (if (ball.dismissal.exists(k => Set(DismissalType.Bowled, DismissalType.Caught, DismissalType.Lbw, DismissalType.Stumped, DismissalType.HitWicket).contains(k))) 1 else 0)
          values(3) += ball.extras.wides
          values(4) += ball.extras.noBalls
          overBowler = Some(ball.bowler)
          overRunsConceded += conceded
          if (ball.legal) overLegalBalls += 1
          if (overLegalBalls == 6) {
            if (overRunsConceded == 0) overBowler.foreach(name => figures(name)(5) += 1)
            overBowler = None
            overRunsConceded = 0
            overLegalBalls = 0
          }
        }
        figures.foreach { case (name, values) =>
          val legal = values(0)
          val economy = if (legal == 0) 0.0 else values(1) * 6.0 / legal
          scorecardModel.addElement(
            s"  BOWL $name: ${legal / 6}.${legal % 6} ov, ${values(5)} maidens, ${values(1)} runs, ${values(2)} wickets, ${values(3)} wides, ${values(4)} no-balls, econ ${"%.2f".format(economy)}"
          )
        }
      }
    }
  }

  private def finishMatchDialog(): Unit = {
    val m = activeMatch.get
    val resultType = new JComboBox[String](Array("Win", "Tie", "Draw", "No result"))
    val winner = new JComboBox[String](Array(m.teamA.name, m.teamB.name))
    val margin = textField("1")
    val panel = new JPanel(new GridLayout(3, 2, 8, 8))
    panel.add(new JLabel("Result")); panel.add(resultType)
    panel.add(new JLabel("Winner (for a win)")); panel.add(winner)
    panel.add(new JLabel("Winning margin (runs or wickets)")); panel.add(margin)
    if (JOptionPane.showConfirmDialog(frame, panel, "Match result", JOptionPane.OK_CANCEL_OPTION) == JOptionPane.OK_OPTION) {
      try {
        val result = resultType.getSelectedItem.toString match {
          case "Win" =>
            require(margin.getText.trim.toInt > 0, "Winning margin must be positive.")
            s"Won by ${margin.getText.trim} (winner: ${winner.getSelectedItem})"
          case other => other
        }
        m.resultDescription = result
        persistHistory()
        Files.deleteIfExists(activeMatchFile)
        JOptionPane.showMessageDialog(frame, s"Match recorded: $result")
        activeMatch = None
        showHomeAgain()
      } catch { case e: Exception => showError(Option(e.getMessage).getOrElse("Invalid match result.")) }
    }
  }

  private def persistSnapshot(): Unit = {
    Files.createDirectories(databaseDir)
    val out = new ObjectOutputStream(Files.newOutputStream(activeMatchFile, StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING))
    try out.writeObject(activeMatch.get) finally out.close()
  }

  private def resumeSavedMatch(): Unit = {
    if (!Files.exists(activeMatchFile)) { showError("There is no saved in-progress match."); return }
    try {
      val in = new ObjectInputStream(Files.newInputStream(activeMatchFile))
      try activeMatch = Some(in.readObject().asInstanceOf[MatchData]) finally in.close()
      undoStack = Nil
      showScoring()
      status.setText("Saved match reopened. Undo history starts from this session.")
    } catch { case e: Exception => showError(s"Could not reopen saved match: ${e.getMessage}") }
  }

  private def persistHistory(): Unit = {
    try {
      Files.createDirectories(databaseDir)
      persistSnapshot()
      val m = activeMatch.get
      val summary = Seq(
        LocalDate.now.toString, m.teamA.name, m.teamB.name, m.format.toString,
        m.venue, m.innings.map(i => s"${i.runs}/${i.wickets} (${i.overs})").mkString(" | ")
      ).map(encode).mkString("\t")
      val existing = if (Files.exists(historyFile)) Files.readAllLines(historyFile, StandardCharsets.UTF_8) else java.util.List.of[String]()
      val lines = existing.toArray.toVector.map(_.toString).filterNot(_.startsWith(encode(LocalDate.now.toString) + "\t"))
      Files.write(historyFile, (lines :+ summary).mkString("", "\n", "\n").getBytes(StandardCharsets.UTF_8), StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING)
      refreshHistory()
    } catch { case e: Exception => status.setText(s"Local save failed: ${e.getMessage}") }
  }

  private def encode(value: String): String = Base64.getUrlEncoder.withoutPadding().encodeToString(value.getBytes(StandardCharsets.UTF_8))
  private def decode(value: String): String = new String(Base64.getUrlDecoder.decode(value), StandardCharsets.UTF_8)

  private def refreshHistory(): Unit = {
    historyModel.clear()
    if (Files.exists(historyFile)) {
      try {
        Files.readAllLines(historyFile, StandardCharsets.UTF_8).forEach { line =>
          val values = line.split("\\t", -1).toVector
          if (values.size == 6) {
            val decoded = values.map(decode)
            historyModel.addElement(s"${decoded(0)}  •  ${decoded(1)} vs ${decoded(2)}  •  ${decoded(3)}  •  ${decoded(5)}")
          }
        }
      } catch { case _: Exception => () }
    }
  }

  private def showHomeAgain(): Unit = {
    frame.setContentPane(buildHome())
    frame.revalidate(); frame.repaint()
  }

  private def showError(message: String): Unit =
    JOptionPane.showMessageDialog(frame, message, "CricketKit", JOptionPane.ERROR_MESSAGE)
}
