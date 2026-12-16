import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'api/api_client.dart';
import 'models.dart';
import 'storage/token_storage.dart';

/// The deployed Django server on Vercel.
const productionBaseUrl = 'https://project-5-document-request.vercel.app';

/// Where the app looks for Django before the person changes the address.
///
/// Defaults to the deployed server. Pass --dart-define=API_BASE_URL=... to
/// point a build somewhere else, for example http://10.0.2.2:8000 for a
/// local server from an Android emulator.
const _apiBaseUrlOverride = String.fromEnvironment('API_BASE_URL');

String get defaultBaseUrl {
  if (_apiBaseUrlOverride.trim().isNotEmpty) {
    return normalizeBaseUrl(_apiBaseUrlOverride);
  }
  return productionBaseUrl;
}

String normalizeBaseUrl(String value) {
  var text = value.trim();
  if (text.isEmpty) {
    return defaultBaseUrl;
  }
  if (!text.startsWith('http://') && !text.startsWith('https://')) {
    text = 'http://$text';
  }
  while (text.endsWith('/')) {
    text = text.substring(0, text.length - 1);
  }
  return text;
}

String resolveRestoredBaseUrl({
  required String? savedBaseUrl,
  String? configuredBaseUrl,
}) {
  final configured = configuredBaseUrl ?? _apiBaseUrlOverride;
  final saved = savedBaseUrl?.trim() ?? '';
  if (saved.isEmpty) {
    return configured.trim().isNotEmpty
        ? normalizeBaseUrl(configured)
        : productionBaseUrl;
  }

  final normalizedSaved = normalizeBaseUrl(saved);
  if (!_isLegacyNgrokUrl(normalizedSaved)) {
    return normalizedSaved;
  }

  // Migrate only known ngrok tunnel hosts. Explicit build configuration wins;
  // otherwise use Vercel. The stored token and user are independent of the URL.
  return configured.trim().isNotEmpty
      ? normalizeBaseUrl(configured)
      : productionBaseUrl;
}

bool _isLegacyNgrokUrl(String value) {
  final host = Uri.tryParse(value)?.host.toLowerCase() ?? '';
  return const [
    '.ngrok.io',
    '.ngrok-free.app',
    '.ngrok.app',
    '.ngrok.dev',
  ].any(host.endsWith);
}

/// Signed-in user and the API address, kept on the phone between launches.
class Session extends ChangeNotifier {
  Session({required this.storage, this.httpClient});

  final TokenStorage storage;
  final http.Client? httpClient;

  String baseUrl = defaultBaseUrl;
  String? token;
  AppUser? user;
  bool ready = false;

  ApiClient client() {
    return ApiClient(baseUrl: baseUrl, token: token, httpClient: httpClient);
  }

  Future<void> restore() async {
    final savedBaseUrl = await storage.read('base_url');
    baseUrl = resolveRestoredBaseUrl(savedBaseUrl: savedBaseUrl);
    if (savedBaseUrl != baseUrl) {
      await storage.write('base_url', baseUrl);
    }
    token = await storage.read('token');
    final rawUser = await storage.read('user');
    if (token != null && token!.isNotEmpty && rawUser != null) {
      user = AppUser.fromJson(jsonDecode(rawUser) as Map<String, dynamic>);
    }
    ready = true;
    notifyListeners();
  }

  Future<void> signIn({
    required String server,
    required String username,
    required String password,
  }) async {
    final normalized = normalizeBaseUrl(server);
    final result = await ApiClient(baseUrl: normalized, httpClient: httpClient).login(username, password);
    await _keep(normalized, result);
  }

  Future<void> register({
    required String server,
    required Map<String, String> fields,
  }) async {
    final normalized = normalizeBaseUrl(server);
    final result = await ApiClient(baseUrl: normalized, httpClient: httpClient).register(fields);
    await _keep(normalized, result);
  }

  Future<void> signOut() async {
    final current = token;
    if (current != null && current.isNotEmpty) {
      try {
        await client().logout();
      } catch (_) {
        // The local token is still removed so the phone shows the sign-in screen.
      }
    }
    token = null;
    user = null;
    await storage.delete('token');
    await storage.delete('user');
    notifyListeners();
  }

  Future<void> refreshUser() async {
    final updated = await client().me();
    await _storeUser(updated);
  }

  Future<void> updateProfilePhoto({
    required List<int> bytes,
    required String filename,
  }) async {
    final updated = await client().uploadProfilePhoto(bytes: bytes, filename: filename);
    await _storeUser(updated);
  }

  Future<void> removeProfilePhoto() async {
    final updated = await client().removeProfilePhoto();
    await _storeUser(updated);
  }

  Future<void> _keep(String server, AuthResult result) async {
    baseUrl = server;
    token = result.token;
    user = result.user;
    await storage.write('base_url', server);
    await storage.write('token', result.token);
    await storage.write('user', jsonEncode(result.user.toJson()));
    ready = true;
    notifyListeners();
  }

  Future<void> _storeUser(AppUser updated) async {
    user = updated;
    await storage.write('user', jsonEncode(updated.toJson()));
    notifyListeners();
  }
}
