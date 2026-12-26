import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:sanaa_student_housing/data/providers/app_state_provider.dart';
import 'package:sanaa_student_housing/main.dart';

void main() {
  testWidgets('Student Housing App basic smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => AppStateProvider(),
        child: const SanaaStudentHousingApp(),
      ),
    );
    expect(find.byType(SanaaStudentHousingApp), findsOneWidget);

    // Let the splash screen timer finish and transition to login
    await tester.pumpAndSettle(const Duration(seconds: 4));
  });
}
