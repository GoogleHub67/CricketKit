import 'package:flutter_test/flutter_test.dart';
import 'package:cricketkit_hub/main.dart';

void main() {
  testWidgets('Hub presents its three main destinations', (tester) async {
    await tester.pumpWidget(const CricketKitHub());
    expect(find.text('LATEST HIGHLIGHTS'), findsOneWidget);
    expect(find.text('SCORING TOOLS'), findsOneWidget);
    expect(find.text('CRICKET GAMES'), findsOneWidget);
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

  test('match parser accepts an innings score object', () {
    final match = CricketMatch.fromJson({
      'name': 'India v Australia',
      'teams': ['India', 'Australia'],
      'status': 'India need 20 runs',
      'score': {'inning': 'India 1st Innings', 'r': 180, 'w': 4, 'o': 20},
    });
    expect(match.teams, ['India', 'Australia']);
    expect(match.scores.single, 'India 1st Innings: 180/4 (20)');
  });
}
