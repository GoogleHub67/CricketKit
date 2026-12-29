import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/widgets.dart' show Scrollable;
import 'package:cricketkit_hub/main.dart';
import 'package:cricketkit_hub/news.dart';

void main() {
  testWidgets('Hub presents its three main destinations', (tester) async {
    await tester.pumpWidget(const CricketKitHub());
    expect(find.text('LATEST HIGHLIGHTS'), findsOneWidget);
    expect(find.text('SCORING TOOLS'), findsOneWidget);
    expect(find.text('CRICKET GAMES'), findsOneWidget);
  });

  testWidgets('Scoring tools exposes the native mobile scorer', (tester) async {
    await tester.pumpWidget(const CricketKitHub());
    await tester.tap(find.text('SCORING TOOLS'));
    await tester.pumpAndSettle();
    expect(find.text('Mobile scorer'), findsOneWidget);
    await tester.tap(find.text('Mobile scorer'));
    await tester.pumpAndSettle();
    expect(find.text('MOBILE SCORER'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('RECORD WICKET'),
      300,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('RECORD WICKET'), findsOneWidget);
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
