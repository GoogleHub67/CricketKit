import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

class CricketToolkitPage extends StatefulWidget {
  const CricketToolkitPage({super.key});

  @override
  State<CricketToolkitPage> createState() => _CricketToolkitPageState();
}

class _CricketToolkitPageState extends State<CricketToolkitPage> {
  final _runs = TextEditingController(text: '120');
  final _overs = TextEditingController(text: '15');
  final _target = TextEditingController(text: '181');
  final _remaining = TextEditingController(text: '30');
  final _team = TextEditingController();
  final _player = TextEditingController();
  final _partnershipRuns = TextEditingController(text: '42');
  final _partnershipBalls = TextEditingController(text: '30');
  final List<String> _teams = [];
  int _question = 0;
  int _correct = 0;
  int? _answer;
  int _puzzle = 0;
  bool _loading = true;

  static const _questions = [
    ('How many legal balls are in a standard over?', ['4', '6', '8', '10'], 1),
    ('Which statistic measures runs scored per 100 balls faced?', ['Economy', 'Strike rate', 'Average', 'Dot-ball rate'], 1),
    ('How many runs are awarded for a boundary hit along the ground?', ['2', '3', '4', '6'], 2),
    ('What does a maiden over mean for the bowler?', ['No runs conceded', 'No wickets', 'Six wickets', 'No legal balls'], 0),
    ('Which dismissal can occur before the bowler releases the ball?', ['Stumped', 'Caught', 'Run out at the non-striker end', 'LBW'], 2),
  ];

  static const _puzzles = [
    ('A batter is strong through cover but struggles against short balls. Where should the captain consider placing an extra fielder?', ['Deep cover', 'Fine leg', 'Third man'], 0),
    ('The batter repeatedly sweeps fine. Which area needs extra protection?', ['Long off', 'Fine leg / square leg', 'Extra cover'], 1),
    ('A new batter is defending carefully. Which plan is most sensible?', ['Attack every ball', 'Keep a catching position and build pressure', 'Remove all close fielders'], 1),
  ];

  @override
  void initState() {
    super.initState();
    _loadTeams();
  }

  Future<void> _loadTeams() async {
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      _teams.addAll(prefs.getStringList('hub_followed_teams') ?? const []);
      _loading = false;
    });
  }

  Future<void> _saveTeams() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList('hub_followed_teams', _teams);
  }

  double get _currentRate {
    final parts = _overs.text.trim().split('.');
    final whole = int.tryParse(parts.first) ?? 0;
    final ballsInOver = parts.length > 1 ? (int.tryParse(parts[1]) ?? 0) : 0;
    final balls = whole * 6 + ballsInOver.clamp(0, 5);
    return balls <= 0 ? 0 : (double.tryParse(_runs.text) ?? 0) / balls * 6;
  }

  double get _requiredRate {
    final balls = int.tryParse(_remaining.text) ?? 0;
    final runsNeeded = ((double.tryParse(_target.text) ?? 0) - (double.tryParse(_runs.text) ?? 0)).clamp(0, double.infinity);
    return balls <= 0 ? 0 : runsNeeded / balls * 6;
  }

  void _addTeam() {
    final value = _team.text.trim();
    if (value.isEmpty || _teams.any((item) => item.toLowerCase() == value.toLowerCase())) return;
    setState(() => _teams.add(value));
    _team.clear();
    _saveTeams();
  }

  @override
  void dispose() {
    _runs.dispose();
    _overs.dispose();
    _target.dispose();
    _remaining.dispose();
    _team.dispose();
    _player.dispose();
    _partnershipRuns.dispose();
    _partnershipBalls.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => DefaultTabController(
    length: 4,
    child: Scaffold(
      appBar: AppBar(
        title: const Text('CRICKET TOOLKIT'),
        bottom: const TabBar(isScrollable: true, tabs: [
          Tab(text: 'Calculators'), Tab(text: 'Partnership'), Tab(text: 'Quiz'), Tab(text: 'Dashboard'),
        ]),
      ),
      body: TabBarView(children: [
        _calculators(),
        _partnership(),
        _quiz(),
        _dashboard(),
      ]),
    ),
  );

  Widget _calculators() => ListView(padding: const EdgeInsets.all(16), children: [
    const Text('RUN RATE', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
    const SizedBox(height: 10),
    _field(_runs, 'Runs scored', TextInputType.number),
    _field(_overs, 'Overs completed (e.g. 15.2)', const TextInputType.numberWithOptions(decimal: true)),
    Text('Current run rate: ${_currentRate.toStringAsFixed(2)}', style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700)),
    const Divider(height: 30),
    const Text('CHASE CALCULATOR', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
    const SizedBox(height: 10),
    _field(_target, 'Target score', TextInputType.number),
    _field(_remaining, 'Legal balls remaining', TextInputType.number),
    Text('Required run rate: ${_requiredRate.isFinite ? _requiredRate.toStringAsFixed(2) : '—'}', style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700)),
    const SizedBox(height: 8),
    const Text('Educational estimate. This does not calculate DLS par scores or replace an official match calculation.', style: TextStyle(color: Colors.white60, fontSize: 12)),
  ]);

  Widget _partnership() {
    final runs = int.tryParse(_partnershipRuns.text) ?? 0;
    final balls = int.tryParse(_partnershipBalls.text) ?? 0;
    return ListView(padding: const EdgeInsets.all(16), children: [
      const Text('PARTNERSHIP SUMMARY', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      const SizedBox(height: 12),
      _field(_player, 'Partnership label (optional)', TextInputType.text),
      _field(_partnershipRuns, 'Runs added', TextInputType.number),
      _field(_partnershipBalls, 'Balls faced', TextInputType.number),
      const SizedBox(height: 12),
      Text('$runs runs from $balls balls', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
      Text('Partnership run rate: ${balls == 0 ? '—' : (runs * 6 / balls).toStringAsFixed(2)}'),
      const SizedBox(height: 20),
      const Text('Fall-of-wicket tracker', style: TextStyle(fontWeight: FontWeight.bold)),
      const Text('Use the mobile scorer delivery history for the official sequence. This panel is a quick partnership-rate calculator, not a match record.'),
    ]);
  }

  Widget _quiz() {
    final q = _questions[_question % _questions.length];
    return ListView(padding: const EdgeInsets.all(16), children: [
      Text('QUESTION ${_question + 1}', style: const TextStyle(color: Color(0xFF8FC7A5), fontWeight: FontWeight.bold)),
      const SizedBox(height: 12),
      Text(q.$1, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
      const SizedBox(height: 14),
      for (var i = 0; i < q.$2.length; i++)
        Padding(padding: const EdgeInsets.only(bottom: 8), child: OutlinedButton(
          onPressed: _answer != null ? null : () => setState(() {
            _answer = i;
            if (i == q.$3) _correct++;
          }),
          child: Align(alignment: Alignment.centerLeft, child: Text(q.$2[i])),
        )),
      if (_answer != null) ...[
        Text(_answer == q.$3 ? 'Correct.' : 'Not quite. Correct answer: ${q.$2[q.$3]}',
          style: TextStyle(color: _answer == q.$3 ? const Color(0xFF8FC7A5) : Colors.orangeAccent)),
        Text('Correct answers: $_correct'),
        FilledButton(onPressed: () => setState(() { _question++; _answer = null; }), child: const Text('NEXT QUESTION')),
      ],
      const SizedBox(height: 20),
      const Text('FIELD-PLACEMENT CHALLENGE', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      const SizedBox(height: 8),
      Text(_puzzles[_puzzle].$1),
      for (var i = 0; i < _puzzles[_puzzle].$2.length; i++)
        TextButton(
          onPressed: () => ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(i == _puzzles[_puzzle].$3 ? 'Good tactical choice.' : 'Consider the batter’s scoring area and try again.'),
          )),
          child: Align(alignment: Alignment.centerLeft, child: Text(_puzzles[_puzzle].$2[i])),
        ),
      OutlinedButton(onPressed: () => setState(() => _puzzle = (_puzzle + 1) % _puzzles.length), child: const Text('NEXT FIELDING SCENARIO')),
    ]);
  }

  Widget _dashboard() => ListView(padding: const EdgeInsets.all(16), children: [
    const Text('FOLLOWED TEAMS', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
    const SizedBox(height: 8),
    if (_loading) const CircularProgressIndicator(),
    if (!_loading && _teams.isEmpty) const Text('No followed teams yet. Add teams to keep a local shortlist.'),
    ..._teams.map((team) => ListTile(
      contentPadding: EdgeInsets.zero,
      leading: const Icon(Icons.sports_cricket),
      title: Text(team),
      trailing: IconButton(icon: const Icon(Icons.close), tooltip: 'Remove team', onPressed: () {
        setState(() => _teams.remove(team));
        _saveTeams();
      }),
    )),
    const SizedBox(height: 8),
    Row(children: [
      Expanded(child: TextField(controller: _team, decoration: const InputDecoration(labelText: 'Team name'))),
      const SizedBox(width: 8),
      IconButton(onPressed: _addTeam, tooltip: 'Follow team', icon: const Icon(Icons.add_circle_outline)),
    ]),
    const SizedBox(height: 20),
    const Text('Your followed-team list is stored on this device. Live notifications and account sync are not enabled.', style: TextStyle(color: Colors.white60, fontSize: 12)),
  ]);

  Widget _field(TextEditingController controller, String label, TextInputType type) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: TextField(controller: controller, keyboardType: type, onChanged: (_) => setState(() {}),
      decoration: InputDecoration(labelText: label)),
  );
}
