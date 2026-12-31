import 'dart:math';

import 'package:flutter/material.dart';

enum _LocalShot { defend, balanced, attack }

class LocalMatchGamePage extends StatefulWidget {
  const LocalMatchGamePage({super.key});

  @override
  State<LocalMatchGamePage> createState() => _LocalMatchGamePageState();
}

class _LocalMatchGamePageState extends State<LocalMatchGamePage> {
  final _homeController = TextEditingController(text: 'Your XI');
  final _awayController = TextEditingController(text: 'CricketKit XI');
  final _random = Random();

  int _oversLimit = 2;
  bool _started = false;
  bool _secondInnings = false;
  bool _complete = false;
  bool _deliveryPending = false;
  String _home = 'Your XI';
  String _away = 'CricketKit XI';
  int _runs = 0;
  int _wickets = 0;
  int _balls = 0;
  int _firstTotal = 0;
  int _firstWickets = 0;
  int _secondTotal = 0;
  int _secondWickets = 0;
  int _lastRuns = 0;
  final List<String> _commentary = [];

  int get _maxBalls => _oversLimit * 6;
  int get _overs => _balls ~/ 6;
  int get _ballInOver => _balls % 6;
  int get _target => _firstTotal + 1;
  String get _battingTeam => _secondInnings ? _away : _home;
  String get _bowlingTeam => _secondInnings ? _home : _away;

  void _start() {
    final home = _homeController.text.trim();
    final away = _awayController.text.trim();
    if (home.isEmpty || away.isEmpty || home.toLowerCase() == away.toLowerCase()) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter two different team names.')),
      );
      return;
    }
    setState(() {
      _home = home;
      _away = away;
      _started = true;
      _commentary.add('Match started: $_home won the toss and chose to bat.');
    });
  }

  void _play(_LocalShot shot) {
    if (!_started || _complete || _deliveryPending) return;
    final roll = _random.nextInt(100);
    final risk = switch (shot) {
      _LocalShot.defend => 8,
      _LocalShot.balanced => 17,
      _LocalShot.attack => 31,
    };
    final wicket = roll < risk;
    var scored = 0;
    if (!wicket) {
      final value = _random.nextInt(100);
      scored = switch (shot) {
        _LocalShot.defend => value < 58 ? 0 : value < 91 ? 1 : 2,
        _LocalShot.balanced => value < 30 ? 0 : value < 65 ? 1 : value < 82 ? 2 : value < 94 ? 4 : 6,
        _LocalShot.attack => value < 18 ? 0 : value < 35 ? 1 : value < 55 ? 2 : value < 82 ? 4 : 6,
      };
    }
    setState(() {
      _deliveryPending = true;
      _balls++;
      _lastRuns = wicket ? 0 : scored;
      _runs += scored;
      if (wicket) _wickets++;
      final shotName = switch (shot) {
        _LocalShot.defend => 'Defensive shot',
        _LocalShot.balanced => 'Balanced shot',
        _LocalShot.attack => 'Attacking shot',
      };
      final outcome = wicket ? 'WICKET' : scored == 0 ? 'Dot ball' : scored == 4 ? 'FOUR' : scored == 6 ? 'SIX' : '$scored run(s)';
      _commentary.insert(0, '${_oversLabel(_balls)}  $shotName: $outcome');
    });
    _deliveryPending = false;
    if (_secondInnings && _runs >= _target) {
      _finish();
    } else if (_balls >= _maxBalls || _wickets >= 10) {
      if (!_secondInnings) {
        _firstTotal = _runs;
        _firstWickets = _wickets;
        _beginSecondInnings();
      } else {
        _finish();
      }
    }
  }

  String _oversLabel(int balls) => '${(balls - 1) ~/ 6}.${(balls - 1) % 6 + 1}';

  void _beginSecondInnings() {
    setState(() {
      _secondInnings = true;
      _runs = 0;
      _wickets = 0;
      _balls = 0;
      _lastRuns = 0;
      _commentary.insert(0, 'Innings break. $_away need $_target runs to win.');
    });
  }

  void _finish() {
    setState(() {
      _complete = true;
      if (_secondInnings) {
        _secondTotal = _runs;
        _secondWickets = _wickets;
      }
    });
  }

  void _simulateComputerInnings() {
    if (!_secondInnings || _complete) return;
    var runs = 0;
    var wickets = 0;
    var balls = 0;
    while (balls < _maxBalls && wickets < 10 && runs < _target) {
      balls++;
      final roll = _random.nextInt(100);
      if (roll < 14) {
        wickets++;
      } else {
        final score = _random.nextInt(100);
        runs += score < 28 ? 0 : score < 62 ? 1 : score < 80 ? 2 : score < 93 ? 4 : 6;
      }
    }
    setState(() {
      _runs = runs;
      _wickets = wickets;
      _balls = balls;
      _secondTotal = runs;
      _secondWickets = wickets;
      _complete = true;
      _commentary.insert(0, 'Computer innings: $runs/$wickets in ${balls ~/ 6}.${balls % 6} overs.');
    });
  }

  void _restart() {
    setState(() {
      _started = false;
      _secondInnings = false;
      _complete = false;
      _deliveryPending = false;
      _runs = 0;
      _wickets = 0;
      _balls = 0;
      _firstTotal = 0;
      _firstWickets = 0;
      _secondTotal = 0;
      _secondWickets = 0;
      _lastRuns = 0;
      _commentary.clear();
    });
  }

  @override
  void dispose() {
    _homeController.dispose();
    _awayController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_started) return _setup(context);
    final required = _secondInnings ? (_target - _runs).clamp(0, _target) : 0;
    return Scaffold(
      appBar: AppBar(
        title: const Text('LOCAL MATCH'),
        actions: [
          IconButton(
            tooltip: 'Restart match',
            onPressed: _restart,
            icon: const Icon(Icons.restart_alt),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              color: const Color(0xFF24583E),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${_home.toUpperCase()}  v  ${_away.toUpperCase()}',
                    style: const TextStyle(fontSize: 11, letterSpacing: 1.1, fontWeight: FontWeight.w700)),
                const SizedBox(height: 10),
                Text('$_runs/$_wickets', style: const TextStyle(fontSize: 42, fontWeight: FontWeight.w800)),
                Text('$_overs.$_ballInOver overs  •  $_oversLimit-over match',
                    style: const TextStyle(color: Colors.white70)),
                const SizedBox(height: 12),
                Row(
                  children: [
                    _scoreStat('TARGET', _secondInnings ? '$_target' : '—'),
                    const SizedBox(width: 10),
                    _scoreStat('LAST BALL', '$_lastRuns'),
                    const SizedBox(width: 10),
                    _scoreStat('REMAINING', _secondInnings ? '$required' : '${_maxBalls - _balls} balls'),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          _inningsSummary(),
          const SizedBox(height: 14),
          if (!_complete && !_secondInnings) ...[
            Text('BAT: $_battingTeam     BOWL: $_bowlingTeam',
                style: const TextStyle(color: Colors.white70, fontSize: 12)),
            const SizedBox(height: 10),
            const Text('CHOOSE YOUR SHOT', style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 1.1)),
            const SizedBox(height: 8),
            _shotControl('DEFEND', 'Lower risk, fewer boundaries', _LocalShot.defend),
            _shotControl('BALANCED', 'A measured option', _LocalShot.balanced),
            _shotControl('ATTACK', 'More scoring potential, more risk', _LocalShot.attack),
          ],
          if (!_secondInnings && _balls >= _maxBalls) const SizedBox.shrink(),
          if (_secondInnings && !_complete) ...[
            const Text('COMPUTER INNINGS', style: TextStyle(fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            FilledButton(
              onPressed: _simulateComputerInnings,
              child: const Text('SIMULATE COMPUTER CHASE'),
            ),
          ],
          if (_complete) ...[
            const SizedBox(height: 12),
            Text(
              _secondTotal >= _target
                  ? '$_away won by ${10 - _secondWickets} wickets.'
                  : '$_home won by ${_firstTotal - _secondTotal} runs.',
              style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700),
            ),
            FilledButton.icon(
              onPressed: _restart,
              icon: const Icon(Icons.replay),
              label: const Text('NEW MATCH'),
            ),
          ],
          const SizedBox(height: 20),
          const Text('BALL-BY-BALL', style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 1.1)),
          const SizedBox(height: 6),
          if (_commentary.isEmpty) const Text('No deliveries yet.', style: TextStyle(color: Colors.white54)),
          ..._commentary.take(16).map((line) => ListTile(
                dense: true,
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.sports_cricket, size: 17, color: Color(0xFF8FC7A5)),
                title: Text(line, style: const TextStyle(fontSize: 12)),
              )),
          const Text('Offline local game. Match outcomes are generated on this device; no account or network connection is used.',
              style: TextStyle(color: Colors.white38, fontSize: 11)),
        ],
      ),
    );
  }

  Widget _setup(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('LOCAL MATCH SETUP')),
        body: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            const Text('PLAY OFFLINE', style: TextStyle(color: Color(0xFF8FC7A5), fontWeight: FontWeight.w700, letterSpacing: 1.2)),
            const SizedBox(height: 8),
            const Text('A quick local match against the computer. No CricketData key or internet connection required.',
                style: TextStyle(color: Colors.white70)),
            const SizedBox(height: 20),
            TextField(controller: _homeController, decoration: const InputDecoration(labelText: 'Your team')),
            const SizedBox(height: 12),
            TextField(controller: _awayController, decoration: const InputDecoration(labelText: 'Computer team')),
            const SizedBox(height: 16),
            const Text('MATCH LENGTH', style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 1.1)),
            const SizedBox(height: 8),
            SegmentedButton<int>(
              segments: const [
                ButtonSegment(value: 2, label: Text('2 overs')),
                ButtonSegment(value: 5, label: Text('5 overs')),
                ButtonSegment(value: 10, label: Text('10 overs')),
              ],
              selected: {_oversLimit},
              onSelectionChanged: (value) => setState(() => _oversLimit = value.first),
            ),
            const SizedBox(height: 22),
            FilledButton.icon(
              onPressed: _start,
              icon: const Icon(Icons.play_arrow),
              label: const Text('START LOCAL MATCH'),
              style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
            ),
          ],
        ),
      );

  Widget _inningsSummary() => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('INNINGS', style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 1.1)),
          const SizedBox(height: 8),
          _summaryLine(_home, _secondInnings || _complete ? '$_firstTotal/$_firstWickets' : '$_runs/$_wickets'),
          _summaryLine(_away, _secondInnings || _complete ? '$_secondTotal/$_secondWickets' : 'Yet to bat'),
        ],
      );

  Widget _summaryLine(String team, String score) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 5),
        child: Row(children: [Expanded(child: Text(team)), Text(score, style: const TextStyle(fontWeight: FontWeight.w700))]),
      );

  Widget _shotControl(String title, String subtitle, _LocalShot shot) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: OutlinedButton(
          onPressed: () => _play(shot),
          style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(54), alignment: Alignment.centerLeft),
          child: Row(children: [
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
              Text(subtitle, style: const TextStyle(fontSize: 11, color: Colors.white60)),
            ])),
            const Icon(Icons.chevron_right),
          ]),
        ),
      );

  Widget _scoreStat(String label, String value) => Expanded(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label, style: const TextStyle(fontSize: 9, color: Colors.white60, letterSpacing: .8)),
          const SizedBox(height: 3),
          Text(value, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
        ]),
      );
}
