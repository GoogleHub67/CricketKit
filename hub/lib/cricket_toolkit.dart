import 'dart:convert';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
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
  final _chaseRuns = TextEditingController(text: '120');
  final _remaining = TextEditingController(text: '30');
  final _team = TextEditingController();
  final _player = TextEditingController();
  final _partnershipRuns = TextEditingController(text: '42');
  final _partnershipBalls = TextEditingController(text: '30');
  final List<String> _teams = [];
  final Random _random = Random();
  List<Map<String, dynamic>> _questions = [];
  Map<String, dynamic>? _question;
  int _correct = 0;
  int? _answer;
  int _puzzle = 0;
  bool _loading = true;
  bool _quizLoading = true;

  static const _puzzles = [
    ('A batter is strong through cover but struggles against short balls. Where should the captain consider placing an extra fielder?', ['Deep cover', 'Fine leg', 'Third man'], 0),
    ('The batter repeatedly sweeps fine. Which area needs extra protection?', ['Long off', 'Fine leg / square leg', 'Extra cover'], 1),
    ('A new batter is defending carefully. Which plan is most sensible?', ['Attack every ball', 'Keep a catching position and build pressure', 'Remove all close fielders'], 1),
    ('A batter repeatedly drives straight. Which area could use protection?', ['Long off', 'Third man', 'Fine leg'], 0),
    ('A left-handed batter favours the leg side. Which adjustment could help?', ['Protect the strong leg-side scoring area', 'Move every fielder to cover', 'Remove the deep fielder'], 0),
  ];

  @override
  void initState() {
    super.initState();
    _loadTeams();
    _loadQuiz();
  }

  Future<void> _loadTeams() async {
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      _teams.addAll(prefs.getStringList('hub_followed_teams') ?? const []);
      _loading = false;
    });
  }

  Future<void> _loadQuiz() async {
    try {
      final raw = await rootBundle.loadString('assets/cricket_quiz.json');
      final decoded = jsonDecode(raw) as List<dynamic>;
      final bank = decoded.map((item) => Map<String, dynamic>.from(item as Map)).toList();
      bank.shuffle(_random);
      if (!mounted) return;
      setState(() {
        _questions = bank;
        _quizLoading = false;
      });
      _nextQuestion();
    } catch (_) {
      if (mounted) setState(() => _quizLoading = false);
    }
  }

  void _nextQuestion() {
    if (_questions.isEmpty) return;
    if (_questions.isEmpty) return;
    final item = _questions.removeLast();
    final options = (item['options'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList()
      ..shuffle(_random);
    setState(() {
      _question = {...item, 'options': options};
      _answer = null;
    });
    if (_questions.isEmpty) {
      // Refill from the complete asset after the current question has been consumed.
      _loadQuiz();
    }
  }

  double? get _currentRate {
    final parts = _overs.text.trim().split('.');
    if (parts.length > 2 || parts.first.isEmpty) return null;
    final whole = int.tryParse(parts.first);
    final ballsInOver = parts.length == 2 ? int.tryParse(parts[1]) : 0;
    if (whole == null || ballsInOver == null || ballsInOver < 0 || ballsInOver > 5) return null;
    final balls = whole * 6 + ballsInOver;
    if (balls == 0) return null;
    final runs = int.tryParse(_runs.text);
    if (runs == null) return null;
    return runs * 6 / balls;
  }

  String get _requiredRateLabel {
    final target = int.tryParse(_target.text);
    final score = int.tryParse(_chaseRuns.text);
    final balls = int.tryParse(_remaining.text);
    if (target == null || score == null || balls == null || target < 0 || score < 0 || balls < 0) return 'Enter valid non-negative numbers';
    if (score >= target) return 'Target reached';
    if (balls == 0) return 'No balls remaining';
    final needed = target - score;
    return '${(needed * 6 / balls).toStringAsFixed(2)} runs per over  •  $needed needed from $balls balls';
  }

  Future<void> _saveTeams() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList('hub_followed_teams', _teams);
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
    for (final controller in [_runs, _overs, _target, _chaseRuns, _remaining, _team, _player, _partnershipRuns, _partnershipBalls]) {
      controller.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => DefaultTabController(
    length: 4,
    child: Scaffold(
      appBar: AppBar(
        title: const Text('Cricket toolkit'),
        bottom: const TabBar(isScrollable: true, tabs: [
          Tab(text: 'Calculators'), Tab(text: 'Partnership'), Tab(text: 'Quiz'), Tab(text: 'Dashboard'),
        ]),
      ),
      body: TabBarView(children: [_calculators(), _partnership(), _quiz(), _dashboard()]),
    ),
  );

  Widget _calculators() => ListView(padding: const EdgeInsets.all(16), children: [
    const Text('RUN RATE', style: TextStyle(fontWeight: FontWeight.w600)),
    const SizedBox(height: 10),
    _field(_runs, 'Runs scored', numeric: true),
    _field(_overs, 'Overs completed (e.g. 15.2)', decimal: true),
    Text('Current run rate: ${_currentRate?.toStringAsFixed(2) ?? '—'}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
    const Divider(height: 30),
    const Text('CHASE CALCULATOR', style: TextStyle(fontWeight: FontWeight.w600)),
    const SizedBox(height: 10),
    _field(_target, 'Target score', numeric: true),
    _field(_chaseRuns, 'Current score', numeric: true),
    _field(_remaining, 'Legal balls remaining', numeric: true),
    Text('Required run rate', style: Theme.of(context).textTheme.labelLarge),
    const SizedBox(height: 4),
    SelectableText(_requiredRateLabel, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
    const SizedBox(height: 8),
    const Text('A target of 181 with 120 scored and 30 legal balls remaining requires 12.20 runs per over. This is an educational estimate, not a DLS calculation.', style: TextStyle(color: Colors.white60, fontSize: 12)),
  ]);

  Widget _partnership() {
    final runs = int.tryParse(_partnershipRuns.text) ?? 0;
    final balls = int.tryParse(_partnershipBalls.text) ?? 0;
    return ListView(padding: const EdgeInsets.all(16), children: [
      const Text('PARTNERSHIP SUMMARY', style: TextStyle(fontWeight: FontWeight.w600)),
      const SizedBox(height: 12),
      _field(_player, 'Partnership label (optional)'),
      _field(_partnershipRuns, 'Runs added', numeric: true),
      _field(_partnershipBalls, 'Balls faced', numeric: true),
      const SizedBox(height: 12),
      SelectableText('$runs runs from $balls balls', style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w600)),
      SelectableText('Partnership run rate: ${balls <= 0 ? '—' : (runs * 6 / balls).toStringAsFixed(2)}'),
      const SizedBox(height: 20),
      const Text('Fall-of-wicket tracker', style: TextStyle(fontWeight: FontWeight.w600)),
      const Text('Use the mobile scorer delivery history for the official sequence. This panel is a quick partnership-rate calculator, not a match record.'),
    ]);
  }

  Widget _quiz() {
    final question = _question;
    if (_quizLoading) return const Center(child: CircularProgressIndicator());
    if (question == null) return Center(child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        const Text('Quiz questions could not be loaded.'),
        const SizedBox(height: 8),
        OutlinedButton(onPressed: _loadQuiz, child: const Text('RETRY')),
      ]),
    ));
    final options = question['options'] as List;
    final correctIndex = options.indexWhere((e) => e['correct'] == true);
    return ListView(padding: const EdgeInsets.all(16), children: [
      Row(children: [
        Expanded(child: Text('CRICKET KNOWLEDGE  •  ${question['category']}', style: Theme.of(context).textTheme.labelMedium)),
        Text('$_correct correct', style: Theme.of(context).textTheme.labelMedium),
      ]),
      const SizedBox(height: 16),
      SelectableText(question['question'].toString(), style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w600, height: 1.35)),
      const SizedBox(height: 14),
      for (var i = 0; i < options.length; i++)
        Padding(padding: const EdgeInsets.only(bottom: 8), child: OutlinedButton(
          onPressed: _answer != null ? null : () => setState(() {
            _answer = i;
            if (i == correctIndex) _correct++;
          }),
          child: Align(alignment: Alignment.centerLeft, child: Text(options[i]['label'].toString())),
        )),
      if (_answer != null) ...[
        Text(_answer == correctIndex ? 'Correct.' : 'Not quite. Correct answer: ${options[correctIndex]['label']}', style: TextStyle(color: _answer == correctIndex ? const Color(0xFF8FC7A5) : Colors.orangeAccent)),
        const SizedBox(height: 5),
        SelectableText(question['explanation'].toString(), style: const TextStyle(color: Colors.white70)),
      ],
      const SizedBox(height: 14),
      FilledButton(onPressed: _answer == null ? null : _nextQuestion, child: const Text('NEXT RANDOM QUESTION')),
      TextButton(onPressed: _nextQuestion, child: const Text('SKIP QUESTION')),
      const SizedBox(height: 8),
      const Text('Questions are bundled for offline use. New questions are shuffled and not repeated until the bank is exhausted.', style: TextStyle(color: Colors.white54, fontSize: 12)),
    ]);
  }

  Widget _dashboard() => ListView(padding: const EdgeInsets.all(16), children: [
    const Text('FOLLOWED TEAMS', style: TextStyle(fontWeight: FontWeight.w600)),
    const SizedBox(height: 8),
    if (_loading) const LinearProgressIndicator(),
    if (!_loading && _teams.isEmpty) const Text('No followed teams yet. Add teams to keep a local shortlist.'),
    ..._teams.map((team) => ListTile(
      contentPadding: EdgeInsets.zero,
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

  Widget _field(TextEditingController controller, String label, {bool numeric = false, bool decimal = false}) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: TextField(
      controller: controller,
      keyboardType: numeric || decimal ? const TextInputType.numberWithOptions(decimal: true) : TextInputType.text,
      inputFormatters: numeric
        ? [FilteringTextInputFormatter.digitsOnly]
        : decimal
          ? [FilteringTextInputFormatter.allow(RegExp(r'[0-9.]'))]
          : const [],
      onChanged: (_) => setState(() {}),
      decoration: InputDecoration(labelText: label),
    ),
  );
}
