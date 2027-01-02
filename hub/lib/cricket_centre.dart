import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:http/http.dart' as http;

class CricketCentreApi {
  static const _base = 'https://api.cricapi.com/v1';

  static Future<Map<String, dynamic>> get(String endpoint, String key, {Map<String, String> params = const {}}) async {
    if (key.trim().isEmpty) throw Exception('Add your CricketData API key in Settings.');
    final query = <String, String>{'apikey': key.trim(), 'offset': '0', ...params};
    final response = await http.get(Uri.parse('$_base/$endpoint').replace(queryParameters: query)).timeout(const Duration(seconds: 20));
    if (response.statusCode != 200) throw Exception('CricketData returned HTTP ${response.statusCode}.');
    final body = Map<String, dynamic>.from(jsonDecode(response.body) as Map);
    if (body['status'] == 'failure') throw Exception((body['reason'] ?? body['message'] ?? body['info'] ?? 'Provider rejected the request.').toString());
    return body;
  }

  static Map<String, dynamic> record(dynamic value) {
    dynamic current = value;
    for (var depth = 0; depth < 5; depth++) {
      if (current is! Map) break;
      final map = Map<String, dynamic>.from(current);
      dynamic nested;
      for (final key in ['data', 'player', 'profile', 'match', 'scorecard']) {
        if (map[key] is Map) { nested = map[key]; break; }
      }
      if (nested == null) return map;
      current = nested;
    }
    return current is Map ? Map<String, dynamic>.from(current) : <String, dynamic>{};
  }

  static List<Map<String, dynamic>> rows(dynamic value) {
    dynamic payload = value;
    if (payload is Map) {
      for (final key in ['data', 'matches', 'players', 'series', 'innings', 'records', 'items', 'matchList']) {
        if (payload[key] is List) { payload = payload[key]; break; }
      }
    }
    if (payload is List) return payload.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
    if (payload is Map) return [Map<String, dynamic>.from(payload)];
    return [];
  }

  static List<Map<String, dynamic>> playerRows(dynamic value) {
    dynamic payload = value;
    if (payload is Map) {
      for (final key in ['players', 'player', 'records', 'items']) {
        if (payload[key] is List || payload[key] is Map) {
          payload = payload[key];
          break;
        }
      }
    }
    return rows(payload).map((player) {
      final nested = player['player'] is Map
          ? Map<String, dynamic>.from(player['player'])
          : <String, dynamic>{};
      return <String, dynamic>{...player, ...nested};
    }).where((player) {
      final name = (player['name'] ?? player['playerName'] ?? player['fullName'] ?? '').toString().trim();
      return name.isNotEmpty;
    }).toList();
  }

  static String playerName(Map<String, dynamic> player) =>
      (player['name'] ?? player['playerName'] ?? player['fullName'] ?? 'Unknown player').toString().trim();

  static List<String> teamNames(dynamic value) {
    if (value is List) return value.map((item) => item.toString().trim()).where((item) => item.isNotEmpty).toList();
    if (value is String && value.trim().isNotEmpty) {
      return value.split(RegExp(r'\s+(?:vs\.?|v)\s+|\s*[,|]\s*')).map((item) => item.trim()).where((item) => item.isNotEmpty).toList();
    }
    return const [];
  }

  static String displayTeams(dynamic value) => teamNames(value).join('  •  ');

  static bool matchesCategory(Map<String, dynamic> item, String category) {
    if (category == 'All') return true;
    final text = '${item['name'] ?? ''} ${item['gender'] ?? ''} ${item['matchGender'] ?? ''}'.toLowerCase();
    final underAge = RegExp(r'\b(u\s?-?\s?\d{2}|under\s?\d{2}|youth|junior)\b').hasMatch(text);
    if (category == 'Under-age') return underAge;
    final women = text.contains('women') || text.contains('female') || text.contains('wpl') || text.contains('wt20');
    final men = text.contains('men') || text.contains('male');
    return category == 'Women' ? women : men && !women && !underAge;
  }
}

class CricketCountryOptions {
  static const names = <String>[
    'Afghanistan','Australia','Bangladesh','England','New Zealand','Pakistan','South Africa','Sri Lanka','West Indies','Zimbabwe','Ireland',
    'Argentina','Austria','Bahamas','Bahrain','Belgium','Belize','Bermuda','Bhutan','Botswana','Brazil','Bulgaria','Brunei','Cambodia','Cameroon','Canada','Cayman Islands','Chile','China','Cook Islands','Costa Rica','Croatia','Cuba','Cyprus','Czech Republic','Denmark','Estonia','Eswatini','Falkland Islands','Fiji','Finland','France','Gambia','Germany','Ghana','Gibraltar','Greece','Guernsey','Hong Kong','Hungary','Indonesia','Iran','Isle of Man','Israel','Italy','Ivory Coast','Japan','Jersey','Kenya','Kuwait','Lesotho','Luxembourg','Malawi','Malaysia','Maldives','Mali','Malta','Mauritius','Mexico','Mongolia','Morocco','Mozambique','Myanmar','Namibia','Nepal','Netherlands','Nigeria','Norway','Oman','Panama','Papua New Guinea','Peru','Philippines','Portugal','Qatar','Romania','Russia','Rwanda','Saint Helena','Samoa','Saudi Arabia','Scotland','Serbia','Seychelles','Sierra Leone','Singapore','Slovenia','South Korea','Spain','Suriname','Sweden','Switzerland','Tajikistan','Tanzania','Thailand','Timor-Leste','Tonga','Turkey','Turks and Caicos Islands','Uganda','United Arab Emirates','United States','Uzbekistan','Vanuatu','Zambia'
  ];
  static const flags = <String, String>{
    'Afghanistan':'🇦🇫','Australia':'🇦🇺','Bangladesh':'🇧🇩','England':'🏴','New Zealand':'🇳🇿','Pakistan':'🇵🇰','South Africa':'🇿🇦','Sri Lanka':'🇱🇰','West Indies':'🏏','Zimbabwe':'🇿🇼','Ireland':'🇮🇪','Argentina':'🇦🇷','Austria':'🇦🇹','Bahamas':'🇧🇸','Bahrain':'🇧🇭','Belgium':'🇧🇪','Belize':'🇧🇿','Bermuda':'🇧🇲','Bhutan':'🇧🇹','Botswana':'🇧🇼','Brazil':'🇧🇷','Bulgaria':'🇧🇬','Brunei':'🇧🇳','Cambodia':'🇰🇭','Cameroon':'🇨🇲','Canada':'🇨🇦','Cayman Islands':'🇰🇾','Chile':'🇨🇱','China':'🇨🇳','Cook Islands':'🇨🇰','Costa Rica':'🇨🇷','Croatia':'🇭🇷','Cuba':'🇨🇺','Cyprus':'🇨🇾','Czech Republic':'🇨🇿','Denmark':'🇩🇰','Estonia':'🇪🇪','Eswatini':'🇸🇿','Fiji':'🇫🇯','Finland':'🇫🇮','France':'🇫🇷','Gambia':'🇬🇲','Germany':'🇩🇪','Ghana':'🇬🇭','Gibraltar':'🇬🇮','Greece':'🇬🇷','Guernsey':'🇬🇬','Hong Kong':'🇭🇰','Hungary':'🇭🇺','Indonesia':'🇮🇩','Iran':'🇮🇷','Isle of Man':'🇮🇲','Israel':'🇮🇱','Italy':'🇮🇹','Ivory Coast':'🇨🇮','Japan':'🇯🇵','Jersey':'🇯🇪','Kenya':'🇰🇪','Kuwait':'🇰🇼','Lesotho':'🇱🇸','Luxembourg':'🇱🇺','Malawi':'🇲🇼','Malaysia':'🇲🇾','Maldives':'🇲🇻','Mali':'🇲🇱','Malta':'🇲🇹','Mauritius':'🇲🇺','Mexico':'🇲🇽','Mongolia':'🇲🇳','Morocco':'🇲🇦','Mozambique':'🇲🇿','Myanmar':'🇲🇲','Namibia':'🇳🇦','Nepal':'🇳🇵','Netherlands':'🇳🇱','Nigeria':'🇳🇬','Norway':'🇳🇴','Oman':'🇴🇲','Panama':'🇵🇦','Papua New Guinea':'🇵🇬','Peru':'🇵🇪','Philippines':'🇵🇭','Portugal':'🇵🇹','Qatar':'🇶🇦','Romania':'🇷🇴','Russia':'🇷🇺','Rwanda':'🇷🇼','Samoa':'🇼🇸','Saudi Arabia':'🇸🇦','Scotland':'🏴','Serbia':'🇷🇸','Seychelles':'🇸🇨','Sierra Leone':'🇸🇱','Singapore':'🇸🇬','Slovenia':'🇸🇮','South Korea':'🇰🇷','Spain':'🇪🇸','Suriname':'🇸🇷','Sweden':'🇸🇪','Switzerland':'🇨🇭','Tajikistan':'🇹🇯','Tanzania':'🇹🇿','Thailand':'🇹🇭','Timor-Leste':'🇹🇱','Tonga':'🇹🇴','Turkey':'🇹🇷','Turks and Caicos Islands':'🇹🇨','Uganda':'🇺🇬','United Arab Emirates':'🇦🇪','United States':'🇺🇸','Uzbekistan':'🇺🇿','Vanuatu':'🇻🇺','Zambia':'🇿🇲'
  };
  static String flag(String country) => flags[country] ?? '🌐';
}
class CricketCentrePage extends StatefulWidget {
  const CricketCentrePage({super.key});
  static const sectionVersion = '05';
  @override
  State<CricketCentrePage> createState() => _CricketCentrePageState();
}

class _CricketCentrePageState extends State<CricketCentrePage> with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 6, vsync: this);
  String _matchScope = 'All';
  String _selectedYear = 'All years';
  int _matchOffset = 0;
  bool _hasMoreMatches = false, _loadingMoreMatches = false;
  String _key = '';
  String _search = '';
  String _playerQuery = '';
  String _genderFilter = 'All';
  String _competitionRegion = 'All regions';
  String _countrySearch = '';
  Set<String> _favoriteSeries = {};
  final Set<String> _favoriteCountries = {};
  List<Map<String, dynamic>> _countries = [];
  List<Map<String, dynamic>> _recentMatches = [];
  Timer? _playerSearchTimer;
  bool _loadingMatches = false, _loadingSeries = false, _loadingPlayers = false;
  String? _matchError, _seriesError, _playerError;
  List<Map<String, dynamic>> _matches = [], _series = [], _players = [];
  Set<String> _savedMatches = {}, _followedPlayers = {};
  List<String> _recent = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final prefs = await SharedPreferences.getInstance();
    _key = await const FlutterSecureStorage().read(key: 'cricketdata_api_key') ?? '';
    _savedMatches = (prefs.getStringList('hub_saved_matches') ?? []).toSet();
    _followedPlayers = (prefs.getStringList('hub_followed_players') ?? []).toSet();
    _recent = prefs.getStringList('hub_recent_matches') ?? [];
    _recentMatches = (prefs.getStringList('hub_recent_match_details') ?? []).map((raw) { try { return Map<String, dynamic>.from(jsonDecode(raw) as Map); } catch (_) { return <String, dynamic>{}; } }).where((item) => item.isNotEmpty).toList();
    _favoriteSeries = (prefs.getStringList('hub_favorite_series') ?? const []).toSet();
    final archiveCache = prefs.getString('hub_match_archive');
    if (archiveCache != null) { try { _matches = CricketCentreApi.rows(jsonDecode(archiveCache)); _matchOffset = _matches.length; } catch (_) {} }
    _genderFilter = prefs.getString('hub_gender_filter') ?? 'All';
    _favoriteCountries.addAll(prefs.getStringList('hub_favorite_countries') ?? const []);
    if (mounted) setState(() {});
    if (_key.isNotEmpty) {
      _loadMatches();
      _loadSeries();
      _loadCountries();
    }
  }

  Future<void> _loadCountries() async { try { final result = await CricketCentreApi.get('countriesList', _key); if (mounted) setState(() => _countries = CricketCentreApi.rows(result['data'])); } catch (_) {} }

  Future<void> _loadMatches() async {
    setState(() { _loadingMatches = true; _matchError = null; });
    try {
      final result = await CricketCentreApi.get('matches', _key);
      final rows = CricketCentreApi.rows(result['data']);
      final info = result['info'] is Map ? Map<String, dynamic>.from(result['info']) : <String, dynamic>{};
      if (!mounted) return;
      setState(() {
        _matches = rows;
        _matchOffset = rows.length;
        final total = int.tryParse('${info['totalRows'] ?? ''}');
        _hasMoreMatches = total == null ? rows.length >= 25 : _matchOffset < total;
        _loadingMatches = false;
      });
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('hub_match_archive', jsonEncode(_matches));
    } catch (e) {
      if (mounted) setState(() { _matchError = e.toString().replaceFirst('Exception: ', ''); _loadingMatches = false; });
    }
  }

  Future<void> _loadSeries() async {
    setState(() { _loadingSeries = true; _seriesError = null; });
    try {
      final result = await CricketCentreApi.get('series', _key);
      if (!mounted) return;
      setState(() { _series = CricketCentreApi.rows(result['data']); _loadingSeries = false; });
    } catch (e) {
      if (mounted) setState(() { _seriesError = e.toString().replaceFirst('Exception: ', ''); _loadingSeries = false; });
    }
  }

  Future<void> _loadMoreMatches() async {
    if (_loadingMoreMatches || !_hasMoreMatches) return;
    setState(() => _loadingMoreMatches = true);
    try {
      final result = await CricketCentreApi.get('matches', _key, params: {'offset': '$_matchOffset'});
      final page = CricketCentreApi.rows(result['data']);
      final info = result['info'] is Map ? Map<String, dynamic>.from(result['info']) : <String, dynamic>{};
      if (!mounted) return;
      setState(() {
        final known = _matches.map((m) => (m['id'] ?? '').toString()).toSet();
        _matches.addAll(page.where((m) => !known.contains((m['id'] ?? '').toString())));
        _matchOffset += page.length;
        final total = int.tryParse('${info['totalRows'] ?? ''}');
        _hasMoreMatches = page.isNotEmpty && (total == null ? page.length >= 25 : _matchOffset < total);
        _loadingMoreMatches = false;
      });
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('hub_match_archive', jsonEncode(_matches.take(1000).toList()));
    } catch (e) {
      if (mounted) {
        setState(() => _loadingMoreMatches = false);
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Could not load more archive matches: $e')));
      }
    }
  }

  void _schedulePlayerSearch(String value) { _playerQuery = value; _playerSearchTimer?.cancel(); _playerSearchTimer = Timer(const Duration(milliseconds: 450), _loadPlayers); }

  Future<void> _loadPlayers() async {
    setState(() { _loadingPlayers = true; _playerError = null; });
    try {
      if (_playerQuery.trim().isEmpty) {
        if (mounted) setState(() { _players = []; _loadingPlayers = false; _playerError = null; });
        return;
      }
      final result = await CricketCentreApi.get('players', _key, params: {'search': _playerQuery.trim()});
      if (!mounted) return;
      setState(() { _players = CricketCentreApi.playerRows(result['data']); _loadingPlayers = false; });
    } catch (e) {
      if (mounted) setState(() { _playerError = e.toString().replaceFirst('Exception: ', ''); _loadingPlayers = false; });
    }
  }

  Future<void> _saveSet(String key, Set<String> values) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList(key, values.toList());
  }

  Future<void> _toggleMatch(Map<String, dynamic> match) async {
    final id = (match['id'] ?? '').toString();
    if (id.isEmpty) return;
    setState(() => _savedMatches.contains(id) ? _savedMatches.remove(id) : _savedMatches.add(id));
    await _saveSet('hub_saved_matches', _savedMatches);
  }

  Future<void> _togglePlayer(Map<String, dynamic> player) async {
    final id = (player['id'] ?? '').toString();
    if (id.isEmpty) return;
    setState(() => _followedPlayers.contains(id) ? _followedPlayers.remove(id) : _followedPlayers.add(id));
    await _saveSet('hub_followed_players', _followedPlayers);
  }

  Future<void> _openMatch(Map<String, dynamic> match) async {
    final id = (match['id'] ?? '').toString();
    if (id.isEmpty) return;
    _recent.remove(id);
    _recent.insert(0, id);
    _recentMatches.removeWhere((item) => (item['id'] ?? '').toString() == id);
    _recentMatches.insert(0, Map<String, dynamic>.from(match));
    if (_recentMatches.length > 20) _recentMatches = _recentMatches.take(20).toList();
    if (_recent.length > 20) _recent = _recent.take(20).toList();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList('hub_recent_matches', _recent);
    await prefs.setStringList('hub_recent_match_details', _recentMatches.map(jsonEncode).toList());
    if (!mounted) return;
    Navigator.push(context, MaterialPageRoute(builder: (_) => CricketMatchDetailPage(match: match, apiKey: _key)));
  }

  @override
  void dispose() { _playerSearchTimer?.cancel(); _tabs.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('CRICKET CENTRE ${CricketCentrePage.sectionVersion}'), bottom: TabBar(controller: _tabs, isScrollable: true, tabs: const [
      Tab(text: 'Matches'), Tab(text: 'Series'), Tab(text: 'Players'),
      Tab(text: 'Watchlist'), Tab(text: 'Preferences'), Tab(text: 'Competitions'),
    ])),
    body: _key.isEmpty
      ? const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('Add a CricketData API key in Settings to browse matches, series and player records. Your offline scorer and games remain available without it.')))
      : TabBarView(controller: _tabs, children: [
        _matchList(), _seriesList(), _playerList(), _watchlist(), _preferences(), _competitionsList(),
      ]),
  );

  Widget _matchList() {
    final rows = _matches.where((m) {
      final text = '${m['name']} ${m['status']} ${m['teams']} ${m['country']}'.toLowerCase();
      final genderMatch = CricketCentreApi.matchesCategory(m, _genderFilter);
      final countryMatch = _favoriteCountries.isEmpty || _favoriteCountries.any((country) => text.contains(country.toLowerCase()));
      final status = (m['status'] ?? '').toString().toLowerCase();
      final previous = ['won by', 'won the match', 'tied', 'no result', 'draw', 'abandoned', 'completed', 'match ended'].any(status.contains);
      final scopeMatch = _matchScope == 'All' || (_matchScope == 'Previous' && previous) || (_matchScope == 'Current' && !previous);
      final dateText = (m['date'] ?? m['dateTimeGMT'] ?? '').toString();
      final yearMatch = _selectedYear == 'All years' || dateText.startsWith(_selectedYear);
      return text.contains(_search.toLowerCase()) && genderMatch && countryMatch && scopeMatch && yearMatch;
    }).toList();
    return RefreshIndicator(onRefresh: _loadMatches, child: ListView(padding: const EdgeInsets.all(16), children: [
      TextField(decoration: const InputDecoration(prefixIcon: Icon(Icons.search), labelText: 'Search matches'), onChanged: (v) => setState(() => _search = v)),
      const SizedBox(height: 8),
      Wrap(spacing: 8, children: ['All', 'Current', 'Previous'].map((scope) => ChoiceChip(label: Text({'All':'All matches','Current':'Current / upcoming','Previous':'Historical results'}[scope]!), selected: _matchScope == scope, onSelected: (_) { setState(() => _matchScope = scope); })).toList()),
      const SizedBox(height: 8),
      DropdownButtonFormField<String>(
        value: _selectedYear,
        decoration: const InputDecoration(labelText: 'Archive year'),
        items: ['All years', ...List.generate(50, (i) => (DateTime.now().year - i).toString())].map((year) => DropdownMenuItem(value: year, child: Text(year))).toList(),
        onChanged: (year) => setState(() => _selectedYear = year ?? 'All years'),
      ),
      const SizedBox(height: 10),
      if (_loadingMatches) const LinearProgressIndicator(),
      if (_matchError != null) _errorLine(_matchError!, _loadMatches),
      if (!_loadingMatches && rows.isEmpty) const Text('No matches found for these filters in the loaded archive pages.'),
      ...rows.map((m) => _matchTile(m)),
      if (_hasMoreMatches) Padding(padding: const EdgeInsets.symmetric(vertical: 12), child: OutlinedButton.icon(
        onPressed: _loadingMoreMatches ? null : _loadMoreMatches,
        icon: const Icon(Icons.expand_more),
        label: Text(_loadingMoreMatches ? 'LOADING ARCHIVE…' : 'LOAD MORE HISTORICAL MATCHES'),
      )),
      const Text('Coverage depends on the provider catalogue. This pages through available historical records; it cannot guarantee every match ever played.', style: TextStyle(color: Colors.white54, fontSize: 11)),
    ]));
  }

  Widget _matchTile(Map<String, dynamic> m) => ListTile(
    contentPadding: const EdgeInsets.symmetric(vertical: 5),
    leading: const Icon(Icons.sports_cricket),
    title: Text((m['name'] ?? 'Cricket match').toString()),
    subtitle: Text('${m['status'] ?? 'Status unavailable'}\n${CricketCentreApi.displayTeams(m['teams']).isEmpty ? 'Teams not supplied' : CricketCentreApi.displayTeams(m['teams'])}', maxLines: 3),
    isThreeLine: true,
    trailing: IconButton(tooltip: _savedMatches.contains((m['id'] ?? '').toString()) ? 'Remove saved match' : 'Save match',
      onPressed: () => _toggleMatch(m), icon: Icon(_savedMatches.contains((m['id'] ?? '').toString()) ? Icons.bookmark : Icons.bookmark_border)),
    onTap: () => _openMatch(m),
  );

  Widget _seriesList() => RefreshIndicator(onRefresh: _loadSeries, child: ListView(padding: const EdgeInsets.all(16), children: [
    if (_loadingSeries) const LinearProgressIndicator(),
    if (_seriesError != null) _errorLine(_seriesError!, _loadSeries),
    ..._series.map((s) => ListTile(
      leading: const Icon(Icons.emoji_events_outlined),
      title: Text((s['name'] ?? 'Cricket series').toString()),
      subtitle: Text('${s['startDate'] ?? ''} – ${s['endDate'] ?? ''}  •  ${s['matches'] ?? '?'} matches'),
      onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CricketSeriesDetailPage(series: s, apiKey: _key))),
    )),
  ]));

  Widget _playerList() => RefreshIndicator(onRefresh: _loadPlayers, child: ListView(padding: const EdgeInsets.all(16), children: [
    TextField(decoration: const InputDecoration(prefixIcon: Icon(Icons.search), labelText: 'Search players'), onChanged: _schedulePlayerSearch),
    const SizedBox(height: 10),
    if (_loadingPlayers) const LinearProgressIndicator(),
    if (_playerError != null) _errorLine(_playerError!, _loadPlayers),
    if (_playerQuery.trim().isEmpty && !_loadingPlayers)
      const Padding(padding: EdgeInsets.symmetric(vertical: 18), child: Text('Search for a player by name. The provider requires a search term; loading an unfiltered player directory is not supported.')),
    if (_playerQuery.trim().isNotEmpty && !_loadingPlayers && _players.isEmpty && _playerError == null)
      const Padding(padding: EdgeInsets.symmetric(vertical: 18), child: Text('No matching players were returned.')),
    ..._players.where((p) {
      final country = (p['country'] ?? p['nationality'] ?? '').toString();
      final genderMatch = CricketCentreApi.matchesCategory(p, _genderFilter);
      final countryMatch = _favoriteCountries.isEmpty || _favoriteCountries.any((item) => country.toLowerCase().contains(item.toLowerCase()));
      return genderMatch && countryMatch;
    }).map((p) => ListTile(
      leading: CricketPlayerAvatar(imageUrl: p['playerImg'], size: 48),
      title: Text(CricketCentreApi.playerName(p)),
      subtitle: Text((p['country'] ?? p['nationality'] ?? '').toString()),
      trailing: IconButton(onPressed: () => _togglePlayer(p), icon: Icon(_followedPlayers.contains((p['id'] ?? '').toString()) ? Icons.star : Icons.star_border)),
      onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CricketPlayerDetailPage(player: p, apiKey: _key))),
    )),
  ]));

  Widget _watchlist() {
    final saved = _matches.where((m) => _savedMatches.contains((m['id'] ?? '').toString())).toList();
    final followed = _players.where((p) => _followedPlayers.contains((p['id'] ?? '').toString())).toList();
    return ListView(padding: const EdgeInsets.all(16), children: [
      const Text('SAVED MATCHES', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      if (saved.isEmpty) const Text('Saved matches appear here when they are in the loaded match list.'),
      ...saved.map(_matchTile),
      const Divider(height: 28),
      const Text('FOLLOWED PLAYERS', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      if (followed.isEmpty) const Text('Follow players from the Players tab.'),
      ...followed.map((p) => ListTile(title: Text((p['name'] ?? '').toString()), subtitle: Text((p['country'] ?? '').toString()))),
      const Divider(height: 28),
      const Text('RECENTLY VIEWED MATCHES', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      if (_recentMatches.isEmpty) const Text('Matches you open appear here with their names and teams.'),
      ..._recentMatches.map((match) => ListTile(title: Text((match['name'] ?? 'Previous match').toString()), subtitle: Text((match['status'] ?? '').toString()), onTap: () => _openMatch(match))),
      const Text('The watchlist is stored on this device. It does not send push notifications or sync to an account.', style: TextStyle(color: Colors.white54, fontSize: 12)),
    ]);
  }

  Widget _preferences() => ListView(padding: const EdgeInsets.all(16), children: [
    const Text('YOUR CRICKET PREFERENCES', style: TextStyle(fontWeight: FontWeight.w600)),
    const Text('These settings are saved locally on this device.', style: TextStyle(color: Colors.white60)),
    DropdownButtonFormField<String>(
      value: _genderFilter,
      decoration: const InputDecoration(labelText: 'Competition category'),
      items: const ['All', 'Men', 'Women', 'Under-age'].map((v) => DropdownMenuItem(value: v, child: Text(v))).toList(),
      onChanged: (v) async {
        if (v == null) return;
        setState(() => _genderFilter = v);
        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('hub_gender_filter', v);
      },
    ),
    const SizedBox(height: 16), const Text('FAVOURITE COUNTRIES'),
    TextField(decoration: const InputDecoration(prefixIcon: Icon(Icons.search), labelText: 'Find a country'), onChanged: (value) => setState(() => _countrySearch = value.trim().toLowerCase())),
    Wrap(spacing: 8, children: [
      TextButton(onPressed: () async { setState(() => _favoriteCountries.addAll(CricketCountryOptions.names)); final p = await SharedPreferences.getInstance(); await p.setStringList('hub_favorite_countries', _favoriteCountries.toList()); }, child: const Text('SELECT ALL')),
      TextButton(onPressed: () async { setState(() => _favoriteCountries.clear()); final p = await SharedPreferences.getInstance(); await p.remove('hub_favorite_countries'); }, child: const Text('CLEAR ALL')),
    ]),
    Wrap(spacing: 8, runSpacing: 6, children: CricketCountryOptions.names.where((name) => name.toLowerCase().contains(_countrySearch)).map((name) => FilterChip(avatar: Text(CricketCountryOptions.flag(name)), label: Text(name), selected: _favoriteCountries.contains(name), onSelected: (v) async { setState(() => v ? _favoriteCountries.add(name) : _favoriteCountries.remove(name)); final p = await SharedPreferences.getInstance(); await p.setStringList('hub_favorite_countries', _favoriteCountries.toList()); })).toList()),
    const Text('Star players in the Players tab to keep a local favourites list. No account or cloud sync is needed.')
  ]);

  Widget _competitionsList() {
    const regions = ['All regions','India','Australia','Pakistan','South Africa','England','Caribbean','UAE','Bangladesh','Sri Lanka','USA','Nepal','Canada','Belgium','Ireland','Scotland','Netherlands','Afghanistan'];
    const terms = <String, List<String>>{
      'india':['india','ipl','ranji','syed mushtaq','vijay hazare'],'australia':['australia','big bash','bbl','sheffield shield'],
      'pakistan':['pakistan','psl'],'south africa':['south africa','sa20'],'england':['england','county','the hundred'],
      'caribbean':['caribbean','west indies','cpl'],'uae':['uae','emirates','ilt20'],'bangladesh':['bangladesh','bpl'],
      'sri lanka':['sri lanka','lpl'],'usa':['usa','major league cricket','mlc'],'nepal':['nepal','everest premier'],
      'canada':['canada','global t20 canada'],'belgium':['belgium'],'ireland':['ireland'],'scotland':['scotland'],
      'netherlands':['netherlands'],'afghanistan':['afghanistan']
    };
    final visible = _series.where((item) {
      if (_competitionRegion == 'All regions') return true;
      final name = (item['name'] ?? '').toString().toLowerCase();
      return (terms[_competitionRegion.toLowerCase()] ?? [_competitionRegion.toLowerCase()]).any(name.contains);
    }).toList();
    final recommended = _series.where((item) {
      final name = (item['name'] ?? '').toString().toLowerCase();
      return _favoriteCountries.any((country) {
        final key = country.toLowerCase();
        if (key == 'india') return name.contains('india') || name.contains('indian') || name.contains('ipl');
        if (key == 'united states') return name.contains('usa') || name.contains('major league cricket');
        if (key == 'united arab emirates') return name.contains('uae') || name.contains('ilt20');
        if (key == 'west indies') return name.contains('west indies') || name.contains('caribbean') || name.contains('cpl');
        return name.contains(key);
      });
    }).take(5).toList();
    return ListView(padding: const EdgeInsets.all(16), children: [
      const Text('DOMESTIC & REGIONAL COMPETITIONS', style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 1)),
      const Text('Separate from international match browsing. Availability depends on the provider series catalogue.', style: TextStyle(color: Colors.white60, fontSize: 12)),
      const Text('RECOMMENDED FOR YOUR COUNTRIES', style: TextStyle(fontWeight: FontWeight.w700)),
      if (_favoriteCountries.isEmpty) const Text('Choose favourite countries in Preferences to get competition suggestions.', style: TextStyle(color: Colors.white60)),
      ...recommended.map((item) => ListTile(
        leading: const Icon(Icons.recommend_outlined),
        title: Text((item['name'] ?? 'Competition').toString()),
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CricketSeriesDetailPage(series: item, apiKey: _key))),
      )),
      const SizedBox(height: 12),
      DropdownButtonFormField<String>(value: _competitionRegion, decoration: const InputDecoration(labelText: 'Region / country'), items: regions.map((r) => DropdownMenuItem(value: r, child: Text(r))).toList(), onChanged: (v) => setState(() => _competitionRegion = v ?? 'All regions')),
      if (_loadingSeries) const LinearProgressIndicator(),
      if (_seriesError != null) _errorLine(_seriesError!, _loadSeries),
      if (visible.isEmpty) const Text('No matching competitions in the loaded provider catalogue.'),
      ...visible.map((item) {
        final id = (item['id'] ?? '').toString();
        final saved = _favoriteSeries.contains(id);
        return ListTile(
          title: Text((item['name'] ?? 'Competition').toString()),
          subtitle: Text('${item['startDate'] ?? ''} – ${item['endDate'] ?? ''}'),
          trailing: IconButton(onPressed: () async { setState(() => saved ? _favoriteSeries.remove(id) : _favoriteSeries.add(id)); final prefs = await SharedPreferences.getInstance(); await prefs.setStringList('hub_favorite_series', _favoriteSeries.toList()); }, icon: Icon(saved ? Icons.star : Icons.star_border)),
          onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CricketSeriesDetailPage(series: item, apiKey: _key))),
        );
      }),
    ]);
  }


  Widget _errorLine(String error, VoidCallback retry) => ListTile(
    leading: const Icon(Icons.error_outline, color: Colors.orangeAccent),
    title: Text(error),
    trailing: IconButton(onPressed: retry, icon: const Icon(Icons.refresh)),
  );
}

class CricketMatchDetailPage extends StatefulWidget {
  const CricketMatchDetailPage({super.key, required this.match, required this.apiKey});
  final Map<String, dynamic> match;
  final String apiKey;
  @override
  State<CricketMatchDetailPage> createState() => _CricketMatchDetailPageState();
}

class _CricketMatchDetailPageState extends State<CricketMatchDetailPage> {
  Map<String, dynamic>? _info, _scorecard;
  String? _error;
  bool _loading = true;

  @override
  void initState() { super.initState(); _load(); }
  Future<void> _load() async {
    final id = (widget.match['id'] ?? '').toString();
    final errors = <String>[];
    try {
      final result = await CricketCentreApi.get('match_info', widget.apiKey, params: {'id': id});
      if (mounted) setState(() => _info = result['data'] is Map ? Map<String, dynamic>.from(result['data']) : widget.match);
    } catch (e) {
      errors.add('Match information: ${e.toString().replaceFirst('Exception: ', '')}');
    }
    try {
      final result = await CricketCentreApi.get('match_scorecard', widget.apiKey, params: {'id': id});
      final payload = result['data'];
      final normalized = payload is Map ? CricketCentreApi.record(payload) : payload is List ? {'innings': CricketCentreApi.rows(payload)} : <String, dynamic>{};
      if (mounted) setState(() => _scorecard = normalized);
    } catch (e) {
      errors.add('Scorecard: ${e.toString().replaceFirst('Exception: ', '')}');
    }
    if (mounted) setState(() { _error = errors.isEmpty ? null : errors.join(' • '); _loading = false; });
  }

  @override
  Widget build(BuildContext context) {
    final data = _info ?? widget.match;
    final teams = CricketCentreApi.teamNames(data['teams']).join('  vs  ');
    final scores = CricketCentreApi.rows(data['score'] ?? data['scores'] ?? data['innings']);
    return Scaffold(appBar: AppBar(title: const Text('Match scorecard')), body: SelectionArea(child: ListView(padding: const EdgeInsets.all(16), children: [
      Text(teams.isEmpty ? (data['name'] ?? 'Match').toString() : teams, style: const TextStyle(fontSize: 23, fontWeight: FontWeight.w800)),
      const SizedBox(height: 8),
      Text((data['status'] ?? '').toString(), style: const TextStyle(color: Color(0xFF8FC7A5))),
      const SizedBox(height: 8),
      Text('${data['venue'] ?? 'Venue unavailable'}  •  ${data['date'] ?? ''}  •  ${data['matchType'] ?? ''}', style: const TextStyle(color: Colors.white60)),
      const Divider(height: 28),
      const Text('INNINGS SUMMARY', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      ...scores.map((s) => ListTile(title: Text((s['inning'] ?? s['team'] ?? 'Innings').toString()), trailing: Text('${s['r'] ?? s['runs'] ?? 0}/${s['w'] ?? s['wickets'] ?? 0}  (${s['o'] ?? s['overs'] ?? 0})'))),
      const Divider(height: 28),
      const Text('DETAILED SCORECARD', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      if (_loading) const LinearProgressIndicator(),
      if (_error != null) Text('Scorecard unavailable: $_error', style: const TextStyle(color: Colors.orangeAccent)),
      if (_scorecard != null && _scorecard!.isNotEmpty) _JsonDataView(value: _scorecard!),
      if (!_loading && (_scorecard == null || _scorecard!.isEmpty)) const Text('The provider did not return a detailed scorecard for this match or API plan.'),
      if (_error != null && !_loading) TextButton.icon(onPressed: _load, icon: const Icon(Icons.refresh), label: const Text('RETRY DETAILS')),
    ])));
  }
}

class CricketSeriesDetailPage extends StatefulWidget {
  const CricketSeriesDetailPage({super.key, required this.series, required this.apiKey});
  final Map<String, dynamic> series;
  final String apiKey;
  @override
  State<CricketSeriesDetailPage> createState() => _CricketSeriesDetailPageState();
}
class _CricketSeriesDetailPageState extends State<CricketSeriesDetailPage> {
  Map<String, dynamic>? _data;
  String? _error;
  bool _loading = true;
  @override
  void initState() { super.initState(); _load(); }
  Future<void> _load() async {
    try {
      final result = await CricketCentreApi.get('series_info', widget.apiKey, params: {'id': (widget.series['id'] ?? '').toString()});
      if (mounted) setState(() { _data = result['data'] is Map ? Map<String, dynamic>.from(result['data']) : {}; _loading = false; });
    } catch (e) { if (mounted) setState(() { _error = e.toString(); _loading = false; }); }
  }
  @override
  Widget build(BuildContext context) {
    final info = _data?['info'] is Map ? Map<String, dynamic>.from(_data!['info']) : widget.series;
    final matches = CricketCentreApi.rows(_data?['matchList']);
    final wins = <String, int>{};
    final played = <String, int>{};
    for (final match in matches) {
      final teams = CricketCentreApi.teamNames(match['teams']);
      if (teams.length < 2) continue;
      final status = (match['status'] ?? '').toString().toLowerCase();
      final completed = status.contains('won by') || status.contains('won the match') || status.contains('tied') || status.contains('no result') || status.contains('abandoned');
      if (!completed) continue;
      for (final team in teams) { played[team] = (played[team] ?? 0) + 1; }
      if (status.contains('won by') || status.contains('won the match')) {
        final winner = teams.firstWhere((t) => status.contains(t.toLowerCase()), orElse: () => '');
        if (winner.isNotEmpty) wins[winner] = (wins[winner] ?? 0) + 1;
      }
    }
    final tableTeams = played.keys.toList()..sort((a,b) => (wins[b] ?? 0).compareTo(wins[a] ?? 0));
    return Scaffold(appBar: AppBar(title: const Text('SERIES CENTRE')), body: ListView(padding: const EdgeInsets.all(16), children: [
      Text((info['name'] ?? 'Series').toString(), style: const TextStyle(fontSize: 23, fontWeight: FontWeight.w800)),
      Text('${info['startdate'] ?? info['startDate'] ?? ''} – ${info['enddate'] ?? info['endDate'] ?? ''}'),
      if (_loading) const LinearProgressIndicator(),
      if (_error != null) Text(_error!, style: const TextStyle(color: Colors.orangeAccent)),
      const Divider(height: 28),
      const Text('RESULTS TABLE (DERIVED)', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      const Text('Derived from provider match statuses. Not an official tournament points table; abandoned/no-result and tournament-specific points rules are not inferred.', style: TextStyle(color: Colors.white54, fontSize: 11)),
      if (tableTeams.isNotEmpty) DataTable(columns: const [DataColumn(label: Text('TEAM')), DataColumn(label: Text('P')), DataColumn(label: Text('W'))], rows: tableTeams.map((team) => DataRow(cells: [DataCell(Text(team)), DataCell(Text('${played[team]}')), DataCell(Text('${wins[team] ?? 0}'))])).toList()),
      const Divider(height: 28),
      const Text('FIXTURES AND RESULTS', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      ...matches.map((m) => ListTile(title: Text((m['name'] ?? 'Match').toString()), subtitle: Text((m['status'] ?? '').toString()), trailing: Text((m['date'] ?? '').toString()))),
    ]));
  }
}

class CricketPlayerAvatar extends StatelessWidget {
  const CricketPlayerAvatar({super.key, required this.imageUrl, this.size = 48});
  final dynamic imageUrl;
  final double size;

  @override
  Widget build(BuildContext context) {
    final url = imageUrl?.toString().trim() ?? '';
    final fallback = CircleAvatar(radius: size / 2, child: const Icon(Icons.person_outline));
    if (url.isEmpty || url.contains('/icon512.png') || !(url.startsWith('https://') || url.startsWith('http://'))) return fallback;
    return ClipOval(
      child: Image.network(
        url,
        width: size,
        height: size,
        fit: BoxFit.cover,
        errorBuilder: (_, __, ___) => fallback,
        loadingBuilder: (context, child, progress) {
          if (progress == null) return child;
          return SizedBox(
            width: size,
            height: size,
            child: Center(child: SizedBox(
              width: size * 0.28,
              height: size * 0.28,
              child: const CircularProgressIndicator(strokeWidth: 2),
            )),
          );
        },
      ),
    );
  }
}

class CricketPlayerDetailPage extends StatefulWidget {
  const CricketPlayerDetailPage({super.key, required this.player, required this.apiKey});
  final Map<String, dynamic> player;
  final String apiKey;
  @override
  State<CricketPlayerDetailPage> createState() => _CricketPlayerDetailPageState();
}
class _CricketPlayerDetailPageState extends State<CricketPlayerDetailPage> {
  Map<String, dynamic>? _data;
  String? _error;
  bool _loading = true;
  @override
  void initState() { super.initState(); _load(); }
  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final result = await CricketCentreApi.get('players_info', widget.apiKey, params: {'id': (widget.player['id'] ?? '').toString()});
      final payload = result['data'];
      final normalized = payload is Map ? CricketCentreApi.record(payload) : payload is List ? {'records': CricketCentreApi.rows(payload)} : <String, dynamic>{};
      if (mounted) setState(() { _data = normalized; _loading = false; });
    } catch (e) { if (mounted) setState(() { _error = e.toString().replaceFirst('Exception: ', ''); _loading = false; }); }
  }
  @override
  Widget build(BuildContext context) {
    final details = <String, dynamic>{...widget.player, ...?_data};
    return Scaffold(appBar: AppBar(title: const Text('Player profile')), body: SelectionArea(child: ListView(padding: const EdgeInsets.all(16), children: [
      Center(child: CricketPlayerAvatar(imageUrl: details['playerImg'], size: 112)),
      const SizedBox(height: 12),
      Text(CricketCentreApi.playerName(details), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w600)),
      if (details['role'] != null) _detailRow('ROLE', details['role'].toString()),
      if (details['battingStyle'] != null) _detailRow('BATTING', details['battingStyle'].toString()),
      if (details['bowlingStyle'] != null) _detailRow('BOWLING', details['bowlingStyle'].toString()),
      if (details['dateOfBirth'] != null) _detailRow('BORN', details['dateOfBirth'].toString()),
      if (details['placeOfBirth'] != null) _detailRow('BIRTHPLACE', details['placeOfBirth'].toString()),
      Text((details['country'] ?? details['nationality'] ?? details['team'] ?? 'Country not supplied').toString(), style: const TextStyle(color: Colors.white60)),
      const SizedBox(height: 12),
      const Text('PLAYER DETAILS', style: TextStyle(fontSize: 12, letterSpacing: 1.1, fontWeight: FontWeight.w700)),
      Align(alignment: Alignment.centerLeft, child: TextButton.icon(onPressed: () => Clipboard.setData(ClipboardData(text: const JsonEncoder.withIndent('  ').convert(details))), icon: const Icon(Icons.copy), label: const Text('COPY PROFILE DATA'))),
      if (_loading) const LinearProgressIndicator(),
      if (_error != null) Text('Detailed profile unavailable: $_error', style: const TextStyle(color: Colors.orangeAccent)),
      const Divider(height: 24),
      if (details.length > 2) _JsonDataView(value: details),
      if (!_loading && (_data == null || _data!.isEmpty)) const Padding(padding: EdgeInsets.only(top: 12), child: Text('Only the basic player record was available. The provider may not include extended player statistics in this API plan.')),
      if (_error != null) TextButton.icon(onPressed: _load, icon: const Icon(Icons.refresh), label: const Text('RETRY PROFILE')),
    ])));
  }
}

class _JsonDataView extends StatelessWidget {
  const _JsonDataView({required this.value, this.depth = 0});
  final dynamic value;
  final int depth;
  @override
  Widget build(BuildContext context) {
    if (depth > 5) return const SizedBox.shrink();
    if (value == null) return const SelectableText('Not supplied');
    if (value is Map && value.isEmpty) return const SelectableText('No detail fields supplied.');
    if (value is Map) return Column(crossAxisAlignment: CrossAxisAlignment.start, children: value.entries.map((e) => Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(e.key.replaceAllMapped(RegExp(r'([A-Z])'), (match) => ' ${match.group(1)}'), style: const TextStyle(color: Colors.white54, fontSize: 12, fontWeight: FontWeight.w600)),
        _JsonDataView(value: e.value, depth: depth + 1),
      ]),
    )).toList());
    if (value is List) return Column(crossAxisAlignment: CrossAxisAlignment.start, children: value.take(40).map((e) => Padding(padding: const EdgeInsets.only(left: 8, bottom: 5), child: _JsonDataView(value: e, depth: depth + 1))).toList());
    return SelectableText(value.toString(), style: const TextStyle(fontSize: 14, height: 1.35));
  }
}

class ScoreAnalyticsPage extends StatefulWidget {
  const ScoreAnalyticsPage({super.key});
  @override
  State<ScoreAnalyticsPage> createState() => _ScoreAnalyticsPageState();
}

class _ShotRecord {
  const _ShotRecord(this.over, this.runs, this.zone, this.wicket);
  final int over, runs;
  final String zone;
  final bool wicket;
}

class _ScoreAnalyticsPageState extends State<ScoreAnalyticsPage> {
  static const zones = ['Cover', 'Straight', 'Midwicket', 'Square leg', 'Fine leg', 'Point', 'Third'];
  final List<_ShotRecord> _shots = [];
  int _over = 1, _runs = 1;
  String _zone = 'Cover';
  bool _wicket = false;

  @override
  Widget build(BuildContext context) {
    final perOver = <int, int>{};
    final wickets = <int>[];
    for (final shot in _shots) {
      perOver[shot.over] = (perOver[shot.over] ?? 0) + shot.runs;
      if (shot.wicket) wickets.add(_shots.indexOf(shot) + 1);
    }
    return Scaffold(appBar: AppBar(title: const Text('MATCH ANALYTICS')), body: ListView(padding: const EdgeInsets.all(16), children: [
      const Text('DELIVERY LOG', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      const Text('Enter a match delivery to build the wagon wheel, over-by-over scoring chart and fall-of-wickets timeline. This is a standalone analysis worksheet; it does not silently alter a scorer session.', style: TextStyle(color: Colors.white60, fontSize: 12)),
      const SizedBox(height: 12),
      DropdownButtonFormField<int>(initialValue: _over, decoration: const InputDecoration(labelText: 'Over'), items: List.generate(50, (i) => DropdownMenuItem(value: i + 1, child: Text('Over ${i + 1}'))), onChanged: (v) => setState(() => _over = v ?? 1)),
      DropdownButtonFormField<int>(initialValue: _runs, decoration: const InputDecoration(labelText: 'Runs from delivery'), items: [0,1,2,3,4,6].map((v) => DropdownMenuItem(value: v, child: Text('$v'))).toList(), onChanged: (v) => setState(() => _runs = v ?? 0)),
      DropdownButtonFormField<String>(initialValue: _zone, decoration: const InputDecoration(labelText: 'Shot direction'), items: zones.map((v) => DropdownMenuItem(value: v, child: Text(v))).toList(), onChanged: (v) => setState(() => _zone = v ?? 'Cover')),
      SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Wicket on this delivery'), value: _wicket, onChanged: (v) => setState(() => _wicket = v)),
      FilledButton(onPressed: () => setState(() { _shots.add(_ShotRecord(_over, _runs, _zone, _wicket)); _wicket = false; }), child: const Text('ADD DELIVERY')),
      const Divider(height: 28),
      const Text('WAGON WHEEL', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      SizedBox(height: 250, child: CustomPaint(painter: _WagonPainter(_shots.map((s) => zones.indexOf(s.zone)).toList(), _shots.map((s) => s.runs).toList()))),
      const Text('MANHATTAN / RUNS PER OVER', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      SizedBox(height: 170, child: CustomPaint(painter: _ManhattanPainter(perOver))),
      const Text('FALL OF WICKETS', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1)),
      if (wickets.isEmpty) const Text('No wickets recorded in this worksheet.'),
      ...wickets.asMap().entries.map((e) => ListTile(dense: true, title: Text('Wicket ${e.key + 1}'), subtitle: Text('Delivery record ${e.value}'))),
      TextButton.icon(onPressed: _shots.isEmpty ? null : () => setState(_shots.clear), icon: const Icon(Icons.delete_outline), label: const Text('CLEAR ANALYSIS')),
    ]));
  }
}

class _WagonPainter extends CustomPainter {
  _WagonPainter(this.zones, this.runs);
  final List<int> zones;
  final List<int> runs;
  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height * .52);
    final radius = size.shortestSide * .39;
    final line = Paint()..color = const Color(0xFF789184)..style = PaintingStyle.stroke..strokeWidth = 1;
    canvas.drawCircle(c, radius, line);
    canvas.drawCircle(c, radius * .55, line);
    canvas.drawLine(Offset(c.dx - radius, c.dy), Offset(c.dx + radius, c.dy), line);
    canvas.drawLine(Offset(c.dx, c.dy - radius), Offset(c.dx, c.dy + radius), line);
    final colors = [const Color(0xFF65B98B), const Color(0xFFD5B36A), const Color(0xFF7EA6D8)];
    for (var i = 0; i < zones.length; i++) {
      final angle = (zones[i] * 2 * 3.14159 / 7) - 1.5708;
      final end = Offset(c.dx + radius * (runs[i] == 6 ? 1 : runs[i] == 4 ? .82 : .45) * _cos(angle), c.dy + radius * (runs[i] == 6 ? 1 : runs[i] == 4 ? .82 : .45) * _sin(angle));
      canvas.drawLine(c, end, Paint()..color = colors[runs[i] == 6 ? 1 : runs[i] == 4 ? 0 : 2]..strokeWidth = runs[i] >= 4 ? 3 : 1.5);
    }
    final tp = TextPainter(text: const TextSpan(text: 'BATTER', style: TextStyle(color: Colors.white70, fontSize: 10)), textDirection: TextDirection.ltr)..layout();
    tp.paint(canvas, Offset(c.dx - tp.width / 2, c.dy - 8));
  }
  double _cos(double a) => math.cos(a);
  double _sin(double a) => math.sin(a);
  @override
  bool shouldRepaint(covariant _WagonPainter old) => true;
}

class _ManhattanPainter extends CustomPainter {
  _ManhattanPainter(this.data);
  final Map<int, int> data;
  @override
  void paint(Canvas canvas, Size size) {
    final maxRuns = (data.values.fold<int>(0, (a,b) => a > b ? a : b)).clamp(1, 30);
    final barWidth = data.isEmpty ? 0.0 : size.width / (data.length * 1.7);
    final paint = Paint()..color = const Color(0xFF65B98B);
    final text = TextPainter(textDirection: TextDirection.ltr);
    var index = 0;
    for (final entry in data.entries.toList()..sort((a,b) => a.key.compareTo(b.key))) {
      final h = (entry.value / maxRuns) * (size.height - 24);
      final x = index * barWidth * 1.7 + 8;
      canvas.drawRect(Rect.fromLTWH(x, size.height - h - 18, barWidth, h), paint);
      text.text = TextSpan(text: '${entry.key}', style: const TextStyle(color: Colors.white70, fontSize: 9));
      text.layout(); text.paint(canvas, Offset(x, size.height - 14));
      index++;
    }
  }
  @override
  bool shouldRepaint(covariant _ManhattanPainter old) => true;
}
