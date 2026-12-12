import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:ojt_monitor/screens/login_screen.dart';
import 'package:ojt_monitor/state/app_state.dart';
import 'package:provider/provider.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  GoogleFonts.config.allowRuntimeFetching = false;

  for (final width in [320.0, 390.0]) {
    testWidgets('Login directs new users to their coordinator at width $width',
        (tester) async {
      tester.view.physicalSize = Size(width, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(
        ChangeNotifierProvider(
          create: (_) => AppState(),
          child: const MaterialApp(home: LoginScreen()),
        ),
      );
      await tester.pump();

      expect(find.text('OJT Monitor'), findsOneWidget);
      expect(find.text('Sign in'), findsWidgets);
      expect(find.text('Username'), findsOneWidget);
      expect(find.text('Password'), findsOneWidget);
      expect(tester.takeException(), isNull);
      expect(find.text('Need an account? Contact your internship coordinator.'),
          findsOneWidget);
      expect(find.text('New here? Create an account'), findsNothing);
    });
  }
}
