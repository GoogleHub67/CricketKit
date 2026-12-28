"""Tkinter desktop application for live CricketKit scoring.

Run with: python -m cricketkit.app
"""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from pathlib import Path

from cricketkit.application import CricketScorer, MatchSetup, create_match
from cricketkit.bridge import Bridge
from cricketkit.matches import MatchFormat, TossDecision
from cricketkit.scoring import DismissalType, PreDeliveryRunOut, RunOutDetails
from cricketkit.storage import SQLiteStore


class CricketKitApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("CricketKit")
        self.geometry("1120x760")
        self.minsize(900, 650)
        self.configure(bg="#101820")
        self.scorer: CricketScorer | None = None
        self.bridge: Bridge | None = None
        self._build_shell()
        self.show_setup()

    def _build_shell(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#101820")
        style.configure("Panel.TFrame", background="#1b2a36")
        style.configure("TLabel", background="#101820", foreground="#edf3f7", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 25, "bold"), foreground="#f5f8fa")
        style.configure("Muted.TLabel", foreground="#a9bac7")
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8))
        style.configure("Accent.TButton", background="#00a878", foreground="white")
        style.map("Accent.TButton", background=[("active", "#008f66")])
        style.configure("TEntry", padding=7)
        style.configure("TCombobox", padding=6)
        self.header = ttk.Frame(self, padding=(24, 18))
        self.header.pack(fill="x")
        ttk.Label(self.header, text="CRICKETKIT", style="Title.TLabel").pack(side="left")
        ttk.Label(self.header, text="OFFLINE MATCH SCORER  •  v1.10.0", style="Muted.TLabel").pack(side="right")
        self.content = ttk.Frame(self, padding=(24, 8, 24, 24))
        self.content.pack(fill="both", expand=True)

    def _clear(self) -> None:
        for child in self.content.winfo_children():
            child.destroy()

    def show_setup(self) -> None:
        self._clear()
        ttk.Label(self.content, text="Create a match", style="Title.TLabel").pack(anchor="w", pady=(0, 6))
        ttk.Label(self.content, text="Set up both squads, choose the toss, and get scoring.", style="Muted.TLabel").pack(anchor="w", pady=(0, 18))
        grid = ttk.Frame(self.content, style="Panel.TFrame", padding=18)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        self.team_a = tk.StringVar(value="Team A")
        self.team_b = tk.StringVar(value="Team B")
        self.players_a = tk.StringVar(value=", ".join(f"A Player {i}" for i in range(1, 12)))
        self.players_b = tk.StringVar(value=", ".join(f"B Player {i}" for i in range(1, 12)))
        self.format_var = tk.StringVar(value="T20")
        self.toss_var = tk.StringVar(value="Team A")
        self.decision_var = tk.StringVar(value="Bat")
        self.venue_var = tk.StringVar()
        self.city_var = tk.StringVar()
        self.country_var = tk.StringVar(value="India")

        def field(parent, label, variable, row, column, width=44):
            box = ttk.Frame(parent, style="Panel.TFrame")
            box.grid(row=row, column=column, sticky="ew", padx=8, pady=7)
            ttk.Label(box, text=label).pack(anchor="w", pady=(0, 5))
            ttk.Entry(box, textvariable=variable, width=width).pack(fill="x")

        field(grid, "Team A name", self.team_a, 0, 0)
        field(grid, "Team B name", self.team_b, 0, 1)
        field(grid, "Team A players (11, comma-separated)", self.players_a, 1, 0)
        field(grid, "Team B players (11, comma-separated)", self.players_b, 1, 1)
        field(grid, "Venue", self.venue_var, 2, 0)
        field(grid, "City", self.city_var, 2, 1)
        field(grid, "Country", self.country_var, 3, 0)
        options = ttk.Frame(grid, style="Panel.TFrame")
        options.grid(row=3, column=1, sticky="ew", padx=8, pady=7)
        ttk.Label(options, text="Match format").pack(anchor="w")
        ttk.Combobox(options, textvariable=self.format_var, values=("T10", "T20", "ODI", "TEST"), state="readonly").pack(fill="x", pady=(5, 8))
        ttk.Label(options, text="Toss winner").pack(anchor="w")
        ttk.Combobox(options, textvariable=self.toss_var, values=("Team A", "Team B"), state="readonly").pack(fill="x", pady=(5, 8))
        ttk.Label(options, text="Toss decision").pack(anchor="w")
        ttk.Combobox(options, textvariable=self.decision_var, values=("Bat", "Bowl"), state="readonly").pack(fill="x", pady=(5, 0))
        actions = ttk.Frame(self.content)
        actions.pack(fill="x", pady=16)
        ttk.Button(actions, text="Match history", command=self.show_history).pack(side="left")
        ttk.Button(actions, text="Create match and open scorer", style="Accent.TButton", command=self._create_match).pack(side="right")

    def show_history(self) -> None:
        self._clear()
        ttk.Label(self.content, text="Match history", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        database = Path.home() / ".cricketkit" / "cricketkit.db"
        store = SQLiteStore(database)
        store.initialize()
        rows = store.list_recent_matches()
        table = ttk.Treeview(self.content, columns=("teams", "format", "date", "status", "score"), show="headings")
        for key, label in (("teams", "Match"), ("format", "Format"), ("date", "Date"), ("status", "Status"), ("score", "Runs")):
            table.heading(key, text=label)
        table.column("teams", width=340)
        table.pack(fill="both", expand=True)
        for row in rows:
            table.insert("", "end", iid=row["match_id"], values=(
                row["teams"] or "Unknown teams", row["format"].upper(),
                row["scheduled_date"] or "—", row["status"],
                f'{row["runs"]} runs • {row["innings_count"]} innings',
            ))
        if not rows:
            ttk.Label(self.content, text="No saved matches yet.", style="Muted.TLabel").pack(anchor="w", pady=12)
        actions = ttk.Frame(self.content)
        actions.pack(fill="x", pady=12)
        ttk.Button(actions, text="Back to setup", command=self.show_setup).pack(side="left")
        ttk.Button(
            actions, text="Resume selected match", style="Accent.TButton",
            command=lambda: self._resume_saved_match(table.selection()[0] if table.selection() else ""),
        ).pack(side="right")

    def _resume_saved_match(self, match_id: str) -> None:
        if not match_id:
            messagebox.showinfo("Select a match", "Choose a saved match first.", parent=self)
            return
        try:
            database = Path.home() / ".cricketkit" / "cricketkit.db"
            self.bridge = Bridge(database)
            self.bridge.dispatch({"command": "open_match", "match_id": match_id})
            self.scorer = self.bridge.scorers[match_id]
            innings = self.scorer.current_innings
            if innings is None:
                self.show_innings_setup()
                return
            if innings.deliveries:
                self.active_bowler = innings.deliveries[-1].bowler_id
            else:
                fielding_id = (
                    self.scorer.match.team_b.team_id
                    if self.scorer.session.batting_team_ids[-1] == self.scorer.match.team_a.team_id
                    else self.scorer.match.team_a.team_id
                )
                self.active_bowler = self.scorer.team_by_id(fielding_id).players[0].player_id
            self.show_scoring()
        except Exception as exc:
            messagebox.showerror("Could not resume match", str(exc), parent=self)

    def _create_match(self) -> None:
        try:
            a_names = tuple(name.strip() for name in self.players_a.get().split(","))
            b_names = tuple(name.strip() for name in self.players_b.get().split(","))
            team_a_id, team_b_id = "team-a", "team-b"
            setup = MatchSetup(
                self.team_a.get(), self.team_b.get(), a_names, b_names,
                MatchFormat(self.format_var.get().lower()),
                team_a_id if self.toss_var.get() == "Team A" else team_b_id,
                TossDecision(self.decision_var.get().lower()),
                self.venue_var.get(), self.city_var.get(), self.country_var.get(),
            )
            match = create_match(setup)
            database = Path.home() / ".cricketkit" / "cricketkit.db"
            database.parent.mkdir(parents=True, exist_ok=True)
            self.scorer = CricketScorer(match, database)
            self.show_innings_setup()
        except Exception as exc:
            messagebox.showerror("Could not create match", str(exc), parent=self)

    def _player_choices(self, team_id: str) -> list[str]:
        assert self.scorer is not None
        team = self.scorer.team_by_id(team_id)
        return [f"{p.name} [{p.player_id}]" for p in team.players]

    @staticmethod
    def _player_id(choice: str) -> str:
        return choice.rsplit("[", 1)[1][:-1]

    def show_innings_setup(self) -> None:
        assert self.scorer is not None
        self._clear()
        number = len(self.scorer.session.innings) + 1
        ttk.Label(self.content, text=f"Set up innings {number}", style="Title.TLabel").pack(anchor="w", pady=(0, 14))
        teams = (self.scorer.match.team_a, self.scorer.match.team_b)
        expected = teams[0].team_id
        if self.scorer.session.innings:
            last_batting = self.scorer.session.batting_team_ids[-1]
            expected = teams[1].team_id if last_batting == teams[0].team_id else teams[0].team_id
        elif self.scorer.match.toss:
            toss = self.scorer.match.toss
            expected = toss.winner_team_id if toss.decision is TossDecision.BAT else (teams[1].team_id if toss.winner_team_id == teams[0].team_id else teams[0].team_id)
        elif self.scorer.session.batting_team_ids:
            previous = self.scorer.session.batting_team_ids[-1]
            expected = teams[1].team_id if previous == teams[0].team_id else teams[0].team_id
        self.batting_team = tk.StringVar(value=self.scorer.team_by_id(expected).name)
        self.striker = tk.StringVar()
        self.non_striker = tk.StringVar()
        self.bowler = tk.StringVar()
        self.over_limit = tk.StringVar(value=str(self.scorer.match.format.scheduled_overs or 0))
        panel = ttk.Frame(self.content, style="Panel.TFrame", padding=20)
        panel.pack(fill="x")
        ttk.Label(panel, text="Batting team").grid(row=0, column=0, sticky="w", padx=8, pady=8)
        ttk.Combobox(panel, textvariable=self.batting_team, values=[t.name for t in teams], state="readonly").grid(row=0, column=1, sticky="ew", padx=8, pady=8)
        ttk.Label(panel, text="Opening striker").grid(row=1, column=0, sticky="w", padx=8, pady=8)
        ttk.Label(panel, text="Non-striker").grid(row=2, column=0, sticky="w", padx=8, pady=8)
        self.striker_box = ttk.Combobox(panel, textvariable=self.striker, state="readonly")
        self.non_striker_box = ttk.Combobox(panel, textvariable=self.non_striker, state="readonly")
        self.striker_box.grid(row=1, column=1, sticky="ew", padx=8, pady=8)
        self.non_striker_box.grid(row=2, column=1, sticky="ew", padx=8, pady=8)
        ttk.Label(panel, text="Opening bowler").grid(row=3, column=0, sticky="w", padx=8, pady=8)
        self.bowler_box = ttk.Combobox(panel, textvariable=self.bowler, state="readonly")
        self.bowler_box.grid(row=3, column=1, sticky="ew", padx=8, pady=8)
        ttk.Label(panel, text="Overs (0 = unlimited/Test)").grid(row=4, column=0, sticky="w", padx=8, pady=8)
        ttk.Entry(panel, textvariable=self.over_limit).grid(row=4, column=1, sticky="ew", padx=8, pady=8)
        panel.columnconfigure(1, weight=1)
        def update_players(*_):
            batting = next(t for t in teams if t.name == self.batting_team.get())
            fielding = next(t for t in teams if t.team_id != batting.team_id)
            self.striker_box["values"] = self._player_choices(batting.team_id)
            self.non_striker_box["values"] = self._player_choices(batting.team_id)
            self.bowler_box["values"] = self._player_choices(fielding.team_id)
            self.striker.set(self.striker_box["values"][0])
            self.non_striker.set(self.non_striker_box["values"][1])
            self.bowler.set(self.bowler_box["values"][0])
        self.batting_team.trace_add("write", update_players)
        update_players()
        ttk.Button(self.content, text="Start innings", style="Accent.TButton", command=self._start_innings).pack(anchor="e", pady=16)

    def _start_innings(self) -> None:
        assert self.scorer is not None
        try:
            team = next(t for t in (self.scorer.match.team_a, self.scorer.match.team_b) if t.name == self.batting_team.get())
            limit = int(self.over_limit.get())
            self.scorer.start_innings(
                team.team_id, self._player_id(self.striker.get()), self._player_id(self.non_striker.get()),
                max_overs=limit or None,
            )
            self.active_bowler = self._player_id(self.bowler.get())
            self.show_scoring()
        except Exception as exc:
            messagebox.showerror("Could not start innings", str(exc), parent=self)

    def show_scoring(self) -> None:
        assert self.scorer is not None and self.scorer.current_innings is not None
        self._clear()
        innings = self.scorer.current_innings
        team = self.scorer.batting_team
        ttk.Label(self.content, text=team.name, style="Title.TLabel").pack(anchor="w")
        self.score_label = ttk.Label(self.content, text="", font=("Segoe UI", 34, "bold"), foreground="#00d69a", background="#101820")
        self.score_label.pack(anchor="w", pady=(8, 2))
        self.overs_label = ttk.Label(self.content, text="", style="Muted.TLabel")
        self.overs_label.pack(anchor="w", pady=(0, 18))
        panel = ttk.Frame(self.content, style="Panel.TFrame", padding=18)
        panel.pack(fill="x")
        self.runs_var = tk.StringVar(value="0")
        self.extra_var = tk.StringVar(value="None")
        self.dismissal_var = tk.StringVar(value="None")
        self.dismissed_var = tk.StringVar()
        self.fielder_var = tk.StringVar()
        self.bowler_var = tk.StringVar(value=f"{self.scorer.player_name(self.active_bowler)} [{self.active_bowler}]")
        ttk.Label(panel, text="Completed runs off bat").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        ttk.Combobox(panel, textvariable=self.runs_var, values=("0", "1", "2", "3", "4", "5", "6"), state="readonly", width=10).grid(row=0, column=1, padx=6, pady=6)
        ttk.Label(panel, text="Extras").grid(row=0, column=2, sticky="w", padx=6, pady=6)
        ttk.Combobox(panel, textvariable=self.extra_var, values=("None", "Wide", "No-ball", "Bye", "Leg-bye"), state="readonly", width=12).grid(row=0, column=3, padx=6, pady=6)
        ttk.Label(panel, text="Dismissal").grid(row=1, column=0, sticky="w", padx=6, pady=6)
        self.dismissal_box = ttk.Combobox(panel, textvariable=self.dismissal_var, values=("None",) + tuple(k.value for k in DismissalType if k not in (DismissalType.TIMED_OUT, DismissalType.RETIRED_OUT)), state="readonly", width=18)
        self.dismissal_box.grid(row=1, column=1, padx=6, pady=6)
        ttk.Label(panel, text="Dismissed batter").grid(row=1, column=2, sticky="w", padx=6, pady=6)
        self.dismissed_box = ttk.Combobox(panel, textvariable=self.dismissed_var, state="readonly", width=24)
        self.dismissed_box.grid(row=1, column=3, padx=6, pady=6)
        ttk.Label(panel, text="Bowler").grid(row=2, column=0, sticky="w", padx=6, pady=6)
        self.bowler_box = ttk.Combobox(panel, textvariable=self.bowler_var, values=self._player_choices(self._fielding_team_id()), state="readonly", width=24)
        self.bowler_box.grid(row=2, column=1, padx=6, pady=6)
        ttk.Label(panel, text="Fielder (catches/stumpings)").grid(row=2, column=2, sticky="w", padx=6, pady=6)
        self.fielder_box = ttk.Combobox(panel, textvariable=self.fielder_var, values=self._player_choices(self._fielding_team_id()), state="readonly", width=24)
        self.fielder_box.grid(row=2, column=3, padx=6, pady=6)
        quick = ttk.Frame(panel, style="Panel.TFrame")
        quick.grid(row=3, column=0, columnspan=4, sticky="ew", padx=6, pady=4)
        for runs in (0, 1, 2, 3, 4, 6):
            ttk.Button(quick, text=str(runs), command=lambda value=runs: self._quick_score(value)).pack(side="left", padx=3)
        ttk.Button(panel, text="Record delivery", style="Accent.TButton", command=self._record).grid(row=4, column=0, columnspan=4, sticky="ew", padx=6, pady=8)
        actions = ttk.Frame(self.content)
        actions.pack(fill="x")
        ttk.Button(actions, text="Non-striker leaving early…", command=self._pre_delivery_run_out).pack(side="left")
        ttk.Button(actions, text="Undo last event", command=self._undo).pack(side="left", padx=8)
        ttk.Button(actions, text="Scorecards", command=self._show_scorecards).pack(side="left", padx=8)
        self.delivery_log = tk.Listbox(self.content, height=8, bg="#1b2a36", fg="#edf3f7", borderwidth=0, highlightthickness=0, font=("Consolas", 10))
        self.delivery_log.pack(fill="both", expand=True, pady=14)
        self.replacement = tk.StringVar()
        self.replacement_box = ttk.Combobox(self.content, textvariable=self.replacement, state="readonly")
        ttk.Button(self.content, text="Replace dismissed batter", command=self._replace).pack(anchor="e")
        ttk.Button(self.content, text="Close innings / continue", command=self._close_innings).pack(anchor="e", pady=(8, 0))
        self._refresh_score()

    def _fielding_team_id(self) -> str:
        assert self.scorer is not None
        batting_id = self.scorer.session.batting_team_ids[-1]
        return self.scorer.match.team_b.team_id if batting_id == self.scorer.match.team_a.team_id else self.scorer.match.team_a.team_id

    def _record(self) -> None:
        assert self.scorer is not None and self.scorer.current_innings is not None
        try:
            kind = None if self.dismissal_var.get() == "None" else DismissalType(self.dismissal_var.get())
            innings = self.scorer.current_innings
            dismissed = None
            if kind is not None:
                active = [innings.striker_id, innings.non_striker_id]
                if self.dismissed_var.get():
                    dismissed = self._player_id(self.dismissed_var.get())
                else:
                    dismissed = active[0]
                fielder = self._player_id(self.fielder_var.get()) if self.fielder_var.get() else None
            else:
                fielder = None
            extras = {"None": {}, "Wide": {"wides": 1}, "No-ball": {"no_balls": 1}, "Bye": {"byes": 1}, "Leg-bye": {"leg_byes": 1}}[self.extra_var.get()]
            run_out = None
            obstruction_prevented_catch = False
            obstruction_not_out_end = None
            batters_crossed = False
            running_runs = None
            batter_runs = int(self.runs_var.get())
            if self.extra_var.get() == "Wide":
                running_runs = simpledialog.askinteger(
                    "Running extras", "Completed runs by running, excluding the Wide/No-ball penalty:",
                    minvalue=0, initialvalue=0, parent=self,
                )
                if running_runs is None:
                    return
            if kind is DismissalType.RUN_OUT:
                crossed = messagebox.askyesno(
                    "Run out", "Had the batters crossed at the instant the wicket was broken?",
                    parent=self,
                )
                touched = messagebox.askyesno(
                    "Run out", "Had the delivered ball contacted a fielder before the wicket was broken?",
                    parent=self,
                )
                attempting = True
                keeper_only = False
                if self.extra_var.get() == "No-ball" and dismissed == innings.striker_id:
                    attempting = messagebox.askyesno(
                        "No-ball run out", "Was the striker attempting a run?", parent=self,
                    )
                    keeper_only = messagebox.askyesno(
                        "No-ball run out", "Was the wicket broken by the wicket-keeper alone, without another fielder intervening?",
                        parent=self,
                    )
                completed = batter_runs + (running_runs or 0)
                if self.extra_var.get() == "Bye":
                    completed += 1
                elif self.extra_var.get() == "Leg-bye":
                    completed += 1
                run_out = RunOutDetails(
                    completed_runs=completed,
                    crossed_at_dismissal=crossed,
                    ball_touched_fielder=touched,
                    striker_attempting_run=attempting,
                    wicketkeeper_only=keeper_only,
                )
            if kind is DismissalType.OBSTRUCTING_FIELD:
                batters_crossed = messagebox.askyesno(
                    "Obstructing the field", "Had the batters crossed at the instant of the obstruction?",
                    parent=self,
                )
                obstruction_prevented_catch = messagebox.askyesno(
                    "Obstructing the field",
                    "Did the obstruction or distraction prevent the striker being caught?",
                    parent=self,
                )
                if obstruction_prevented_catch:
                    obstruction_not_out_end = "striker" if messagebox.askyesno(
                        "Obstructing the field",
                        "Did the fielding captain choose the striker's end for the not-out batter?",
                        parent=self,
                    ) else "non_striker"
            self.scorer.record_delivery(
                batter_runs=batter_runs, bowler_id=self._player_id(self.bowler_var.get()),
                dismissal_type=kind, dismissed_player_id=dismissed, fielder_id=fielder,
                run_out=run_out, obstruction_prevented_catch=obstruction_prevented_catch,
                obstruction_not_out_end=obstruction_not_out_end, batters_crossed=batters_crossed,
                running_runs=running_runs, **extras,
            )
            self.delivery_log.insert("end", f"{innings.overs}  +{self.runs_var.get()}  {self.extra_var.get()}  {kind.value if kind else ''}")
            self.dismissed_box["values"] = [self.scorer.player_name(pid) + f" [{pid}]" for pid in (innings.striker_id, innings.non_striker_id) if pid]
            self.dismissed_var.set("")
            if innings.striker_id is None or innings.non_striker_id is None:
                batting = self.scorer.batting_team
                active = {innings.striker_id, innings.non_striker_id}
                self.replacement_box["values"] = [f"{p.name} [{p.player_id}]" for p in batting.players if p.player_id not in active]
                self.replacement_box.pack(fill="x", pady=6)
            self._refresh_score()
        except Exception as exc:
            messagebox.showerror("Delivery rejected", str(exc), parent=self)

    def _pre_delivery_run_out(self) -> None:
        assert self.scorer is not None and self.scorer.current_innings is not None
        innings = self.scorer.current_innings
        if innings.non_striker_id is None:
            messagebox.showerror("Law 38.3", "There is no active non-striker.", parent=self)
            return
        left_early = messagebox.askyesno(
            "Law 38.3", "Was the non-striker out of their ground before the bowler's arm reached its highest point?",
            parent=self,
        )
        if not left_early:
            return
        wicket_broken = messagebox.askyesno(
            "Law 38.3", "Did the bowler break the non-striker's wicket while holding or throwing the ball?",
            parent=self,
        )
        if not wicket_broken:
            return
        broken_in_window = messagebox.askyesno(
            "Law 38.3", "Was the wicket broken before the bowler's arm reached its highest point?",
            parent=self,
        )
        if not broken_in_window:
            return
        delivered = messagebox.askyesno("Law 38.3", "Was the ball subsequently delivered?", parent=self)
        appealed = messagebox.askyesno("Appeal", "Was an appeal made?", parent=self)
        if not appealed:
            messagebox.showinfo("Law 38.3", "No dismissal recorded. If the ball was delivered, record that delivery normally; if not, the umpire's Dead ball procedure applies.", parent=self)
            return
        try:
            self.scorer.record_pre_delivery_run_out(PreDeliveryRunOut(
                non_striker_id=innings.non_striker_id,
                left_before_arm_high_point=True,
                wicket_broken_by_bowler=True,
                ball_delivered=delivered,
                wicket_broken_before_arm_high_point=True,
                appealed=True,
            ))
            self.delivery_log.insert("end", f"{innings.overs}  W  non-striker run out (pre-delivery; no ball)")
            self._refresh_score()
        except Exception as exc:
            messagebox.showerror("Run out rejected", str(exc), parent=self)

    def _quick_score(self, runs: int) -> None:
        self.runs_var.set(str(runs))
        self.extra_var.set("None")
        self.dismissal_var.set("None")
        self._record()

    def _undo(self) -> None:
        assert self.scorer is not None
        try:
            self.scorer.undo_last_delivery()
            if self.delivery_log.size():
                self.delivery_log.delete("end")
            self._refresh_score()
        except Exception as exc:
            messagebox.showerror("Cannot undo", str(exc), parent=self)

    def _show_scorecards(self) -> None:
        assert self.scorer is not None and self.scorer.current_innings is not None
        innings = self.scorer.current_innings
        window = tk.Toplevel(self)
        window.title("CricketKit scorecards")
        window.geometry("980x760")
        window.configure(bg="#101820")
        ttk.Label(window, text="Batting", style="Title.TLabel").pack(anchor="w", padx=18, pady=(16, 8))
        batting = ttk.Treeview(window, columns=("batter", "runs", "balls", "4s", "6s", "dismissal"), show="headings", height=8)
        for key, label, width in (("batter", "Batter", 160), ("runs", "Runs", 65), ("balls", "Balls", 65), ("4s", "4s", 50), ("6s", "6s", 50), ("dismissal", "Dismissal", 160)):
            batting.heading(key, text=label)
            batting.column(key, width=width, anchor="center")
        batting.pack(fill="x", padx=18)
        for card in innings.batting_scorecard:
            batting.insert("", "end", values=(self.scorer.player_name(card.player_id), card.runs, card.balls_faced, card.fours, card.sixes, card.dismissal or "not out"))
        ttk.Label(window, text="Bowling", style="Title.TLabel").pack(anchor="w", padx=18, pady=(16, 8))
        bowling = ttk.Treeview(window, columns=("overs", "maidens", "runs", "wickets", "wides", "no_balls", "economy"), show="headings", height=7)
        for key, label in (("overs", "Overs"), ("maidens", "M"), ("runs", "Runs"), ("wickets", "W"), ("wides", "Wd"), ("no_balls", "Nb"), ("economy", "Economy")):
            bowling.heading(key, text=label)
            bowling.column(key, width=100, anchor="center")
        bowling.pack(fill="x", padx=18)
        for card in innings.bowling_scorecard:
            bowling.insert("", "end", values=(card.overs, card.maidens, card.runs_conceded, card.wickets, card.wides, card.no_balls, f"{card.economy:.2f}"))
        ttk.Label(window, text="Overs", style="Title.TLabel").pack(anchor="w", padx=18, pady=(16, 8))
        over_log = tk.Listbox(window, height=5, bg="#1b2a36", fg="#edf3f7", borderwidth=0)
        over_log.pack(fill="both", expand=True, padx=18, pady=(0, 14))
        for over in innings.over_history:
            over_log.insert("end", f"Over {over.number}: " + "  ".join(str(ball.total_runs) for ball in over.deliveries))
        from cricketkit.analytics import bowling_spells, innings_analytics
        analysis = innings_analytics(innings.deliveries)
        ttk.Label(window, text="Partnerships and fall of wickets", style="Title.TLabel").pack(anchor="w", padx=18, pady=(12, 6))
        details = tk.Listbox(window, height=5, bg="#1b2a36", fg="#edf3f7", borderwidth=0)
        details.pack(fill="x", padx=18)
        for stand in analysis.partnerships:
            details.insert("end", f"Partnership {stand.wicket}: {stand.runs} runs from {stand.legal_balls} legal balls")
        for fall in analysis.fall_of_wickets:
            details.insert("end", f"Fall of wicket {fall.wicket}: {fall.score} at {fall.overs} ov")
        ttk.Label(window, text="Bowling spells", style="Title.TLabel").pack(anchor="w", padx=18, pady=(10, 6))
        spells = tk.Listbox(window, height=4, bg="#1b2a36", fg="#edf3f7", borderwidth=0)
        spells.pack(fill="x", padx=18)
        for spell in bowling_spells(innings.deliveries):
            spells.insert("end", f"{self.scorer.player_name(spell.bowler_id)}: spell {spell.spell_number}, {spell.overs} ov, {spell.runs_conceded} runs, {spell.wickets} wickets")

    def _close_innings(self) -> None:
        assert self.scorer is not None
        try:
            self.scorer.close_innings()
            innings_limit = 4 if self.scorer.match.format is MatchFormat.TEST else 2
            if len(self.scorer.session.innings) < innings_limit:
                self.show_innings_setup()
            else:
                self.show_match_summary()
        except Exception as exc:
            messagebox.showerror("Could not close innings", str(exc), parent=self)

    def show_match_summary(self) -> None:
        assert self.scorer is not None
        self._clear()
        ttk.Label(self.content, text="Innings summary", style="Title.TLabel").pack(anchor="w", pady=(0, 14))
        panel = ttk.Frame(self.content, style="Panel.TFrame", padding=18)
        panel.pack(fill="x")
        for index, innings in enumerate(self.scorer.session.innings):
            team = self.scorer.team_by_id(self.scorer.session.batting_team_ids[index])
            ttk.Label(
                panel,
                text=f"{team.name}  {innings.total_runs}/{innings.wickets}  ({innings.overs} overs)",
                font=("Segoe UI", 15, "bold"),
            ).pack(anchor="w", pady=7)
        ttk.Label(
            self.content,
            text="All scheduled innings have been entered. Match result entry and resume support are planned for a future release.",
            style="Muted.TLabel",
            wraplength=800,
        ).pack(anchor="w", pady=18)
        ttk.Button(self.content, text="Create another match", style="Accent.TButton", command=self.show_setup).pack(anchor="e")

    def _replace(self) -> None:
        assert self.scorer is not None and self.scorer.current_innings is not None
        try:
            innings = self.scorer.current_innings
            end = "striker" if innings.striker_id is None else "non_striker"
            self.scorer.replace_batter(self._player_id(self.replacement.get()), end=end)
            self.replacement_box.pack_forget()
            self._refresh_score()
        except Exception as exc:
            messagebox.showerror("Could not replace batter", str(exc), parent=self)

    def _refresh_score(self) -> None:
        assert self.scorer is not None and self.scorer.current_innings is not None
        innings = self.scorer.current_innings
        self.score_label.configure(text=f"{innings.total_runs}/{innings.wickets}")
        self.overs_label.configure(text=f"Overs {innings.overs}  •  Run rate {innings.total_runs * 6 / innings.legal_balls if innings.legal_balls else 0:.2f}  •  Wickets {innings.wickets}")
        self.dismissed_box["values"] = [f"{self.scorer.player_name(pid)} [{pid}]" for pid in (innings.striker_id, innings.non_striker_id) if pid]

    def run(self) -> None:
        self.mainloop()


def main() -> None:
    CricketKitApp().run()


if __name__ == "__main__":
    main()
