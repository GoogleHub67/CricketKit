package cricketkit

import java.awt.{BorderLayout, Dimension, Font, GridLayout}
import java.awt.event.WindowAdapter
import java.awt.event.WindowEvent
import java.nio.file.Paths
import javax.swing.*
import javax.swing.border.EmptyBorder

/** Native Swing frontend. All scoring, persistence and analytics come from Python. */
object CricketKitApp {
  def main(args: Array[String]): Unit =
    SwingUtilities.invokeLater(() => new CricketKitApp().show())
}

private[cricketkit] final class CricketKitApp {
  private val frame = new JFrame("CricketKit | Match Centre")
  private val databasePath = Paths.get(
    System.getProperty("user.home"), ".cricketkit", "cricketkit.sqlite3"
  )
  private val pythonCommand =
    if System.getProperty("os.name").toLowerCase.contains("win") then Seq("py", "-3.11")
    else Seq("python3")
  private var bridgeWasStarted = false
  private lazy val bridge = { bridgeWasStarted = true; new PythonBridge(databasePath, pythonCommand) }
  private var activeSnapshot: Option[ujson.Value] = None
  private var selectedBowlerId: Option[String] = None
  private val status = new JLabel("Python scoring engine is ready when you create or open a match.")
  private val historyModel = new DefaultListModel[String]()
  private val historyIds = scala.collection.mutable.ArrayBuffer.empty[String]
  private val historyList = new JList[String](historyModel)
  private val scoreTitle = new JLabel("No match in progress")
  private val scoreDetails = new JLabel("Create or resume a match to begin.")
  private val strikerLabel = new JLabel("Striker: —")
  private val nonStrikerLabel = new JLabel("Non-striker: —")
  private val bowlerLabel = new JLabel("Bowler: —")
  private val scorecardModel = new DefaultListModel[String]()
  private val scorecardList = new JList[String](scorecardModel)
  private val fieldingText = new JTextArea()
  private val fallText = new JTextArea()
  private val awardsText = new JTextArea()
  private val spellText = new JTextArea()
  private val comparisonText = new JTextArea()
  private val chaseText = new JTextArea()
  private val overText = new JTextArea(5, 40)

  private[cricketkit] def frameForAutomation: JFrame = frame
  private[cricketkit] def showForAutomation(): Unit = show()

  def show(): Unit = {
    frame.setDefaultCloseOperation(WindowConstants.DISPOSE_ON_CLOSE)
    frame.setMinimumSize(new Dimension(1000, 720))
    frame.setSize(1180, 820)
    frame.setLocationRelativeTo(null)
    frame.addWindowListener(new WindowAdapter {
      override def windowClosed(event: WindowEvent): Unit =
        if bridgeInitialized then bridge.close()
    })
    frame.setContentPane(buildHome())
    frame.setVisible(true)
  }

  private def bridgeInitialized: Boolean = bridgeWasStarted

  private def call(command: ujson.Obj): Option[ujson.Value] =
    try Some(bridge.request(command))
    catch {
      case error: Exception =>
        showError(Option(error.getMessage).getOrElse("The Python scoring service failed."))
        None
    }

  private def value(obj: ujson.Value, key: String): ujson.Value =
    obj.objOpt.flatMap(_.get(key)).getOrElse(ujson.Null)

  private def string(obj: ujson.Value, key: String, fallback: String = ""): String =
    value(obj, key).strOpt.getOrElse(fallback)

  private def int(obj: ujson.Value, key: String, fallback: Int = 0): Int =
    value(obj, key).numOpt.map(_.toInt).getOrElse(fallback)

  private def array(obj: ujson.Value, key: String): Seq[ujson.Value] =
    value(obj, key).arrOpt.map(_.toSeq).getOrElse(Seq.empty)

  private def teamById(snapshot: ujson.Value, teamId: String): ujson.Value =
    array(snapshot, "teams").find(team => string(team, "team_id") == teamId).getOrElse(ujson.Null)

  private def playerName(snapshot: ujson.Value, playerId: String): String =
    array(snapshot, "teams").flatMap(team => array(team, "players"))
      .find(player => string(player, "player_id") == playerId)
      .map(player => string(player, "name")).getOrElse(playerId)

  private def latestInnings(snapshot: ujson.Value): Option[ujson.Value] =
    array(snapshot, "innings").lastOption

  private def buildHome(): JPanel = {
    val root = new JPanel(new BorderLayout(12, 12))
    root.setBorder(new EmptyBorder(22, 24, 18, 24))
    val header = new JPanel(new BorderLayout())
    val title = new JLabel("CRICKETKIT")
    title.setFont(new Font("SansSerif", Font.BOLD, 28))
    header.add(title, BorderLayout.WEST)
    header.add(new JLabel("OFFLINE MATCH CENTRE  •  PYTHON ENGINE"), BorderLayout.EAST)
    root.add(header, BorderLayout.NORTH)

    val left = new JPanel()
    left.setLayout(new BoxLayout(left, BoxLayout.Y_AXIS))
    left.add(new JLabel("<html><h1>Score the game.<br/>Not the spreadsheet.</h1><p>One scoring engine. One SQLite database. No duplicate scorekeeping.</p></html>"))
    left.add(Box.createVerticalStrut(18))
    val create = new JButton("＋  Create new match")
    create.setName("create-match")
    create.setAlignmentX(0f)
    create.addActionListener(_ => showSetup())
    left.add(create)
    left.add(Box.createVerticalStrut(8))
    val resume = new JButton("▶  Resume selected match")
    resume.setName("resume-match")
    resume.setAlignmentX(0f)
    resume.addActionListener(_ => resumeSavedMatch())
    left.add(resume)
    left.add(Box.createVerticalStrut(8))
    val refresh = new JButton("↻  Refresh match history")
    refresh.setName("refresh-history")
    refresh.setAlignmentX(0f)
    refresh.addActionListener(_ => refreshHistory())
    left.add(refresh)
    left.add(Box.createVerticalStrut(18))
    left.add(new JLabel("SAVED MATCHES"))
    historyList.setVisibleRowCount(12)
    left.add(JScrollPane(historyList))
    val right = new JPanel(new BorderLayout(8, 8))
    right.add(new JLabel("PYTHON APPLICATION SERVICE"), BorderLayout.NORTH)
    val details = new JTextArea(
      "• Match lifecycle and Laws-aware scoring\n" +
      "• Shared, versioned SQLite persistence\n" +
      "• Session reconstruction after restart\n" +
      "• Batting and bowling scorecards\n" +
      "• Fall of wickets and fielding figures\n" +
      "• Partnerships, over summaries and player-of-match shortlist"
    )
    details.setEditable(false)
    details.setOpaque(false)
    details.setFont(new Font("SansSerif", Font.PLAIN, 15))
    right.add(details, BorderLayout.CENTER)
    val center = new JPanel(new GridLayout(1, 2, 18, 0))
    center.add(left)
    center.add(right)
    root.add(center, BorderLayout.CENTER)
    root.add(status, BorderLayout.SOUTH)
    root
  }

  private def textField(default: String = ""): JTextField = new JTextField(default, 18)

  private def labeled(name: String, component: java.awt.Component): JPanel = {
    val panel = new JPanel(new BorderLayout(4, 4))
    panel.add(new JLabel(name), BorderLayout.NORTH)
    panel.add(component, BorderLayout.CENTER)
    panel
  }

  private def names(area: JTextArea): Vector[String] =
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
    val top = new JPanel(new GridLayout(2, 3, 8, 8))
    top.add(labeled("Team A", teamA)); top.add(labeled("Team B", teamB))
    top.add(labeled("Format", format)); top.add(labeled("Venue (optional)", venue))
    top.add(labeled("Toss winner", tossWinner)); top.add(labeled("Toss decision", tossDecision))
    val squads = new JPanel(new GridLayout(1, 2, 8, 8))
    squads.add(labeled("Team A squad (11 names)", new JScrollPane(playersA)))
    squads.add(labeled("Team B squad (11 names)", new JScrollPane(playersB)))
    val panel = new JPanel(new BorderLayout(8, 8))
    panel.add(top, BorderLayout.NORTH)
    panel.add(squads, BorderLayout.CENTER)
    if JOptionPane.showConfirmDialog(frame, panel, "Create match", JOptionPane.OK_CANCEL_OPTION) == JOptionPane.OK_OPTION then {
      val a = names(playersA)
      val b = names(playersB)
      if teamA.getText.trim.isEmpty || teamB.getText.trim.isEmpty ||
          teamA.getText.trim.equalsIgnoreCase(teamB.getText.trim) ||
          a.size != 11 || b.size != 11 ||
          a.map(_.toLowerCase).distinct.size != 11 || b.map(_.toLowerCase).distinct.size != 11 then
        showError("Enter two different team names and exactly 11 unique players per team.")
      else {
        val winner = if tossWinner.getSelectedIndex == 0 then "team-a" else "team-b"
        val decision = if tossDecision.getSelectedIndex == 0 then "bat" else "bowl"
        val battingFirst = if decision == "bat" then winner else if winner == "team-a" then "team-b" else "team-a"
        val created = call(ujson.Obj(
          "command" -> "create_match",
          "team_a_name" -> teamA.getText.trim,
          "team_b_name" -> teamB.getText.trim,
          "team_a_players" -> ujson.Arr.from(a),
          "team_b_players" -> ujson.Arr.from(b),
          "format" -> format.getSelectedItem.toString.toLowerCase,
          "toss_winner" -> winner,
          "toss_decision" -> decision,
          "venue_name" -> venue.getText.trim
        ))
        created.foreach(snapshot => startInningsDialog(snapshot, battingFirst))
      }
    }
  }

  private def startInningsDialog(snapshot: ujson.Value, defaultBatting: String, followOn: Boolean = false): Unit = {
    val teams = array(snapshot, "teams")
    val batting = new JComboBox[String](teams.map(t => s"${string(t, "name")} [${string(t, "team_id")}]").toArray)
    val defaultIndex = teams.indexWhere(t => string(t, "team_id") == defaultBatting).max(0)
    batting.setSelectedIndex(defaultIndex)
    val striker = new JComboBox[String]()
    val nonStriker = new JComboBox[String]()
    val bowler = new JComboBox[String]()
    val overs = textField(if string(snapshot, "format") == "test" then "0" else
      Map("t10" -> "10", "t20" -> "20", "odi" -> "50").getOrElse(string(snapshot, "format"), "20"))
    def refreshPlayers(): Unit = {
      val teamId = string(teams(batting.getSelectedIndex), "team_id")
      val batTeam = teamById(snapshot, teamId)
      val bowlTeam = teamById(snapshot, if teamId == string(teams.head, "team_id") then string(teams(1), "team_id") else string(teams.head, "team_id"))
      val batNames = array(batTeam, "players")
      striker.setModel(new DefaultComboBoxModel[String](batNames.map(p => s"${string(p, "name")}|${string(p, "player_id")}").toArray))
      nonStriker.setModel(new DefaultComboBoxModel[String](batNames.map(p => s"${string(p, "name")}|${string(p, "player_id")}").toArray))
      if nonStriker.getItemCount > 1 then nonStriker.setSelectedIndex(1)
      bowler.setModel(new DefaultComboBoxModel[String](array(bowlTeam, "players").map(p => s"${string(p, "name")}|${string(p, "player_id")}").toArray))
    }
    refreshPlayers()
    batting.addActionListener(_ => refreshPlayers())
    val panel = new JPanel(new GridLayout(5, 2, 8, 8))
    panel.add(new JLabel("Batting team")); panel.add(batting)
    panel.add(new JLabel("Striker")); panel.add(striker)
    panel.add(new JLabel("Non-striker")); panel.add(nonStriker)
    panel.add(new JLabel("Opening bowler")); panel.add(bowler)
    panel.add(new JLabel("Over limit (0 = unlimited)")); panel.add(overs)
    if JOptionPane.showConfirmDialog(frame, panel, "Start innings", JOptionPane.OK_CANCEL_OPTION) == JOptionPane.OK_OPTION then {
      try {
        val battingTeamId = string(teams(batting.getSelectedIndex), "team_id")
        val s = striker.getSelectedItem.toString.split("\\|", 2)(1)
        val ns = nonStriker.getSelectedItem.toString.split("\\|", 2)(1)
        val bowlerId = bowler.getSelectedItem.toString.split("\\|", 2)(1)
        require(s != ns, "Choose two different opening batters.")
        val max = overs.getText.trim.toInt
        require(max >= 0 && (string(snapshot, "format") == "test" || max > 0), "Enter a valid over limit.")
        call(ujson.Obj(
          "command" -> "start_innings", "match_id" -> string(snapshot, "match_id"),
          "batting_team_id" -> battingTeamId, "striker_id" -> s,
          "non_striker_id" -> ns, "max_overs" -> (if max == 0 then ujson.Null else ujson.Num(max)),
          "follow_on" -> followOn
        )).foreach { updated =>
          activeSnapshot = Some(updated)
          selectedBowlerId = Some(bowlerId)
          showScoring()
        }
      } catch { case error: Exception => showError(Option(error.getMessage).getOrElse("Invalid innings setup.")) }
    }
  }

  private def showScoring(): Unit = {
    val root = new JPanel(new BorderLayout(12, 12))
    root.setBorder(new EmptyBorder(18, 20, 16, 20))
    val header = new JPanel(new BorderLayout())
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
    Seq(0, 1, 2, 3, 4, 6).foreach { n =>
      val button = new JButton(n.toString)
      button.setFont(new Font("SansSerif", Font.BOLD, 18))
      button.addActionListener(_ => recordDelivery(n, 0, 0, 0, 0))
      runs.add(button)
    }
    scoring.add(new JLabel("BATTER RUNS")); scoring.add(runs)
    val extras = new JPanel(new GridLayout(1, 4, 6, 6))
    Seq(("Wide", 1, 0, 0, 0), ("No-ball", 0, 1, 0, 0),
      ("Bye", 0, 0, 1, 0), ("Leg-bye", 0, 0, 0, 1)).foreach {
      case (label, wd, nb, by, lb) =>
        val button = new JButton(label)
        button.addActionListener(_ => recordDelivery(0, wd, nb, by, lb))
        extras.add(button)
    }
    scoring.add(Box.createVerticalStrut(10)); scoring.add(new JLabel("EXTRAS")); scoring.add(extras)
    val actions = new JPanel(new GridLayout(1, 5, 6, 6))
    val wicket = new JButton("Wicket…"); wicket.addActionListener(_ => wicketDialog())
    val bowler = new JButton("Change bowler…"); bowler.addActionListener(_ => bowlerDialog())
    val undoButton = new JButton("Undo last ball"); undoButton.addActionListener(_ => undo())
    val preDelivery = new JButton("Non-striker leaving early…"); preDelivery.addActionListener(_ => preDeliveryRunOut())
    val close = new JButton("Close innings"); close.addActionListener(_ => closeInnings())
    actions.add(wicket); actions.add(preDelivery); actions.add(bowler); actions.add(undoButton); actions.add(close)
    scoring.add(Box.createVerticalStrut(10)); scoring.add(actions)
    overText.setEditable(false); overText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    scoring.add(Box.createVerticalStrut(10)); scoring.add(new JLabel("OVER-BY-OVER"))
    scoring.add(new JScrollPane(overText))
    live.add(scoring, BorderLayout.CENTER)
    tabs.addTab("Live scoring", live)

    tabs.addTab("Scorecard", scroll(scorecardList))
    fieldingText.setEditable(false); fieldingText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    fallText.setEditable(false); fallText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    awardsText.setEditable(false); awardsText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    spellText.setEditable(false); spellText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    comparisonText.setEditable(false); comparisonText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    chaseText.setEditable(false); chaseText.setFont(new Font("Monospaced", Font.PLAIN, 13))
    tabs.addTab("Fielding", scroll(fieldingText))
    tabs.addTab("Fall of wickets", scroll(fallText))
    tabs.addTab("Player of the match", scroll(awardsText))
    tabs.addTab("Bowling spells", scroll(spellText))
    tabs.addTab("Innings comparison", scroll(comparisonText))
    tabs.addTab("Chase progress", scroll(chaseText))
    root.add(tabs, BorderLayout.CENTER)
    root.add(status, BorderLayout.SOUTH)
    frame.setContentPane(root)
    refreshFromService()
    frame.revalidate(); frame.repaint()
  }

  private def scroll(component: java.awt.Component): JScrollPane = new JScrollPane(component)

  private def recordDelivery(runs: Int, wides: Int, noBalls: Int, byes: Int, legByes: Int): Unit = {
    for {
      snapshot <- activeSnapshot
      innings <- latestInnings(snapshot)
      bowler <- selectedBowlerId
    } {
      val response = call(ujson.Obj(
        "command" -> "delivery", "match_id" -> string(snapshot, "match_id"),
        "batter_runs" -> runs, "wides" -> wides, "no_balls" -> noBalls,
        "byes" -> byes, "leg_byes" -> legByes, "bowler_id" -> bowler
      ))
      response.foreach { updated =>
        activeSnapshot = Some(updated)
        refreshFromService()
      }
    }
  }

  private def wicketDialog(): Unit = {
    activeSnapshot.flatMap(latestInnings).foreach { innings =>
      val snapshot = activeSnapshot.get
      val types = Array("Bowled", "Caught", "LBW", "Run out", "Stumped", "Hit wicket", "Hit the ball twice", "Obstructing the field")
      val codes = Array("bowled", "caught", "lbw", "run_out", "stumped", "hit_wicket", "hit_ball_twice", "obstructing_field")
      val selectedType = new JComboBox[String](types)
      val strikerId = value(innings, "striker_id").strOpt.getOrElse("")
      val nonStrikerId = value(innings, "non_striker_id").strOpt.getOrElse("")
      val batterIds = Seq(strikerId, nonStrikerId).filter(_.nonEmpty)
      if batterIds.isEmpty then { showError("There is no active batter to dismiss."); return }
      val batter = new JComboBox[String](batterIds.map(id => s"${playerName(snapshot, id)}|$id").toArray)
      val opponent = array(snapshot, "teams").find(t => string(t, "team_id") != string(innings, "batting_team_id")).get
      val fielder = new JComboBox[String](array(opponent, "players").map(p => s"${string(p, "name")}|${string(p, "player_id")}").toArray)
      val deliveryType = new JComboBox[String](Array("Normal", "Wide", "No-ball"))
      val panel = new JPanel(new GridLayout(4, 2, 8, 8))
      panel.add(new JLabel("Dismissal")); panel.add(selectedType)
      panel.add(new JLabel("Dismissed batter")); panel.add(batter)
      panel.add(new JLabel("Fielder (if applicable)")); panel.add(fielder)
      panel.add(new JLabel("Delivery type")); panel.add(deliveryType)
      if JOptionPane.showConfirmDialog(frame, panel, "Record wicket", JOptionPane.OK_CANCEL_OPTION) == JOptionPane.OK_OPTION then {
        try {
          val index = selectedType.getSelectedIndex
          val kind = codes(index)
          val dismissed = batter.getSelectedItem.toString.split("\\|", 2)(1)
          val fielderId = fielder.getSelectedItem.toString.split("\\|", 2)(1)
          val extras = deliveryType.getSelectedItem.toString match {
            case "Wide" => ujson.Obj("wides" -> 1)
            case "No-ball" => ujson.Obj("no_balls" -> 1)
            case _ => ujson.Obj()
          }
          val request = ujson.Obj(
            "command" -> "delivery", "match_id" -> string(snapshot, "match_id"),
            "bowler_id" -> selectedBowlerId.getOrElse(""),
            "dismissal_type" -> kind, "dismissed_player_id" -> dismissed,
            "wides" -> extras.obj.get("wides").map(_.num.toInt).getOrElse(0),
            "no_balls" -> extras.obj.get("no_balls").map(_.num.toInt).getOrElse(0)
          )
          if Set("caught", "stumped", "run_out").contains(kind) then request("fielder_id") = ujson.Str(fielderId)
          if kind == "run_out" then {
            val completed = JOptionPane.showInputDialog(frame, "Completed runs before the wicket was broken:", "Run out", JOptionPane.QUESTION_MESSAGE)
            if completed == null then return
            val runs = completed.trim.toInt
            require(runs >= 0, "Completed runs cannot be negative.")
            val crossed = JOptionPane.showConfirmDialog(frame, "Had the batters crossed when the wicket was broken?", "Run out", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            val touched = JOptionPane.showConfirmDialog(frame, "Had the delivered ball contacted a fielder before the wicket was broken?", "Run out", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            val keeperOnly = deliveryType.getSelectedItem.toString == "No-ball" &&
              JOptionPane.showConfirmDialog(frame, "Was the wicket broken by the wicket-keeper alone?", "No-ball exception", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            val attempting = !keeperOnly || JOptionPane.showConfirmDialog(frame, "Was the striker attempting a run?", "No-ball exception", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            if deliveryType.getSelectedItem.toString == "Wide" then request("running_runs") = ujson.Num(runs)
            else request("batter_runs") = ujson.Num(runs)
            request("run_out") = ujson.Obj(
              "completed_runs" -> runs, "crossed_at_dismissal" -> crossed,
              "ball_touched_fielder" -> touched, "striker_attempting_run" -> attempting,
              "wicketkeeper_only" -> keeperOnly
            )
          }
          if kind == "obstructing_field" then {
            val crossed = JOptionPane.showConfirmDialog(frame, "Had the batters crossed at the instant of obstruction?", "Obstructing the field", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            val prevented = JOptionPane.showConfirmDialog(frame, "Did the obstruction prevent a catch?", "Obstructing the field", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            request("batters_crossed") = ujson.Bool(crossed)
            request("obstruction_prevented_catch") = ujson.Bool(prevented)
            if prevented then {
              val strikerEnd = JOptionPane.showConfirmDialog(frame, "Did the fielding captain choose the striker's end for the not-out batter?", "Obstructing the field", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
              request("obstruction_not_out_end") = ujson.Str(if strikerEnd then "striker" else "non_striker")
            }
          }
          call(request).foreach { updated =>
            activeSnapshot = Some(updated)
            promptReplacementIfNeeded()
            refreshFromService()
          }
        } catch { case error: Exception => showError(Option(error.getMessage).getOrElse("Dismissal rejected.")) }
      }
    }
  }

  private def promptReplacementIfNeeded(): Unit = {
    activeSnapshot.flatMap(latestInnings).foreach { innings =>
      val snapshot = activeSnapshot.get
      val vacant = Seq("striker", "non_striker").filter(end =>
        value(innings, if end == "striker" then "striker_id" else "non_striker_id") == ujson.Null
      )
      vacant.foreach { end =>
        val batting = teamById(snapshot, string(innings, "batting_team_id"))
        val currentIds = Seq(value(innings, "striker_id"), value(innings, "non_striker_id")).flatMap(_.strOpt)
        val dismissedIds = array(innings, "deliveries").flatMap(d => value(value(d, "dismissal"), "player_id").strOpt) ++ array(innings, "pre_delivery_wickets").flatMap(_.strOpt)
        val options = array(batting, "players").filter(p =>
          !currentIds.contains(string(p, "player_id")) && !dismissedIds.contains(string(p, "player_id"))
        )
        if options.nonEmpty then {
          val labels = options.map(p => s"${string(p, "name")}|${string(p, "player_id")}")
          val chosen = JOptionPane.showInputDialog(frame, s"Select replacement at $end", "New batter",
            JOptionPane.PLAIN_MESSAGE, null, labels.toArray, labels.head)
          if chosen != null then {
            val id = chosen.toString.split("\\|", 2)(1)
            call(ujson.Obj("command" -> "replace_batter", "match_id" -> string(snapshot, "match_id"),
              "player_id" -> id, "end" -> end)).foreach(updated => activeSnapshot = Some(updated))
          }
        }
      }
    }
  }

  private def bowlerDialog(): Unit = activeSnapshot.flatMap(latestInnings).foreach { innings =>
    val snapshot = activeSnapshot.get
    val opponent = array(snapshot, "teams").find(t => string(t, "team_id") != string(innings, "batting_team_id")).get
    val players = array(opponent, "players")
    val labels = players.map(p => s"${string(p, "name")}|${string(p, "player_id")}")
    if labels.nonEmpty then {
      val selected = JOptionPane.showInputDialog(frame, "Select bowler", "Bowler",
        JOptionPane.PLAIN_MESSAGE, null, labels.toArray, labels.head)
      if selected != null then {
        selectedBowlerId = Some(selected.toString.split("\\|", 2)(1))
        refreshFromService()
      }
    }
  }

  private def preDeliveryRunOut(): Unit = activeSnapshot.flatMap(latestInnings).foreach { innings =>
    val nonStriker = value(innings, "non_striker_id").strOpt.getOrElse("")
    if nonStriker.isEmpty then showError("There is no active non-striker.")
    else {
      val leftEarly = JOptionPane.showConfirmDialog(frame,
        "Was the non-striker out of their ground before the bowler's arm reached its highest point?",
        "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
      if leftEarly then {
        val broken = JOptionPane.showConfirmDialog(frame,
          "Did the bowler break the non-striker's wicket while holding or throwing the ball?",
          "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
        if broken then {
          val beforeHighPoint = JOptionPane.showConfirmDialog(frame,
            "Was the wicket broken before the bowler's arm reached its highest point?",
            "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
          if beforeHighPoint then {
            val delivered = JOptionPane.showConfirmDialog(frame,
              "Was the ball subsequently delivered?", "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            val appealed = JOptionPane.showConfirmDialog(frame,
              "Was an appeal made?", "Law 38.3", JOptionPane.YES_NO_OPTION) == JOptionPane.YES_OPTION
            if appealed then {
              val event = ujson.Obj(
                "non_striker_id" -> nonStriker,
                "left_before_arm_high_point" -> true,
                "wicket_broken_by_bowler" -> true,
                "ball_delivered" -> delivered,
                "wicket_broken_before_arm_high_point" -> true,
                "appealed" -> true
              )
              call(ujson.Obj("command" -> "pre_delivery_run_out",
                "match_id" -> string(activeSnapshot.get, "match_id"), "event" -> event)).foreach { updated =>
                activeSnapshot = Some(updated)
                promptReplacementIfNeeded()
                refreshFromService()
              }
            } else JOptionPane.showMessageDialog(frame, "No dismissal recorded because no appeal was made.")
          }
        }
      }
    }
  }

  private def undo(): Unit = activeSnapshot.foreach { snapshot =>
    call(ujson.Obj("command" -> "undo", "match_id" -> string(snapshot, "match_id"))).foreach { updated =>
      activeSnapshot = Some(updated)
      refreshFromService()
    }
  }

  private def closeInnings(): Unit = activeSnapshot.foreach { snapshot =>
    call(ujson.Obj("command" -> "close_innings", "match_id" -> string(snapshot, "match_id"))).foreach { updated =>
      activeSnapshot = Some(updated)
      continueAfterClosedInnings(updated)
    }
  }

  private def continueAfterClosedInnings(snapshot: ujson.Value): Unit = {
    val innings = array(snapshot, "innings")
    val count = innings.size
    val format = string(snapshot, "format")
    val limit = if format == "test" then 4 else 2
    val last = innings.last
    val lastBatting = string(last, "batting_team_id")
    val firstBatting = innings.headOption.map(i => string(i, "batting_team_id")).getOrElse(lastBatting)
    val other = array(snapshot, "teams").find(t => string(t, "team_id") != lastBatting)
      .map(t => string(t, "team_id")).getOrElse(lastBatting)
    val canFollowOn = format == "test" && count == 2 && firstBatting != lastBatting
    val options =
      if count >= limit then Array("Finish match", "Return to match centre")
      else if canFollowOn then Array("Normal innings", "Enforce follow-on", "Finish match", "Return to match centre")
      else Array("Start next innings", "Finish match", "Return to match centre")
    val choice = JOptionPane.showOptionDialog(frame,
      s"Innings closed at ${int(last, "runs")}/${int(last, "wickets")}.",
      "Innings complete", JOptionPane.DEFAULT_OPTION, JOptionPane.QUESTION_MESSAGE,
      null, options.asInstanceOf[Array[Object]], options.head)
    if count >= limit then {
      if choice == 0 then finishMatchDialog(snapshot) else returnToHome()
    } else if canFollowOn then {
      if choice == 0 then startInningsDialog(snapshot, other)
      else if choice == 1 then startInningsDialog(snapshot, lastBatting, followOn = true)
      else if choice == 2 then finishMatchDialog(snapshot)
      else returnToHome()
    } else {
      if choice == 0 then startInningsDialog(snapshot, other)
      else if choice == 1 then finishMatchDialog(snapshot)
      else returnToHome()
    }
  }

  private def finishMatchDialog(snapshot: ujson.Value): Unit = {
    val resultType = new JComboBox[String](Array("Win", "Tie", "Draw", "No result"))
    val winner = new JComboBox[String](array(snapshot, "teams").map(t =>
      s"${string(t, "name")}|${string(t, "team_id")}"
    ).toArray)
    val marginType = new JComboBox[String](Array("Runs", "Wickets"))
    val margin = textField("1")
    val panel = new JPanel(new GridLayout(4, 2, 8, 8))
    panel.add(new JLabel("Result")); panel.add(resultType)
    panel.add(new JLabel("Winner (for a win)")); panel.add(winner)
    panel.add(new JLabel("Winning margin type")); panel.add(marginType)
    panel.add(new JLabel("Winning margin")); panel.add(margin)
    if JOptionPane.showConfirmDialog(frame, panel, "Match result", JOptionPane.OK_CANCEL_OPTION) == JOptionPane.OK_OPTION then {
      try {
        val kind = resultType.getSelectedItem.toString.toLowerCase.replace(" ", "_")
        val winnerId = winner.getSelectedItem.toString.split("\\|", 2)(1)
        val marginValue = if kind == "win" then margin.getText.trim.toInt else 0
        require(kind != "win" || marginValue > 0, "Winning margin must be positive.")
        val request = ujson.Obj(
          "command" -> "complete_match", "match_id" -> string(snapshot, "match_id"),
          "result_type" -> kind
        )
        if kind == "win" then {
          request("winner_team_id") = ujson.Str(winnerId)
          if marginType.getSelectedIndex == 0 then request("margin_runs") = ujson.Num(marginValue)
          else request("margin_wickets") = ujson.Num(marginValue)
        }
        call(request).foreach { completed =>
          activeSnapshot = Some(completed)
          status.setText(s"Match completed: ${string(value(completed, "result"), "description", kind)}")
          returnToHome()
        }
      } catch { case error: Exception => showError(Option(error.getMessage).getOrElse("Invalid match result.")) }
    }
  }

  private def returnToHome(): Unit = {
    activeSnapshot = None
    frame.setContentPane(buildHome())
    frame.revalidate(); frame.repaint()
  }

  private def resumeSavedMatch(): Unit = {
    val selected = historyList.getSelectedIndex
    if selected < 0 || selected >= historyIds.size then {
      showError("Select a saved match from the list first.")
      return
    }
    call(ujson.Obj("command" -> "open_match", "match_id" -> historyIds(selected))).foreach { snapshot =>
      activeSnapshot = Some(snapshot)
      latestInnings(snapshot).foreach { innings =>
        selectedBowlerId = array(innings, "deliveries").lastOption
          .map(d => value(d, "bowler_id").strOpt.getOrElse(""))
          .filter(_.nonEmpty)
      }
      if latestInnings(snapshot).isEmpty then {
        val toss = value(snapshot, "toss")
        val winner = string(toss, "winner_team_id", "team-a")
        val decision = string(toss, "decision", "bat")
        val other = array(snapshot, "teams").find(t => string(t, "team_id") != winner)
          .map(t => string(t, "team_id")).getOrElse("team-b")
        startInningsDialog(snapshot, if decision == "bat" then winner else other)
      } else if latestInnings(snapshot).exists(i => value(i, "closed").boolOpt.contains(true)) then {
        continueAfterClosedInnings(snapshot)
      } else showScoring()
    }
  }

  private def refreshHistory(): Unit = {
    call(ujson.Obj("command" -> "list_matches")).foreach { result =>
      historyModel.clear()
      historyIds.clear()
      array(result, "matches").foreach { matchRow =>
        val id = string(matchRow, "match_id")
        val teams = string(matchRow, "teams", "Teams not recorded")
        val line = s"$teams  •  ${string(matchRow, "format").toUpperCase}  •  ${string(matchRow, "status")}  •  ${int(matchRow, "runs")} runs"
        historyIds += id
        historyModel.addElement(line)
      }
      status.setText(s"${historyIds.size} saved matches in the shared SQLite database.")
    }
  }

  private def refreshFromService(): Unit = activeSnapshot.foreach { snapshot =>
    val teams = array(snapshot, "teams")
    val teamA = teams.headOption.map(t => string(t, "name")).getOrElse("Team A")
    val teamB = teams.drop(1).headOption.map(t => string(t, "name")).getOrElse("Team B")
    latestInnings(snapshot).foreach { innings =>
      val batting = teamById(snapshot, string(innings, "batting_team_id"))
      scoreTitle.setText(s"${int(innings, "runs")}/${int(innings, "wickets")}   (${string(innings, "overs")} ov)")
      scoreDetails.setText(s"${string(batting, "name")}  •  $teamA vs $teamB  •  ${string(snapshot, "format").toUpperCase}  •  RR ${if int(innings, "legal_balls") == 0 then "0.00" else f"${int(innings, "runs") * 6.0 / int(innings, "legal_balls")}%.2f"}")
      strikerLabel.setText("Striker: " + value(innings, "striker_id").strOpt.map(playerName(snapshot, _)).getOrElse("Awaiting batter"))
      nonStrikerLabel.setText("Non-striker: " + value(innings, "non_striker_id").strOpt.map(playerName(snapshot, _)).getOrElse("Awaiting batter"))
      bowlerLabel.setText("Bowler: " + selectedBowlerId.map(playerName(snapshot, _)).getOrElse("Select bowler"))
      overText.setText(array(value(innings, "analytics"), "overs").map { over =>
        s"Over ${int(over, "over")}: ${int(over, "runs")} runs, ${int(over, "wickets")} wickets"
      }.mkString("\n"))
      renderScorecard(snapshot)
      renderAnalytics(snapshot)
      status.setText(if value(snapshot, "can_undo").boolOpt.contains(true) then "Scoring saved to SQLite. Undo is available." else "Scoring saved to SQLite.")
    }
  }

  private def renderScorecard(snapshot: ujson.Value): Unit = {
    scorecardModel.clear()
    array(snapshot, "innings").foreach { innings =>
      val team = teamById(snapshot, string(innings, "batting_team_id"))
      scorecardModel.addElement(s"INNINGS ${int(innings, "number")}: ${string(team, "name")}  ${int(innings, "runs")}/${int(innings, "wickets")} (${string(innings, "overs")} ov)")
      scorecardModel.addElement("BATTER                  RUNS  BALLS  4s  6s")
      array(innings, "batting").foreach { row =>
        scorecardModel.addElement(f"  ${playerName(snapshot, string(row, "player_id"))}%-22s ${int(row, "runs")}%4d ${int(row, "balls")}%6d ${int(row, "fours")}%3d ${int(row, "sixes")}%3d")
      }
      scorecardModel.addElement("BOWLER                   OVERS  MAIDENS  RUNS  WKTS")
      array(innings, "bowling").foreach { row =>
        val legal = int(row, "legal_balls")
        scorecardModel.addElement(s"  ${playerName(snapshot, string(row, "player_id"))}  ${legal / 6}.${legal % 6}     ${int(row, "maidens")}       ${int(row, "runs")}    ${int(row, "wickets")}")
      }
    }
  }

  private def renderAnalytics(snapshot: ujson.Value): Unit = {
    val fieldRows = scala.collection.mutable.ArrayBuffer("PLAYER                  C   ST  RO  TOTAL")
    val fallRows = scala.collection.mutable.ArrayBuffer.empty[String]
    array(snapshot, "innings").foreach { innings =>
      val team = teamById(snapshot, string(innings, "batting_team_id"))
      fallRows += s"INNINGS ${int(innings, "number")}: ${string(team, "name")}"
      val analytics = value(innings, "analytics")
      array(analytics, "fielding").foreach { row =>
        fieldRows += f"${playerName(snapshot, string(row, "fielder_id"))}%-22s ${int(row, "catches")}%3d ${int(row, "stumpings")}%3d ${int(row, "run_outs")}%3d ${int(row, "dismissals")}%5d"
      }
      array(analytics, "fall_of_wickets").foreach { row =>
        fallRows += s"  ${int(row, "wicket")}  ${int(row, "score")}/${int(row, "wicket")}  ${playerName(snapshot, string(row, "batter_id"))}  (${string(row, "overs")} ov)"
      }
      array(analytics, "partnerships").foreach { row =>
        fallRows += s"  Partnership ${int(row, "wicket")}: ${int(row, "runs")} runs"
      }
    }
    fieldingText.setText(fieldRows.mkString("\n"))
    fallText.setText(fallRows.mkString("\n"))
    val spellRows = scala.collection.mutable.ArrayBuffer("BOWLER                  SPELL  OVERS  RUNS  WKTS  ECON")
    array(snapshot, "innings").foreach { innings =>
      array(value(innings, "analytics"), "bowling_spells").foreach { row =>
        val legal = int(row, "legal_balls")
        val economy = value(row, "economy").numOpt.getOrElse(0.0)
        spellRows += f"${playerName(snapshot, string(row, "bowler_id"))}%-22s ${int(row, "spell_number")}%5d ${legal / 6}.${legal % 6}  ${int(row, "runs")}%4d ${int(row, "wickets")}%4d $economy%5.2f"
      }
    }
    spellText.setText(spellRows.mkString("\\n"))
    val matchAnalytics = value(snapshot, "match_analytics")
    val comparison = value(matchAnalytics, "innings_comparison")
    comparisonText.setText(
      if comparison == ujson.Null then "Innings comparison becomes available after the second innings."
      else s"First innings: ${int(comparison, "first_runs")}/${int(comparison, "first_wickets")}\\n" +
        s"Second innings: ${int(comparison, "second_runs")}/${int(comparison, "second_wickets")}\\n" +
        s"Run difference: ${int(comparison, "run_difference")}\\n" +
        s"Run-rate difference: ${value(comparison, "run_rate_difference").numOpt.getOrElse(0.0)}\\n" +
        s"Leader: ${string(comparison, "leader")}"
    )
    val chase = value(matchAnalytics, "chase_progress")
    chaseText.setText(
      if chase == ujson.Null then "Chase progress is available during a limited-overs second innings."
      else s"Target: ${int(chase, "target")}\\nScore: ${int(chase, "score")}\\n" +
        s"Runs required: ${int(chase, "runs_required")}\\nBalls remaining: ${int(chase, "balls_remaining")}\\n" +
        s"Current run rate: ${value(chase, "current_run_rate").numOpt.getOrElse(0.0)}\\n" +
        s"Required run rate: ${value(chase, "required_run_rate").numOpt.map(_.toString).getOrElse("—")}\\n" +
        s"Status: ${string(chase, "status")}"
    )
    val awardRows = scala.collection.mutable.ArrayBuffer("PLAYER                  RUNS  WKTS  FIELD  POINTS")
    array(snapshot, "player_of_match").foreach { row =>
      awardRows += f"${playerName(snapshot, string(row, "player_id"))}%-22s ${int(row, "batting_runs")}%4d ${int(row, "wickets")}%5d ${int(row, "fielding_dismissals")}%6d ${int(row, "points")}%7d"
    }
    awardsText.setText(awardRows.mkString("\n"))
  }

  private def showError(message: String): Unit =
    JOptionPane.showMessageDialog(frame, message, "CricketKit", JOptionPane.ERROR_MESSAGE)
}
