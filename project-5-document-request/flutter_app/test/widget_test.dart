import 'dart:convert';

import 'package:document_request_app/api/api_exception.dart';
import 'package:document_request_app/main.dart';
import 'package:document_request_app/models.dart';
import 'package:document_request_app/screens/new_request_screen.dart';
import 'package:document_request_app/session.dart';
import 'package:document_request_app/storage/token_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  setUpAll(() {
    GoogleFonts.config.allowRuntimeFetching = false;
  });
  test('API errors become a readable message', () {
    expect(
      describeApiError({
        'password_confirm': ['Passwords do not match.'],
      }),
      'Passwords do not match.',
    );
    expect(describeApiError({'detail': 'Invalid username or password.'}), 'Invalid username or password.');
  });

  test('request detail keeps the release instructions', () {
    final detail = DocumentRequestDetail.fromJson({
      'id': 2,
      'request_number': 'DR-2026-00002',
      'document_type': 1,
      'document_type_code': 'COE',
      'document_type_name': 'Certificate of Enrollment',
      'copies': 1,
      'purpose': 'Scholarship',
      'status': 'released',
      'status_label': 'Released',
      'student_username': 'ana.cruz',
      'submitted_at': '2026-11-10T02:50:00+08:00',
      'updated_at': '2026-11-10T02:58:00+08:00',
      'rejection_reason': '',
      'assigned_to_username': 'records',
      'attachments': [],
      'events': [],
      'release': {
        'released_at': '2026-11-10T02:58:00+08:00',
        'recipient_name': 'Ana Cruz',
        'delivery_method': 'pickup',
        'delivery_method_label': 'Pickup at the records office',
        'instructions': 'Claim it at the records window.',
        'notes': '',
      },
    });

    expect(detail.requestNumber, 'DR-2026-00002');
    expect(detail.release?.instructions, 'Claim it at the records window.');
    expect(detail.release?.recipientName, 'Ana Cruz');
  });

  testWidgets('signed-out app shows the sign-in form', (tester) async {
    await tester.pumpWidget(DocumentRequestApp(storage: MemoryTokenStorage()));
    await tester.pump();

    expect(find.text('Sign in'), findsAtLeastNWidgets(1));
    expect(find.text('Username'), findsOneWidget);
    expect(find.text('Password'), findsOneWidget);
    expect(find.text('Project 5 mobile shell'), findsNothing);
  });

  testWidgets('a student with no requests sees an empty state', (tester) async {
    final storage = await _signedIn(role: 'student');
    await tester.pumpWidget(
      DocumentRequestApp(storage: storage, httpClient: _emptyApi()),
    );
    await _settle(tester);

    expect(find.text('My requests'), findsOneWidget);
    expect(find.text('You have not submitted a request yet.'), findsOneWidget);
    expect(find.text('New request'), findsAtLeastNWidgets(1));
  });

  testWidgets('records staff with nothing assigned see an empty state', (tester) async {
    final storage = await _signedIn(role: 'records_personnel');
    await tester.pumpWidget(
      DocumentRequestApp(storage: storage, httpClient: _emptyApi()),
    );
    await _settle(tester);

    expect(find.text('Assigned requests'), findsOneWidget);
    expect(find.text('No requests are assigned to you yet.'), findsOneWidget);
  });

  testWidgets('a failed load shows the server message and Retry', (tester) async {
    final storage = await _signedIn(role: 'student');
    final client = MockClient((request) async {
      return http.Response(jsonEncode({'detail': 'Server busy.'}), 500);
    });
    await tester.pumpWidget(DocumentRequestApp(storage: storage, httpClient: client));
    await _settle(tester);

    expect(find.text('Server busy.'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
  });

  testWidgets('submitting without a purpose stays on the form', (tester) async {
    final session = Session(storage: MemoryTokenStorage());
    await tester.pumpWidget(
      MaterialApp(
        home: NewRequestScreen(
          session: session,
          documentType: const DocumentType(
            id: 1,
            code: 'COE',
            name: 'Certificate of Enrollment',
            description: '',
            guidelines: 'Bring your school ID.',
            requirements: [],
          ),
        ),
      ),
    );

    expect(find.text('Bring your school ID.'), findsOneWidget);
    await tester.tap(find.text('Submit request'));
    await tester.pump();

    expect(find.text('Enter the purpose of the request.'), findsOneWidget);
  });
}

Future<MemoryTokenStorage> _signedIn({required String role}) async {
  final storage = MemoryTokenStorage();
  await storage.write('token', 'test-token');
  await storage.write('base_url', 'http://127.0.0.1:8000');
  await storage.write(
    'user',
    jsonEncode({
      'id': 1,
      'username': 'ana.cruz',
      'first_name': 'Ana',
      'last_name': 'Cruz',
      'role': role,
      'email': '',
      'student_profile': null,
    }),
  );
  return storage;
}

http.Client _emptyApi() {
  return MockClient((request) async {
    return http.Response(
      jsonEncode({'count': 0, 'next': null, 'previous': null, 'results': []}),
      200,
      headers: {'content-type': 'application/json'},
    );
  });
}

Future<void> _settle(WidgetTester tester) async {
  await tester.pump();
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 50));
}
