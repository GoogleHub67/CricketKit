import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter/material.dart' show MaterialApp;
import 'package:flutter/widgets.dart' show ListView, Scrollable;
import 'package:cricketkit_hub/main.dart';
import 'package:cricketkit_hub/news.dart';
import 'package:cricketkit_hub/local_match_game.dart';
import 'package:cricketkit_hub/cricket_toolkit.dart';
import 'package:cricketkit_hub/cricket_centre.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  SharedPreferences.setMockInitialValues({});
  testWidgets('Hub presents its three main destinations', (tester) async {
    await tester.pumpWidget(const CricketKitHub());
    expect(find.text('Latest highlights'), findsOneWidget);
    expect(find.text('Scoring tools'), findsOneWidget);
    expect(find.text('Cricket arcade'), findsOneWidget);
    expect(find.text('Local match'), findsOneWidget);
  });

  testWidgets('Scoring tools exposes the native mobile scorer', (tester) async {
    await tester.pumpWidget(const CricketKitHub());
    await tester.tap(find.text('Scoring tools'));
    await tester.pumpAndSettle();
    expect(find.text('Mobile scorer'), findsOneWidget);
    await tester.tap(find.text('Mobile scorer'));
    await tester.pumpAndSettle();
    expect(find.text('MOBILE SCORER'), findsOneWidget);
    await tester.drag(find.byType(ListView), const Offset(0, -700));
    await tester.pumpAndSettle();
    expect(find.text('RECORD WICKET'), findsOneWidget);
  });

  testWidgets('local match can be configured and played without network access', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: LocalMatchGamePage()));
    expect(find.text('LOCAL MATCH SETUP'), findsOneWidget);
    await tester.tap(find.text('START LOCAL MATCH'));
    await tester.pumpAndSettle();
    expect(find.text('LOCAL MATCH'), findsOneWidget);
    expect(find.text('CHOOSE YOUR SHOT'), findsOneWidget);
    await tester.tap(find.text('DEFEND'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('BALL-BY-BALL'),
      280,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('BALL-BY-BALL'), findsOneWidget);
  });


  testWidgets('Cricket Toolkit exposes calculators quiz and followed teams', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: CricketToolkitPage()));
    expect(find.text('Cricket toolkit'), findsOneWidget);
    expect(find.text('RUN RATE'), findsOneWidget);
    await tester.tap(find.text('Quiz'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    final quizHeading = find.textContaining('CRICKET KNOWLEDGE');
    expect(quizHeading, findsOneWidget);
    expect(find.text('NEXT RANDOM QUESTION'), findsOneWidget);
    await tester.tap(find.text('SKIP QUESTION'));
    await tester.pump(const Duration(milliseconds: 100));
    expect(quizHeading, findsOneWidget);
    expect(find.text('SKIP QUESTION'), findsOneWidget);
    await tester.tap(find.text('Dashboard'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 350));
    expect(find.text('FOLLOWED TEAMS'), findsOneWidget);
  });


  testWidgets('Match analytics worksheet exposes its visualisations', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: ScoreAnalyticsPage()));
    expect(find.text('MATCH ANALYTICS'), findsOneWidget);
    expect(find.text('WAGON WHEEL'), findsOneWidget);
    await tester.tap(find.text('ADD DELIVERY'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    final scrollable = find.byType(Scrollable).first;
    await tester.scrollUntilVisible(find.text('CLEAR ANALYSIS'), 240, scrollable: scrollable);
    expect(find.text('CLEAR ANALYSIS'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('MANHATTAN / RUNS PER OVER'), 240, scrollable: scrollable);
    expect(find.text('MANHATTAN / RUNS PER OVER'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('FALL OF WICKETS'), 240, scrollable: scrollable);
    expect(find.text('FALL OF WICKETS'), findsOneWidget);
  });

  testWidgets('Cricket Toolkit chase calculator uses an explicit current score and legal balls', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: CricketToolkitPage()));
    await tester.pump();
    expect(find.textContaining('12.20 runs per over'), findsOneWidget);
    expect(find.textContaining('61 needed from 30 balls'), findsOneWidget);
  });

  test('Cricket Centre normalizes team names from list and string responses', () {
    expect(CricketCentreApi.teamNames(['India', 'Australia']), ['India', 'Australia']);
    expect(CricketCentreApi.teamNames('India vs Australia'), ['India', 'Australia']);
    expect(CricketCentreApi.teamNames('India, Australia'), ['India', 'Australia']);
    expect(CricketCentreApi.displayTeams(null), isEmpty);
  });

  test('Cricket Centre unwraps nested records and classifies competition categories', () {
    expect(CricketCentreApi.record({'data': {'player': {'name': 'Subham Sarkar'}}})['name'], 'Subham Sarkar');
    expect(CricketCentreApi.matchesCategory({'name': 'India Women U19'}, 'Under-age'), isTrue);
    expect(CricketCentreApi.matchesCategory({'name': 'India Women'}, 'Women'), isTrue);
    expect(CricketCentreApi.matchesCategory({'name': 'India Men'}, 'Men'), isTrue);
    expect(CricketCountryOptions.names, containsAll(['Brunei', 'Cuba', 'Morocco', 'Russia', 'Tonga']));
    expect(CricketCountryOptions.flag('Australia'), '🇦🇺');
    expect(CricketCentrePage.sectionVersion, '05');
  });

  test('player parser unwraps nested API payloads and ignores nameless records', () {
    final players = CricketCentreApi.playerRows({
      'players': [
        {'id': 'p1', 'name': 'Subham Sarkar', 'country': 'India'},
        {'id': 'p2', 'player': {'name': 'Gokul', 'country': 'India'}},
        {'id': 'p3', 'country': 'India'},
      ],
    });
    expect(players, hasLength(2));
    expect(CricketCentreApi.playerName(players.first), 'Subham Sarkar');
    expect(CricketCentreApi.playerName(players.last), 'Gokul');
  });

  test('country parser keeps provider country identity', () {
    final country = CricketCountry.fromJson({
      'id': 'in',
      'name': 'India',
      'genericFlag': 'https://example.test/india.svg',
    });
    expect(country.id, 'in');
    expect(country.name, 'India');
    expect(country.flag, 'https://example.test/india.svg');
  });

  test('match parser accepts an innings score object and cache round-trips', () {
    final match = CricketMatch.fromJson({
      'id': 'match-1',
      'name': 'India v Australia',
      'teams': ['India', 'Australia'],
      'status': 'India need 20 runs',
      'score': {'inning': 'India 1st Innings', 'r': 180, 'w': 4, 'o': 20},
    });
    expect(match.id, 'match-1');
    expect(match.teams, ['India', 'Australia']);
    expect(match.scores.single, 'India 1st Innings: 180/4 (20)');
    final restored = CricketMatch.fromJson(match.toJson());
    expect(restored.scores, match.scores);
  });

  test('editorial RSS parser extracts headline, summary, date and article URL', () {
    const xml = '''
      <rss version="2.0"><channel><item>
        <title>India win series</title>
        <link>https://www.espncricinfo.com/story/example</link>
        <description><![CDATA[India completed a series win.]]></description>
        <pubDate>Mon, 28 Dec 2026 10:00:00 GMT</pubDate>
      </item></channel></rss>
    ''';
    final articles = CricketNewsApi.parseFeed(xml);
    expect(articles, hasLength(1));
    expect(articles.single.title, 'India win series');
    expect(articles.single.summary, 'India completed a series win.');
    expect(articles.single.url, 'https://www.espncricinfo.com/story/example');
  });
}
