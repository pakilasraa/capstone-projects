import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:ojt_monitor/models/user.dart';
import 'package:ojt_monitor/screens/home_shell.dart';
import 'package:ojt_monitor/services/api_client.dart';
import 'package:ojt_monitor/services/ojt_service.dart';
import 'package:ojt_monitor/state/app_state.dart';
import 'package:provider/provider.dart';

/// Serves fixed responses so layout can be tested at many sizes.
class _FakeOjt extends OjtService {
  _FakeOjt({this.withPlacement = true, this.clockedIn = false})
      : super(ApiClient());

  final bool withPlacement;
  final bool clockedIn;

  @override
  Future<Map<String, dynamic>> dashboard() async => {
        'placements': withPlacement ? 1 : 0,
        'active_placements': withPlacement ? 1 : 0,
        'pending_attendance': 3,
        'pending_accomplishments': 1,
        'approved_hours': '17.50',
        'unread_notifications': 2,
      };

  @override
  Future<List<dynamic>> progress() async => withPlacement
      ? [
          {
            'placement_id': 7,
            'intern': 'Ana Dela Cruz',
            'organization': 'Acme Digital Solutions International',
            'required_hours': '486.00',
            'validated_hours': '17.50',
            'remaining_hours': '468.50',
            'progress_percent': 3.6,
            'status': 'active',
          }
        ]
      : [];

  @override
  Future<List<dynamic>> placements() async => withPlacement
      ? [
          {'id': 7, 'position_title': 'Junior Mobile Developer Intern'}
        ]
      : [];

  @override
  Future<List<dynamic>> attendance({String? status}) async => clockedIn
      ? [
          {
            'id': 1,
            'time_in': '2026-11-25T08:05:00+08:00',
            'time_out': null,
          }
        ]
      : [];

  @override
  Future<List<dynamic>> accomplishments({String? status}) async => [];

  @override
  Future<List<dynamic>> notifications() async => [];
}

class _FakeState extends ChangeNotifier implements AppState {
  _FakeState(this._ojt);

  final _FakeOjt _ojt;

  @override
  AppUser? get user => AppUser(
        id: 1,
        username: 'intern',
        email: 'intern@student.edu',
        firstName: 'Ana',
        lastName: 'Dela Cruz',
        fullName: 'Ana Dela Cruz',
        role: 'intern',
        phone: '',
        studentId: '',
        course: '',
        yearLevel: '',
      );

  @override
  OjtService get ojt => _ojt;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Future<void> _pump(
  WidgetTester tester, {
  required Size size,
  double textScale = 1,
  bool withPlacement = true,
  bool clockedIn = false,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);

  await tester.pumpWidget(
    ChangeNotifierProvider<AppState>(
      create: (_) => _FakeState(
        _FakeOjt(withPlacement: withPlacement, clockedIn: clockedIn),
      ),
      child: MaterialApp(
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(context).copyWith(
            textScaler: TextScaler.linear(textScale),
          ),
          child: child!,
        ),
        home: const HomeShell(),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  GoogleFonts.config.allowRuntimeFetching = false;

  const sizes = <String, Size>{
    'small phone 320x568': Size(320, 568),
    'phone 360x640': Size(360, 640),
    'phone 390x844': Size(390, 844),
    'large phone 412x915': Size(412, 915),
    'tablet 768x1024': Size(768, 1024),
  };

  for (final entry in sizes.entries) {
    testWidgets('dashboard renders without overflow on ${entry.key}',
        (tester) async {
      await _pump(tester, size: entry.value);

      expect(tester.takeException(), isNull);
      expect(find.text('Welcome, Ana'), findsOneWidget);
      expect(find.text('Acme Digital Solutions International'), findsOneWidget);
      expect(find.text('Junior Mobile Developer Intern'), findsOneWidget);
      expect(find.text('Approved hours'), findsOneWidget);
      expect(find.text('Active placements'), findsOneWidget);
      expect(find.text('Pending attendance'), findsOneWidget);
      expect(find.text('Pending reports'), findsOneWidget);
      // Approved hours card and the Completed metric show the same total.
      expect(find.text('17.5'), findsNWidgets(2));
      expect(find.text('Internship progress'), findsOneWidget);
      expect(find.text('3.6%'), findsOneWidget);
      expect(find.text('486'), findsOneWidget);
      expect(find.text('468.5'), findsOneWidget);
      // Short screens scroll naturally to the quick actions.
      await tester.scrollUntilVisible(find.text('Time in'), 100);
      expect(tester.takeException(), isNull);
      expect(find.text('Time in'), findsOneWidget);
      expect(find.text('Daily report'), findsOneWidget);
    });
  }

  testWidgets('stat cards in a row share one height', (tester) async {
    await _pump(tester, size: const Size(360, 640));
    final a = tester.getSize(find
        .ancestor(
          of: find.text('Approved hours'),
          matching: find.byType(Container),
        )
        .first);
    final b = tester.getSize(find
        .ancestor(
          of: find.text('Active placements'),
          matching: find.byType(Container),
        )
        .first);
    expect(a.height, b.height);
    // Compact: far below the old 1.28 aspect-ratio tiles (~124px at this width).
    expect(a.height, lessThan(90));
  });

  for (final scale in [1.3, 1.6]) {
    testWidgets('dashboard survives text scale $scale on a small phone',
        (tester) async {
      await _pump(tester, size: const Size(320, 568), textScale: scale);
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('shows Time out when an attendance record is open',
      (tester) async {
    await _pump(tester, size: const Size(360, 640), clockedIn: true);
    expect(tester.takeException(), isNull);
    expect(find.text('Time out'), findsOneWidget);
    expect(find.text('Time in'), findsNothing);
  });

  testWidgets('without a placement the progress section is hidden',
      (tester) async {
    await _pump(tester, size: const Size(360, 640), withPlacement: false);
    expect(tester.takeException(), isNull);
    expect(find.text('Internship progress'), findsNothing);
    expect(find.text('No placement assigned yet'), findsOneWidget);
  });

  testWidgets('quick actions switch to the existing screens', (tester) async {
    await _pump(tester, size: const Size(390, 844));

    await tester.tap(find.text('Daily report'));
    await tester.pumpAndSettle();
    expect(find.text('Daily reports'), findsOneWidget);

    await tester.tap(find.text('Home'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Progress').first);
    await tester.pumpAndSettle();
    expect(find.text('Validated hours & progress'), findsOneWidget);
  });
}
