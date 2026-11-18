import 'dart:convert';

import 'package:document_request_app/api/api_client.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

void main() {
  test('a student request is saved and staff can move it', () async {
    final health = await _health();
    if (!health) {
      fail('Django is not running at http://127.0.0.1:8000. Start it before this test.');
    }

    final stamp = DateTime.now().millisecondsSinceEpoch;
    final student = ApiClient(baseUrl: 'http://127.0.0.1:8000');
    final registered = await student.register({
      'username': 'mobile$stamp',
      'password': 'Request-pass-123',
      'password_confirm': 'Request-pass-123',
      'first_name': 'Mobile',
      'last_name': 'Student',
      'email': '',
      'student_number': '2026-$stamp',
      'program': 'BS Information Technology',
      'year_level': '1st Year',
      'contact_number': '09170000000',
    });
    expect(registered.user.isStudent, isTrue);

    final signedIn = ApiClient(baseUrl: student.baseUrl, token: registered.token);
    final types = await signedIn.documentTypes();
    final coe = types.firstWhere((type) => type.code == 'COE');
    expect(coe.guidelines, isNotEmpty);

    final created = await signedIn.createRequest(
      documentTypeId: coe.id,
      copies: 1,
      purpose: 'Scholarship application from the mobile app.',
    );
    expect(created.requestNumber, matches(RegExp(r'^DR-\d{4}-\d{5}$')));
    expect(created.status, 'submitted');

    await signedIn.uploadAttachment(
      requestId: created.id,
      bytes: utf8.encode('%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'),
      filename: 'school-id.pdf',
    );

    final detail = await signedIn.requestDetail(created.id);
    expect(detail.attachments, isNotEmpty);
    expect(detail.attachments.first.originalName, 'school-id.pdf');

    final recordsLogin = await ApiClient(baseUrl: student.baseUrl).login('records', 'Request-pass-123');
    final records = ApiClient(baseUrl: student.baseUrl, token: recordsLogin.token);
    final assigned = await records.requests();
    expect(assigned.where((item) => item.id == created.id), isEmpty);

    final officeLogin = await ApiClient(baseUrl: student.baseUrl).login('office', 'Request-pass-123');
    final office = ApiClient(baseUrl: student.baseUrl, token: officeLogin.token);
    final moved = await office.changeStatus(requestId: created.id, status: 'under_verification');
    expect(moved.status, 'under_verification');

    final messages = await signedIn.notifications();
    expect(messages.any((item) => item.requestNumber == created.requestNumber), isTrue);
    final unread = messages.firstWhere((item) => item.requestNumber == created.requestNumber && !item.isRead);
    await signedIn.markRead(unread.id);

    final ana = await ApiClient(baseUrl: student.baseUrl).login('ana.cruz', 'Request-pass-123');
    final existing = await ApiClient(baseUrl: student.baseUrl, token: ana.token).requestDetail(2);
    expect(existing.requestNumber, 'DR-2026-00002');
    expect(existing.release?.instructions, 'Claim it at the records window.');
  });
}

Future<bool> _health() async {
  try {
    final response = await http
        .get(Uri.parse('http://127.0.0.1:8000/api/health/'))
        .timeout(const Duration(seconds: 3));
    return response.statusCode == 200;
  } catch (_) {
    return false;
  }
}
