import 'package:flutter_test/flutter_test.dart';
import 'package:cricketkit_hub/main.dart';

void main() {
  testWidgets('Hub presents its three main destinations', (tester) async {
    await tester.pumpWidget(const CricketKitHub());
    expect(find.text('LATEST HIGHLIGHTS'), findsOneWidget);
    expect(find.text('SCORING TOOLS'), findsOneWidget);
    expect(find.text('CRICKET GAMES'), findsOneWidget);
  });
}
