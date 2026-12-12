import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

import '../config.dart';

class ApiException implements Exception {
  final String message;
  final int? statusCode;

  ApiException(this.message, {this.statusCode});

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({http.Client? client, FlutterSecureStorage? storage})
      : _client = client ?? http.Client(),
        _storage = storage ?? const FlutterSecureStorage();

  final http.Client _client;
  final FlutterSecureStorage _storage;
  static const _tokenKey = 'access_token';
  static const _refreshKey = 'refresh_token';
  bool _refreshing = false;

  Future<String?> get accessToken => _storage.read(key: _tokenKey);

  Future<void> saveTokens(
      {required String access, required String refresh}) async {
    await _storage.write(key: _tokenKey, value: access);
    await _storage.write(key: _refreshKey, value: refresh);
  }

  Future<void> clearTokens() async {
    await _storage.delete(key: _tokenKey);
    await _storage.delete(key: _refreshKey);
  }

  Uri _uri(String path, [Map<String, String>? query]) {
    final normalized = path.startsWith('/') ? path.substring(1) : path;
    return Uri.parse('${AppConfig.resolvedApiBaseUrl}/$normalized')
        .replace(queryParameters: query);
  }

  Future<Map<String, String>> _headers(
      {bool auth = true, bool json = true}) async {
    final headers = <String, String>{
      // Free ngrok serves an interstitial HTML page unless this header is present.
      'ngrok-skip-browser-warning': 'true',
    };
    if (json) {
      headers['Content-Type'] = 'application/json';
      headers['Accept'] = 'application/json';
    }
    if (auth) {
      final token = await accessToken;
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  Future<bool> _tryRefresh() async {
    if (_refreshing) return false;
    final refresh = await _storage.read(key: _refreshKey);
    if (refresh == null || refresh.isEmpty) return false;
    _refreshing = true;
    try {
      final response = await _client.post(
        _uri('auth/refresh/'),
        headers: await _headers(auth: false),
        body: jsonEncode({'refresh': refresh}),
      );
      if (response.statusCode < 200 || response.statusCode >= 300) {
        await clearTokens();
        return false;
      }
      final raw = jsonDecode(response.body);
      if (raw is! Map || raw['access'] == null) {
        await clearTokens();
        return false;
      }
      await _storage.write(key: _tokenKey, value: raw['access'].toString());
      if (raw['refresh'] != null) {
        await _storage.write(
            key: _refreshKey, value: raw['refresh'].toString());
      }
      return true;
    } catch (_) {
      await clearTokens();
      return false;
    } finally {
      _refreshing = false;
    }
  }

  Future<http.Response> _send(
    Future<http.Response> Function() request, {
    bool auth = true,
  }) async {
    var response = await request();
    if (auth && response.statusCode == 401) {
      final refreshed = await _tryRefresh();
      if (refreshed) {
        response = await request();
      }
    }
    return response;
  }

  Future<dynamic> get(String path, {Map<String, String>? query}) async {
    final response = await _send(
      () async => _client.get(_uri(path, query), headers: await _headers()),
    );
    return _decode(response);
  }

  Future<dynamic> post(String path,
      {Map<String, dynamic>? body, bool auth = true}) async {
    final response = await _send(
      () async => _client.post(
        _uri(path),
        headers: await _headers(auth: auth),
        body: body == null ? null : jsonEncode(body),
      ),
      auth: auth,
    );
    return _decode(response);
  }

  Future<dynamic> patch(String path, {Map<String, dynamic>? body}) async {
    final response = await _send(
      () async => _client.patch(
        _uri(path),
        headers: await _headers(),
        body: body == null ? null : jsonEncode(body),
      ),
    );
    return _decode(response);
  }

  Future<dynamic> multipartPost(
    String path, {
    required Map<String, String> fields,
    String? fileField,
    String? filePath,
    String? fileName,
  }) async {
    Future<http.Response> sendOnce() async {
      final request = http.MultipartRequest('POST', _uri(path));
      request.headers.addAll(await _headers(json: false));
      request.fields.addAll(fields);
      if (fileField != null && filePath != null) {
        request.files.add(await http.MultipartFile.fromPath(
          fileField,
          filePath,
          filename: fileName,
        ));
      }
      final streamed = await request.send();
      return http.Response.fromStream(streamed);
    }

    final response = await _send(sendOnce);
    return _decode(response);
  }

  dynamic _decode(http.Response response) {
    final raw = response.body.isEmpty ? null : jsonDecode(response.body);
    if (response.statusCode >= 200 && response.statusCode < 300) {
      return raw;
    }
    String message = 'Request failed (${response.statusCode})';
    if (raw is Map) {
      if (raw['detail'] != null) {
        message = raw['detail'].toString();
      } else if (raw.isNotEmpty) {
        // DRF field errors look like {"username": ["already exists"]}.
        final entry = raw.entries.first;
        final value = entry.value;
        final text = value is List && value.isNotEmpty
            ? value.first.toString()
            : value.toString();
        message =
            entry.key == 'non_field_errors' ? text : '${entry.key}: $text';
      }
    }
    throw ApiException(message, statusCode: response.statusCode);
  }
}
