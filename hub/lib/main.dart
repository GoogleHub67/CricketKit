import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';
import 'news.dart';
import 'mobile_scoring.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const CricketKitHub());
}

class CricketKitHub extends StatelessWidget {
  const CricketKitHub({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'CricketKit Hub',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF176B4D), brightness: Brightness.dark),
      scaffoldBackgroundColor: const Color(0xFF101B2D),
      cardTheme: CardThemeData(
        color: const Color(0xFF19283D),
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22), side: const BorderSide(color: Color(0xFF2B3B51))),
      ),
    ),
    home: const HubHome(),
  );
}

class HubHome extends StatelessWidget {
  const HubHome({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('CRICKETKIT', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 2)),
      actions: [IconButton(onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ApiSettingsPage())), icon: const Icon(Icons.settings_outlined))],
    ),
    body: ListView(padding: const EdgeInsets.fromLTRB(20, 12, 20, 32), children: [
      Container(
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(borderRadius: BorderRadius.circular(28), gradient: const LinearGradient(colors: [Color(0xFF176B4D), Color(0xFF123C3A), Color(0xFF19283D)], begin: Alignment.topLeft, end: Alignment.bottomRight)),
        child: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('YOUR GAME. YOUR TEAMS.', style: TextStyle(color: Color(0xFFB9F3D5), fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 2)),
          SizedBox(height: 12),
          Text('Cricket, without the noise.', style: TextStyle(fontSize: 34, height: 1.05, fontWeight: FontWeight.w900)),
          SizedBox(height: 12),
          Text('Follow international cricket, keep your scoring tools close, or step onto the crease.'),
        ]),
      ),
      const SizedBox(height: 22),
      _HubTile(number: '01', title: 'LATEST HIGHLIGHTS', subtitle: 'Current match updates, editorial headlines and countries you follow.', icon: Icons.bolt_rounded, accent: const Color(0xFF65D6A0), onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const HighlightsPage()))),
      _HubTile(number: '02', title: 'SCORING TOOLS', subtitle: 'Launch the existing CricketKit match-scoring application.', icon: Icons.scoreboard_rounded, accent: const Color(0xFF8AB4FF), onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ScoringToolsPage()))),
      _HubTile(number: '03', title: 'CRICKET GAMES', subtitle: 'Play a batting arcade game with timing-based shots.', icon: Icons.sports_cricket_rounded, accent: const Color(0xFFFFC66D), onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const BattingGamePage()))),
      const SizedBox(height: 18),
      const Text('CRICKETKIT HUB  •  EARLY ACCESS', textAlign: TextAlign.center, style: TextStyle(color: Colors.white38, fontSize: 10, letterSpacing: 1.5)),
    ]),
  );
}

class _HubTile extends StatelessWidget {
  const _HubTile({required this.number, required this.title, required this.subtitle, required this.icon, required this.accent, required this.onTap});
  final String number, title, subtitle;
  final IconData icon;
  final Color accent;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 12),
    child: InkWell(
      borderRadius: BorderRadius.circular(22),
      onTap: onTap,
      child: Padding(padding: const EdgeInsets.all(19), child: Row(children: [
        Container(width: 54, height: 54, decoration: BoxDecoration(color: accent.withValues(alpha: .14), borderRadius: BorderRadius.circular(17)), child: Icon(icon, color: accent, size: 28)),
        const SizedBox(width: 16),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(number, style: TextStyle(color: accent, fontSize: 10, fontWeight: FontWeight.bold, letterSpacing: 1.5)),
          const SizedBox(height: 4),
          Text(title, style: const TextStyle(fontWeight: FontWeight.w900, letterSpacing: .8)),
          const SizedBox(height: 4),
          Text(subtitle, style: const TextStyle(color: Colors.white60, fontSize: 12)),
        ])),
        const Icon(Icons.arrow_forward_ios_rounded, size: 15, color: Colors.white38),
      ])),
    ),
  );
}

class CricketApi {
  static const _base = 'https://api.cricapi.com/v1';
  static Future<Map<String, dynamic>> _get(String endpoint, String key, {int offset = 0}) async {
    if (key.trim().isEmpty) throw Exception('Add your CricketData API key in Settings first.');
    final uri = Uri.parse('$_base/$endpoint').replace(queryParameters: {'apikey': key.trim(), 'offset': '$offset'});
    final response = await http.get(uri).timeout(const Duration(seconds: 18));
    if (response.statusCode != 200) throw Exception('CricketData returned HTTP ${response.statusCode}.');
    final decoded = Map<String, dynamic>.from(jsonDecode(response.body) as Map);
    if (decoded['status'] == 'failure') throw Exception(decoded['reason'] ?? decoded['message'] ?? 'CricketData request failed.');
    return decoded;
  }
  static Future<List<CricketCountry>> countries(String key) async {
    final json = await _get('countriesList', key);
    return (json['data'] as List? ?? const []).map((row) => CricketCountry.fromJson(Map<String, dynamic>.from(row as Map))).toList();
  }
  static Future<CricketMatchPage> currentMatches(String key, {int offset = 0}) async {
    final json = await _get('currentMatches', key, offset: offset);
    final rows = (json['data'] as List? ?? const []);
    final info = json['info'] is Map ? Map<String, dynamic>.from(json['info'] as Map) : <String, dynamic>{};
    final total = int.tryParse((info['totalRows'] ?? info['total'] ?? '').toString());
    return CricketMatchPage(
      matches: rows.map((row) => CricketMatch.fromJson(Map<String, dynamic>.from(row as Map))).toList(),
      hasMore: total != null ? offset + rows.length < total : rows.length >= 25,
    );
  }
}

class CricketMatchPage {
  const CricketMatchPage({required this.matches, required this.hasMore});
  final List<CricketMatch> matches;
  final bool hasMore;
}

class CricketCountry {
  const CricketCountry({required this.id, required this.name, this.flag});
  final String id, name;
  final String? flag;
  factory CricketCountry.fromJson(Map<String, dynamic> json) => CricketCountry(id: (json['id'] ?? '').toString(), name: (json['name'] ?? 'Unknown country').toString(), flag: json['genericFlag']?.toString());
}

class CricketMatch {
  const CricketMatch({required this.name, required this.status, required this.teams, this.id, this.venue, this.matchType, this.date, this.scores = const []});
  final String name, status;
  final String? id;
  final List<String> teams, scores;
  final String? venue, matchType, date;
  factory CricketMatch.fromJson(Map<String, dynamic> json) {
    final scoreData = json['score'];
    final rows = scoreData is List ? scoreData : scoreData is Map ? [scoreData] : const [];
    return CricketMatch(
      id: json['id']?.toString(),
      name: (json['name'] ?? 'Cricket match').toString(),
      status: (json['status'] ?? 'Status unavailable').toString(),
      teams: (json['teams'] as List? ?? const []).map((e) => e.toString()).toList(),
      venue: json['venue']?.toString(), matchType: json['matchType']?.toString(), date: json['date']?.toString(),
      scores: rows.map((row) {
        final item = Map<String, dynamic>.from(row as Map);
        if (item['display'] != null) return item['display'].toString();
        return '${item['inning'] ?? item['team'] ?? 'Innings'}: ${item['r'] ?? item['runs'] ?? 0}/${item['w'] ?? item['wickets'] ?? 0} (${item['o'] ?? item['overs'] ?? 0})';
      }).toList(),
    );
  }
  Map<String, dynamic> toJson() => {'id': id, 'name': name, 'status': status, 'teams': teams, 'venue': venue, 'matchType': matchType, 'date': date, 'score': scores.map((s) => {'display': s}).toList()};
}

class HighlightsPage extends StatefulWidget {
  const HighlightsPage({super.key});
  @override
  State<HighlightsPage> createState() => _HighlightsPageState();
}
class _HighlightsPageState extends State<HighlightsPage> {
  String _apiKey = '';
  Set<String> _followed = {};
  List<CricketCountry> _countries = [];
  List<CricketMatch> _matches = [];
  bool _loading = false, _ready = false, _hasMore = false, _loadingMore = false;
  int _matchOffset = 0;
  int _cacheTimestamp = 0;
  List<CricketArticle> _articles = [];
  bool _newsLoading = false;
  String? _newsError;
  String? _error;

  @override
  void initState() { super.initState(); _loadPreferences(); }
  Future<void> _loadPreferences() async {
    final prefs = await SharedPreferences.getInstance();
    _apiKey = await const FlutterSecureStorage().read(key: 'cricketdata_api_key') ?? '';
    _followed = (prefs.getStringList('followed_country_ids') ?? []).toSet();
    final cachedCountries = prefs.getString('cached_countries');
    final cachedMatches = prefs.getString('cached_matches');
    final cachedNews = prefs.getString('cached_editorial_news');
    _cacheTimestamp = prefs.getInt('cricket_cache_timestamp') ?? 0;
    try { if (cachedCountries != null) _countries = (jsonDecode(cachedCountries) as List).map((e) => CricketCountry.fromJson(Map<String, dynamic>.from(e))).toList(); } catch (_) {}
    try { if (cachedMatches != null) _matches = (jsonDecode(cachedMatches) as List).map((e) => CricketMatch.fromJson(Map<String, dynamic>.from(e))).toList(); } catch (_) {}
    try { if (cachedNews != null) _articles = (jsonDecode(cachedNews) as List).map((e) => CricketArticle(title: e['title'], url: e['url'], summary: e['summary'] ?? '', publishedAt: e['publishedAt'] ?? '')).toList(); } catch (_) {}
    _matchOffset = _matches.length;
    _hasMore = prefs.getBool('cached_matches_has_more') ?? false;
    if (!mounted) return;
    setState(() => _ready = true);
    if (_apiKey.isNotEmpty) _refresh();
    _loadNews();
  }
  Future<void> _refresh({bool force = false}) async {
    if (_apiKey.isEmpty) return;
    final cacheIsFresh = DateTime.now().millisecondsSinceEpoch - _cacheTimestamp < const Duration(minutes: 10).inMilliseconds;
    if (!force && cacheIsFresh && _countries.isNotEmpty) return;
    setState(() { _loading = true; _error = null; });
    try {
      final values = await Future.wait([CricketApi.countries(_apiKey), CricketApi.currentMatches(_apiKey)]);
      final countries = values[0] as List<CricketCountry>;
      final page = values[1] as CricketMatchPage;
      if (!mounted) return;
      setState(() {
        _countries = countries;
        _matches = page.matches;
        _matchOffset = page.matches.length;
        _hasMore = page.hasMore;
        _loading = false;
      });
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('cached_countries', jsonEncode(_countries.map((c) => {'id': c.id, 'name': c.name, 'genericFlag': c.flag}).toList()));
      await prefs.setString('cached_matches', jsonEncode(_matches.map((m) => m.toJson()).toList()));
      await prefs.setBool('cached_matches_has_more', _hasMore);
      _cacheTimestamp = DateTime.now().millisecondsSinceEpoch;
      await prefs.setInt('cricket_cache_timestamp', _cacheTimestamp);
    } catch (error) {
      if (mounted) setState(() { _loading = false; _error = error.toString().replaceFirst('Exception: ', ''); });
    }
  }
  Future<void> _loadMore() async {
    if (_loadingMore || !_hasMore || _apiKey.isEmpty) return;
    setState(() => _loadingMore = true);
    try {
      final page = await CricketApi.currentMatches(_apiKey, offset: _matchOffset);
      if (!mounted) return;
      setState(() { _matches.addAll(page.matches); _matchOffset += page.matches.length; _hasMore = page.matches.isNotEmpty && page.hasMore; _loadingMore = false; });
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('cached_matches', jsonEncode(_matches.map((m) => m.toJson()).toList()));
      await prefs.setBool('cached_matches_has_more', _hasMore);
    } catch (error) { if (mounted) setState(() => _loadingMore = false); }
  }
  Future<void> _loadNews({bool force = false}) async {
    final prefs = await SharedPreferences.getInstance();
    final newsTimestamp = prefs.getInt('editorial_news_cache_timestamp') ?? 0;
    final newsIsFresh = DateTime.now().millisecondsSinceEpoch - newsTimestamp < const Duration(minutes: 15).inMilliseconds;
    if (!force && newsIsFresh && _articles.isNotEmpty) return;
    if (mounted) setState(() { _newsLoading = true; _newsError = null; });
    try {
      final articles = await CricketNewsApi.fetch();
      if (!mounted) return;
      setState(() { _articles = articles; _newsLoading = false; });
      await prefs.setString('cached_editorial_news', jsonEncode(articles.map((a) => {'title': a.title, 'url': a.url, 'summary': a.summary, 'publishedAt': a.publishedAt}).toList()));
      await prefs.setInt('editorial_news_cache_timestamp', DateTime.now().millisecondsSinceEpoch);
    } catch (error) {
      if (mounted) setState(() { _newsLoading = false; _newsError = error.toString().replaceFirst('Exception: ', ''); });
    }
  }
  Future<void> _toggleFollow(CricketCountry country) async {
    setState(() { _followed.contains(country.id) ? _followed.remove(country.id) : _followed.add(country.id); });
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList('followed_country_ids', _followed.toList());
  }
  static const Map<String, List<String>> _teamAliases = {
    'india': ['india', 'ind', 'team india', 'bharat'], 'australia': ['australia', 'aus'],
    'england': ['england', 'eng'], 'pakistan': ['pakistan', 'pak'], 'new zealand': ['new zealand', 'nz', 'black caps'],
    'south africa': ['south africa', 'sa', 'proteas'], 'sri lanka': ['sri lanka', 'sl'],
    'bangladesh': ['bangladesh', 'ban', 'tigers'], 'west indies': ['west indies', 'wi'],
    'afghanistan': ['afghanistan', 'afg'], 'ireland': ['ireland', 'ire'], 'zimbabwe': ['zimbabwe', 'zim'],
    'united states': ['united states', 'usa', 'u.s.a.'], 'scotland': ['scotland', 'sco'],
    'netherlands': ['netherlands', 'ned'], 'nepal': ['nepal', 'nep'],
    'united arab emirates': ['united arab emirates', 'uae'], 'oman': ['oman', 'oma'],
    'namibia': ['namibia', 'nam'], 'papua new guinea': ['papua new guinea', 'png'],
    'canada': ['canada', 'can'], 'hong kong': ['hong kong', 'hkg'],
    'jersey': ['jersey', 'jer'], 'uganda': ['uganda', 'uga'], 'kenya': ['kenya', 'ken'],
  };
  String _normaliseTeam(String value) {
    final cleaned = value.toLowerCase().replaceAll(RegExp(r"[^a-z0-9 ]"), ' ').replaceAll(RegExp(r'\s+'), ' ').trim();
    for (final entry in _teamAliases.entries) { if (entry.value.any((alias) => cleaned == alias || cleaned.startsWith('$alias '))) return entry.key; }
    return cleaned.replaceAll(RegExp(r'\b(men|women|a|u19|under 19|xi)\b'), '').trim();
  }
  bool _matchFollowsCountry(CricketMatch match) {
    if (_followed.isEmpty) return true;
    final followed = _countries.where((c) => _followed.contains(c.id)).map((c) => _normaliseTeam(c.name)).toSet();
    return match.teams.any((team) => followed.contains(_normaliseTeam(team)));
  }
  @override
  Widget build(BuildContext context) {
    final matches = _matches.where(_matchFollowsCountry).toList();
    return Scaffold(
      appBar: AppBar(title: const Text('LATEST HIGHLIGHTS'), actions: [
        IconButton(onPressed: _loading ? null : () => _refresh(force: true), icon: const Icon(Icons.refresh)),
        IconButton(onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ApiSettingsPage())).then((_) async {
          _apiKey = await const FlutterSecureStorage().read(key: 'cricketdata_api_key') ?? '';
          if (_apiKey.isNotEmpty) _refresh(force: true);
        }), icon: const Icon(Icons.settings_outlined)),
      ]),
      body: !_ready ? const Center(child: CircularProgressIndicator()) : RefreshIndicator(
        onRefresh: () => _refresh(force: true),
        child: ListView(padding: const EdgeInsets.all(18), children: [
          _sectionHeader('YOUR COUNTRIES', 'Follow or unfollow countries to tune your match feed.'),
          const SizedBox(height: 12),
          if (_apiKey.isEmpty) _notice('Connect CricketData', 'Add your API key in Settings to load country choices and current match updates.'),
          if (_countries.isNotEmpty) Wrap(spacing: 8, runSpacing: 8, children: _countries.map((country) => FilterChip(
            label: Text(country.name), selected: _followed.contains(country.id), onSelected: (_) => _toggleFollow(country),
            avatar: Text(country.id.toUpperCase(), style: const TextStyle(fontSize: 9, fontWeight: FontWeight.bold)),
          )).toList()),
          const SizedBox(height: 26),
          _sectionHeader('CURRENT MATCHES', _followed.isEmpty ? 'All countries until you follow some.' : 'Filtered to your followed countries.'),
          const SizedBox(height: 12),
          if (_loading) const Padding(padding: EdgeInsets.all(24), child: Center(child: CircularProgressIndicator())),
          if (_error != null) _notice('Could not load CricketData', _error!),
          if (!_loading && _error == null && matches.isEmpty) _notice('No matching matches', 'No current matches were returned for this selection.'),
          ...matches.map((match) => _MatchCard(match: match)),
          if (_hasMore) Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: OutlinedButton(onPressed: _loadingMore ? null : _loadMore, child: Text(_loadingMore ? 'LOADING…' : 'LOAD MORE MATCHES'))),
          const SizedBox(height: 24),
          EditorialNewsSection(articles: _articles, loading: _newsLoading, error: _newsError, onRetry: () => _loadNews(force: true), onOpen: (url) => launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication)),
        ]),
      ),
    );
  }
}

class _MatchCard extends StatelessWidget {
  const _MatchCard({required this.match});
  final CricketMatch match;
  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 10),
    child: InkWell(borderRadius: BorderRadius.circular(18), onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => MatchDetailPage(match: match))), child: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(children: [
        const Icon(Icons.circle, color: Color(0xFF65D6A0), size: 8), const SizedBox(width: 7),
        Expanded(child: Text((match.matchType ?? 'CRICKET').toUpperCase(), style: const TextStyle(fontSize: 10, color: Color(0xFF65D6A0), fontWeight: FontWeight.bold, letterSpacing: 1.2))),
        Text(match.date ?? '', style: const TextStyle(fontSize: 10, color: Colors.white54)),
      ]),
      const SizedBox(height: 10),
      Text(match.teams.isEmpty ? match.name : match.teams.join('  vs  '), style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
      if (match.scores.isNotEmpty) ...[const SizedBox(height: 8), ...match.scores.map((s) => Text(s, style: const TextStyle(fontWeight: FontWeight.w600)))],
      const SizedBox(height: 8), Text(match.status, style: const TextStyle(color: Colors.white70, fontSize: 12)),
      if (match.venue != null) Text(match.venue!, style: const TextStyle(color: Colors.white38, fontSize: 11)),
      const SizedBox(height: 8),
      const Row(children: [Text('MATCH DETAILS', style: TextStyle(color: Color(0xFF65D6A0), fontSize: 9, fontWeight: FontWeight.bold, letterSpacing: 1)), Spacer(), Icon(Icons.arrow_forward_ios, size: 12, color: Colors.white38)]),
    ]))),
  );
}

class MatchDetailPage extends StatelessWidget {
  const MatchDetailPage({super.key, required this.match});
  final CricketMatch match;
  @override
  Widget build(BuildContext context) => Scaffold(appBar: AppBar(title: const Text('MATCH DETAILS')), body: ListView(padding: const EdgeInsets.all(20), children: [
    Text(match.teams.isEmpty ? match.name : match.teams.join('  vs  '), style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w900)),
    const SizedBox(height: 12),
    Card(child: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      _detailRow('STATUS', match.status), _detailRow('FORMAT', match.matchType ?? 'Not supplied'),
      _detailRow('DATE', match.date ?? 'Not supplied'), _detailRow('VENUE', match.venue ?? 'Not supplied'),
      _detailRow('MATCH ID', match.id ?? 'Not supplied'),
    ]))),
    const SizedBox(height: 18),
    const Text('SCORE SUMMARY', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.2)),
    const SizedBox(height: 8),
    if (match.scores.isEmpty) const Text('No innings scores are available yet.', style: TextStyle(color: Colors.white54)),
    ...match.scores.map((score) => Card(child: ListTile(leading: const Icon(Icons.scoreboard), title: Text(score)))),
  ]));
}
Widget _detailRow(String label, String value) => Padding(padding: const EdgeInsets.symmetric(vertical: 7), child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [SizedBox(width: 90, child: Text(label, style: const TextStyle(color: Colors.white54, fontSize: 10, fontWeight: FontWeight.bold))), Expanded(child: Text(value))]));

class ApiSettingsPage extends StatefulWidget {
  const ApiSettingsPage({super.key});
  @override
  State<ApiSettingsPage> createState() => _ApiSettingsPageState();
}
class _ApiSettingsPageState extends State<ApiSettingsPage> {
  final _controller = TextEditingController();
  bool _saved = false;
  @override
  void initState() {
    super.initState();
    const FlutterSecureStorage().read(key: 'cricketdata_api_key').then((value) { _controller.text = value ?? ''; });
  }
  Future<void> _save() async {
    await const FlutterSecureStorage().write(key: 'cricketdata_api_key', value: _controller.text.trim());
    if (mounted) setState(() => _saved = true);
  }
  @override
  void dispose() { _controller.dispose(); super.dispose(); }
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('CRICKETDATA SETTINGS')),
    body: ListView(padding: const EdgeInsets.all(20), children: [
      const Text('API CONNECTION', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.4)),
      const SizedBox(height: 10),
      const Text('CricketData provides country lists, current matches, scores and series information. Its documented API does not list an editorial news endpoint.', style: TextStyle(color: Colors.white70)),
      const SizedBox(height: 16),
      TextField(controller: _controller, obscureText: true, autocorrect: false, decoration: const InputDecoration(labelText: 'CricketData API key', hintText: 'Paste your API key', border: OutlineInputBorder(), prefixIcon: Icon(Icons.key))),
      const SizedBox(height: 12),
      FilledButton.icon(onPressed: _save, icon: const Icon(Icons.save), label: const Text('SAVE API KEY')),
      if (_saved) const Padding(padding: EdgeInsets.only(top: 8), child: Text('Saved on this device.', style: TextStyle(color: Color(0xFF65D6A0)))),
      const SizedBox(height: 16),
      const Text('The key is stored using the platform secure-storage facility (Keychain on Apple platforms and encrypted storage on Android). Do not share it or commit it to source control.', style: TextStyle(color: Colors.white54, fontSize: 12)),
      TextButton(onPressed: () => launchUrl(Uri.parse('https://cricketdata.org/how-to-use-cricket-data-api.aspx'), mode: LaunchMode.externalApplication), child: const Text('Open CricketData API documentation')),
    ]),
  );
}

class ScoringToolsPage extends StatelessWidget {
  const ScoringToolsPage({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('SCORING TOOLS')),
    body: ListView(padding: const EdgeInsets.all(20), children: [
      const Icon(Icons.scoreboard_rounded, size: 56, color: Color(0xFF8AB4FF)),
      const SizedBox(height: 14),
      const Text('CricketKit Scorer', style: TextStyle(fontSize: 25, fontWeight: FontWeight.w900)),
      const SizedBox(height: 8),
      const Text('The existing desktop scorer remains a separate application. The Hub keeps it independent so desktop and mobile scoring can evolve without tangling the news and game modules.', style: TextStyle(color: Colors.white70)),
      const SizedBox(height: 20),
      Card(child: ListTile(leading: const Icon(Icons.phone_android, color: Color(0xFF65D6A0)), title: const Text('Mobile scorer'), subtitle: const Text('Record runs, extras and wickets on this device.'), trailing: const Icon(Icons.arrow_forward_ios, size: 14), onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const MobileScoringPage())))),
      Card(child: ListTile(leading: const Icon(Icons.desktop_windows, color: Color(0xFF8AB4FF)), title: const Text('Desktop releases'), subtitle: const Text('Windows, Linux and macOS builds'), trailing: const Icon(Icons.open_in_new), onTap: () => launchUrl(Uri.parse('https://github.com/GoogleHub67/CricketKit/releases'), mode: LaunchMode.externalApplication))),
    ]),
  );
}

enum ShotType { defend, straight, cover, pull, sweep }

class BattingGamePage extends StatefulWidget {
  const BattingGamePage({super.key});
  @override
  State<BattingGamePage> createState() => _BattingGamePageState();
}
class _BattingGamePageState extends State<BattingGamePage> {
  final _random = Random();
  int _runs = 0, _wickets = 0, _balls = 0, _targetTiming = 0, _lastRuns = 0;
  String _message = 'Set your stance. Bowl when ready.', _shotName = 'WAITING';
  bool _deliveryLive = false, _inningsOver = false;
  Timer? _deliveryTimer;
  DateTime? _deliveryStart;
  int get _overs => _balls ~/ 6;
  int get _ballInOver => _balls % 6;

  void _bowl() {
    if (_deliveryLive || _inningsOver) return;
    setState(() { _deliveryLive = true; _targetTiming = 420 + _random.nextInt(520); _deliveryStart = DateTime.now(); _message = 'The bowler is in... pick your shot!'; _shotName = 'DELIVERY'; });
    _deliveryTimer = Timer(const Duration(milliseconds: 1250), () { if (mounted && _deliveryLive) _resolveShot(null); });
  }
  void _playShot(ShotType shot) {
    if (!_deliveryLive || _deliveryStart == null) return;
    _resolveShot(shot, elapsed: DateTime.now().difference(_deliveryStart!).inMilliseconds);
  }
  void _resolveShot(ShotType? shot, {int? elapsed}) {
    _deliveryTimer?.cancel();
    final timing = elapsed == null ? 1000 : (elapsed - _targetTiming).abs();
    final quality = timing <= 105 ? 2 : timing <= 220 ? 1 : 0;
    final roll = _random.nextInt(100);
    var scored = 0;
    var wicket = false;
    String result;
    if (shot == null) {
      result = 'Beaten! Dot ball.';
    } else if (quality == 0 && roll < 32) {
      wicket = true; result = 'Mistimed. The fielders take it!';
    } else if (shot == ShotType.defend) {
      scored = quality == 2 && roll < 20 ? 1 : 0;
      result = scored == 1 ? 'Soft hands. Quick single!' : 'Solid defence. No run.';
    } else if (quality == 2) {
      scored = switch (shot) {
        ShotType.straight => roll < 45 ? 6 : 4,
        ShotType.cover => roll < 18 ? 6 : 4,
        ShotType.pull => roll < 25 ? 6 : 4,
        ShotType.sweep => roll < 12 ? 6 : 4,
        ShotType.defend => 0,
      };
      result = scored == 6 ? 'SIX! Clean over the rope!' : 'FOUR! Beautifully timed!';
    } else if (quality == 1) {
      scored = roll < 12 ? 4 : roll < 55 ? 2 : 1;
      result = scored == 4 ? 'Finds the gap. FOUR!' : '$scored run(s). Good placement.';
    } else {
      scored = roll < 18 ? 2 : roll < 62 ? 1 : 0;
      result = scored == 0 ? 'No run. Dot ball.' : 'Not quite middled. $scored run(s).';
    }
    setState(() {
      _deliveryLive = false; _balls++; _lastRuns = scored; _runs += scored;
      if (wicket) _wickets++;
      _shotName = shot?.name.toUpperCase() ?? 'MISSED'; _message = result;
      if (_balls >= 12 || _wickets >= 3) { _inningsOver = true; _message = 'INNINGS COMPLETE  •  $_runs/$_wickets'; }
    });
  }
  void _reset() {
    _deliveryTimer?.cancel();
    setState(() { _runs = 0; _wickets = 0; _balls = 0; _lastRuns = 0; _deliveryLive = false; _inningsOver = false; _message = 'New innings. Set your stance.'; _shotName = 'WAITING'; });
  }
  @override
  void dispose() { _deliveryTimer?.cancel(); super.dispose(); }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('CRICKET ARCADE')),
    body: ListView(padding: const EdgeInsets.all(18), children: [
      Container(
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(color: const Color(0xFF176B4D), borderRadius: BorderRadius.circular(22)),
        child: Column(children: [
          const Text('YOUR INNINGS', style: TextStyle(letterSpacing: 2, fontWeight: FontWeight.bold, color: Colors.white70)),
          const SizedBox(height: 8),
          Text('$_runs / $_wickets', style: const TextStyle(fontSize: 46, fontWeight: FontWeight.w900)),
          const SizedBox(height: 4),
          Text('$_overs.$_ballInOver overs  •  2-over challenge', style: const TextStyle(color: Colors.white70)),
          const SizedBox(height: 14),
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            _statPill('LAST BALL', '$_lastRuns'), const SizedBox(width: 8),
            _statPill('BALL', _balls == 0 ? '-' : '$_balls'), const SizedBox(width: 8),
            _statPill('SHOT', _shotName),
          ]),
        ]),
      ),
      const SizedBox(height: 16),
      Container(height: 190, decoration: BoxDecoration(borderRadius: BorderRadius.circular(22), color: const Color(0xFF1E6048), border: Border.all(color: const Color(0xFF34785D))), child: Stack(children: [
        Positioned.fill(child: CustomPaint(painter: _PitchPainter())),
        Align(alignment: Alignment.center, child: AnimatedContainer(duration: const Duration(milliseconds: 220), width: _deliveryLive ? 34 : 25, height: _deliveryLive ? 34 : 25, decoration: BoxDecoration(color: const Color(0xFFFFD166), shape: BoxShape.circle, boxShadow: [BoxShadow(color: Colors.black.withValues(alpha: .3), blurRadius: 12)]), child: const Icon(Icons.sports_cricket, color: Color(0xFF27313C), size: 18))),
        const Positioned(left: 14, top: 12, child: Text('THE CREASE', style: TextStyle(color: Colors.white70, fontSize: 10, letterSpacing: 1.5, fontWeight: FontWeight.bold))),
        Positioned(right: 14, bottom: 12, child: Text(_deliveryLive ? 'PLAY YOUR SHOT!' : 'READY', style: const TextStyle(color: Colors.white70, fontSize: 10, letterSpacing: 1.5, fontWeight: FontWeight.bold))),
      ])),
      const SizedBox(height: 14),
      Container(padding: const EdgeInsets.all(15), decoration: BoxDecoration(color: const Color(0xFF19283D), borderRadius: BorderRadius.circular(16)), child: Text(_message, textAlign: TextAlign.center, style: const TextStyle(fontWeight: FontWeight.w700))),
      const SizedBox(height: 14),
      if (!_deliveryLive && !_inningsOver) FilledButton.icon(onPressed: _bowl, icon: const Icon(Icons.sports_cricket), label: const Text('BOWL NEXT BALL'), style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52))),
      if (_deliveryLive) ...[
        const Text('CHOOSE YOUR SHOT', textAlign: TextAlign.center, style: TextStyle(color: Colors.white70, fontWeight: FontWeight.bold, letterSpacing: 1.2)),
        const SizedBox(height: 10),
        Wrap(spacing: 8, runSpacing: 8, alignment: WrapAlignment.center, children: [
          _shotButton('DEFEND', ShotType.defend), _shotButton('STRAIGHT', ShotType.straight),
          _shotButton('COVER DRIVE', ShotType.cover), _shotButton('PULL', ShotType.pull), _shotButton('SWEEP', ShotType.sweep),
        ]),
      ],
      if (_inningsOver) FilledButton.icon(onPressed: _reset, icon: const Icon(Icons.replay), label: const Text('PLAY AGAIN'), style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52))),
      const SizedBox(height: 12),
      const Text('Timing matters: play near the delivery window for cleaner contact. This is an arcade game, not a simulation of professional coaching or real match conditions.', style: TextStyle(color: Colors.white38, fontSize: 11), textAlign: TextAlign.center),
    ]),
  );
  Widget _shotButton(String label, ShotType shot) => FilledButton.tonal(onPressed: () => _playShot(shot), child: Text(label));
  Widget _statPill(String label, String value) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
    decoration: BoxDecoration(color: Colors.black.withValues(alpha: .18), borderRadius: BorderRadius.circular(12)),
    child: Column(children: [Text(label, style: const TextStyle(fontSize: 8, color: Colors.white60, letterSpacing: 1)), Text(value, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900))]),
  );
}

class _PitchPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final center = size.width / 2;
    final line = Paint()..color = Colors.white.withValues(alpha: .55)..strokeWidth = 1;
    canvas.drawLine(Offset(center, 0), Offset(center, size.height), line);
    final pitch = Paint()..color = const Color(0xFFB4A06A);
    canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(center, size.height / 2), width: 82, height: size.height * .64), const Radius.circular(8)), pitch);
    final crease = Paint()..color = Colors.white.withValues(alpha: .8)..strokeWidth = 3;
    canvas.drawLine(Offset(center - 35, size.height * .23), Offset(center + 35, size.height * .23), crease);
    canvas.drawLine(Offset(center - 35, size.height * .77), Offset(center + 35, size.height * .77), crease);
    final stumps = Paint()..color = const Color(0xFFF3E8C8)..strokeWidth = 3;
    for (var i = -1; i <= 1; i++) {
      canvas.drawLine(Offset(center + i * 7, size.height * .19), Offset(center + i * 7, size.height * .27), stumps);
    }
  }
  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

Widget _sectionHeader(String title, String subtitle) => Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
  Text(title, style: const TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.2)),
  const SizedBox(height: 4),
  Text(subtitle, style: const TextStyle(color: Colors.white54, fontSize: 12)),
]);
Widget _notice(String title, String message) => Card(child: Padding(
  padding: const EdgeInsets.all(16),
  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
    const SizedBox(height: 5),
    Text(message, style: const TextStyle(color: Colors.white60, fontSize: 12)),
  ]),
));
