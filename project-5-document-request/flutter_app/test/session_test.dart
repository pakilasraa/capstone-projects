import 'dart:convert';

import 'package:document_request_app/session.dart';
import 'package:document_request_app/storage/token_storage.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('restore migrates a saved ngrok URL and keeps the session', () async {
    final storage = MemoryTokenStorage();
    await storage.write('base_url', 'https://old-tunnel.ngrok-free.app/');
    await storage.write('token', 'saved-token');
    await storage.write(
      'user',
      jsonEncode({
        'id': 7,
        'username': 'student',
        'first_name': 'Ari',
        'last_name': 'Santos',
        'role': 'student',
        'email': '',
        'student_profile': null,
      }),
    );
    final session = Session(storage: storage);

    await session.restore();

    expect(session.baseUrl, productionBaseUrl);
    expect(await storage.read('base_url'), productionBaseUrl);
    expect(session.token, 'saved-token');
    expect(session.user?.username, 'student');
    expect(session.ready, isTrue);
  });

  test('restore leaves a manually saved non-ngrok server unchanged', () async {
    final storage = MemoryTokenStorage();
    await storage.write('base_url', 'https://api.example.test/');
    final session = Session(storage: storage);

    await session.restore();

    expect(session.baseUrl, 'https://api.example.test');
    expect(await storage.read('base_url'), 'https://api.example.test');
  });

  test('saved ngrok URL migrates to explicit API_BASE_URL when provided', () {
    expect(
      resolveRestoredBaseUrl(
        savedBaseUrl: 'https://old-tunnel.ngrok.io',
        configuredBaseUrl: 'https://preview.example.test/',
      ),
      'https://preview.example.test',
    );
  });

  test('explicit API_BASE_URL is used when no server was saved', () {
    expect(
      resolveRestoredBaseUrl(
        savedBaseUrl: null,
        configuredBaseUrl: 'https://preview.example.test/',
      ),
      'https://preview.example.test',
    );
  });
}
