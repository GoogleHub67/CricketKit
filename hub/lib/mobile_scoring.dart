import 'package:flutter/material.dart';

class _ScoreSnapshot {
  const _ScoreSnapshot(this.runs, this.wickets, this.legalBalls, this.extras, this.events);
  final int runs, wickets, legalBalls, extras;
  final List<String> events;
}

class MobileScoringPage extends StatefulWidget {
  const MobileScoringPage({super.key});
  @override
  State<MobileScoringPage> createState() => _MobileScoringPageState();
}

class _MobileScoringPageState extends State<MobileScoringPage> {
  final _teamA = TextEditingController(text: 'Home');
  final _teamB = TextEditingController(text: 'Away');
  String _battingTeam = 'Home';
  int _runs = 0, _wickets = 0, _legalBalls = 0, _extras = 0;
  final List<String> _events = [];
  final List<_ScoreSnapshot> _undo = [];

  int get _overs => _legalBalls ~/ 6;
  int get _balls => _legalBalls % 6;

  void _record(int runs, {bool legal = true, bool extra = false, bool wicket = false, String label = ''}) {
    _undo.add(_ScoreSnapshot(_runs, _wickets, _legalBalls, _extras, List.of(_events)));
    setState(() {
      _runs += runs;
      if (extra) _extras += runs;
      if (legal) _legalBalls++;
      if (wicket) _wickets++;
      _events.insert(0, '$_overs.$_balls  $label');
    });
  }

  void _undoLast() {
    if (_undo.isEmpty) return;
    final previous = _undo.removeLast();
    setState(() {
      _runs = previous.runs;
      _wickets = previous.wickets;
      _legalBalls = previous.legalBalls;
      _extras = previous.extras;
      _events
        ..clear()
        ..addAll(previous.events);
    });
  }

  void _reset() => setState(() {
    _runs = 0; _wickets = 0; _legalBalls = 0; _extras = 0;
    _events.clear(); _undo.clear();
  });

  @override
  void dispose() { _teamA.dispose(); _teamB.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('MOBILE SCORER')),
    body: ListView(padding: const EdgeInsets.all(16), children: [
      Card(child: Padding(padding: const EdgeInsets.all(14), child: Column(children: [
        TextField(controller: _teamA, decoration: const InputDecoration(labelText: 'Team 1'), onChanged: (_) => setState(() {})),
        TextField(controller: _teamB, decoration: const InputDecoration(labelText: 'Team 2'), onChanged: (_) => setState(() {})),
        const SizedBox(height: 10),
        DropdownButtonFormField<String>(initialValue: _battingTeam, decoration: const InputDecoration(labelText: 'Batting team'), items: ['Home', 'Away'].map((v) => DropdownMenuItem(value: v, child: Text(v))).toList(), onChanged: (v) => setState(() => _battingTeam = v ?? 'Home')),
      ]))),
      Card(child: Padding(padding: const EdgeInsets.all(18), child: Column(children: [
        Text(_battingTeam == 'Home' ? _teamA.text : _teamB.text, style: const TextStyle(color: Colors.white70, fontWeight: FontWeight.bold)),
        Text('$_runs / $_wickets', style: const TextStyle(fontSize: 42, fontWeight: FontWeight.w900)),
        Text('$_overs.$_balls overs   •   Extras $_extras', style: const TextStyle(color: Colors.white60)),
      ]))),
      const SizedBox(height: 12),
      const Text('RUNS', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.3)),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [0, 1, 2, 3, 4, 6].map((n) => SizedBox(width: 88, height: 54, child: FilledButton.tonal(onPressed: () => _record(n, label: '$n runs'), child: Text('$n', style: const TextStyle(fontSize: 19, fontWeight: FontWeight.bold))))).toList()),
      const SizedBox(height: 18),
      const Text('EXTRAS', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.3)),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [
        OutlinedButton(onPressed: () => _record(1, legal: false, extra: true, label: 'Wide +1'), child: const Text('WIDE +1')),
        OutlinedButton(onPressed: () => _record(1, legal: false, extra: true, label: 'No-ball +1'), child: const Text('NO-BALL +1')),
        OutlinedButton(onPressed: () => _record(1, extra: true, label: 'Bye'), child: const Text('BYE')),
        OutlinedButton(onPressed: () => _record(1, extra: true, label: 'Leg-bye'), child: const Text('LEG-BYE')),
      ]),
      const SizedBox(height: 18),
      const Text('WICKET', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.3)),
      const SizedBox(height: 8),
      FilledButton.tonal(onPressed: () => _record(0, wicket: true, label: 'WICKET'), child: const Text('RECORD WICKET')),
      const SizedBox(height: 12),
      Row(children: [
        Expanded(child: OutlinedButton.icon(onPressed: _undo.isEmpty ? null : _undoLast, icon: const Icon(Icons.undo), label: const Text('UNDO'))),
        const SizedBox(width: 8),
        Expanded(child: OutlinedButton.icon(onPressed: _reset, icon: const Icon(Icons.restart_alt), label: const Text('RESET'))),
      ]),
      const SizedBox(height: 18),
      const Text('RECENT DELIVERIES', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.3)),
      const SizedBox(height: 8),
      if (_events.isEmpty) const Text('No deliveries recorded yet.', style: TextStyle(color: Colors.white54)),
      ..._events.take(12).map((event) => ListTile(dense: true, leading: const Icon(Icons.sports_cricket, size: 17), title: Text(event))),
      const Text('Early mobile scorer: local session only. Advanced dismissal adjudication, player lineups, innings transitions and persistent match history are not included yet.', style: TextStyle(color: Colors.white38, fontSize: 11)),
    ]),
  );
}
