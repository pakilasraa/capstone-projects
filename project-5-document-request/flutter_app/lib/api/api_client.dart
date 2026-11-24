import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models.dart';
import 'api_exception.dart';

class AuthResult {
  const AuthResult({required this.token, required this.user});

  final String token;
  final AppUser user;
}

/// Calls the Django API. Pass a token after sign-in.
class ApiClient {
  ApiClient({
    required this.baseUrl,
    this.token,
    http.Client? httpClient,
  }) : _http = httpClient ?? http.Client();

  final String baseUrl;
  final String? token;
  final http.Client _http;

  Map<String, String> get _headers => {
        'Accept': 'application/json',
        if (token != null && token!.isNotEmpty) 'Authorization': 'Token $token',
      };

  Uri _uri(String path, [Map<String, String>? query]) {
    final root = baseUrl.endsWith('/') ? baseUrl.substring(0, baseUrl.length - 1) : baseUrl;
    return Uri.parse('$root$path').replace(queryParameters: query);
  }

  Future<AuthResult> login(String username, String password) async {
    final body = await _send(
      () => _http.post(
        _uri('/api/auth/login/'),
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode({'username': username.trim(), 'password': password}),
      ),
    );
    return _auth(body);
  }

  Future<AuthResult> register(Map<String, String> fields) async {
    final body = await _send(
      () => _http.post(
        _uri('/api/auth/register/'),
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode(fields),
      ),
    );
    return _auth(body);
  }

  Future<void> logout() async {
    await _send(() => _http.post(_uri('/api/auth/logout/'), headers: _headers));
  }

  Future<AppUser> me() async {
    final body = await _send(() => _http.get(_uri('/api/auth/me/'), headers: _headers));
    return AppUser.fromJson(_asMap(body));
  }

  Future<AppUser> uploadProfilePhoto({
    required List<int> bytes,
    required String filename,
  }) async {
    final request = http.MultipartRequest('POST', _uri('/api/auth/me/'));
    request.headers.addAll(_headers);
    request.files.add(http.MultipartFile.fromBytes('photo', bytes, filename: filename));
    final body = await _send(() async {
      final streamed = await _http.send(request);
      return http.Response.fromStream(streamed);
    });
    return AppUser.fromJson(_asMap(body));
  }

  Future<AppUser> removeProfilePhoto() async {
    final body = await _send(() => _http.delete(_uri('/api/auth/me/'), headers: _headers));
    return AppUser.fromJson(_asMap(body));
  }

  Future<List<DocumentType>> documentTypes() async {
    final rows = await _getAll('/api/catalog/document-types/');
    return rows.map(DocumentType.fromJson).toList();
  }

  Future<List<RequestSummary>> requests() async {
    final rows = await _getAll('/api/requests/');
    return rows.map(RequestSummary.fromJson).toList();
  }

  Future<DocumentRequestDetail> requestDetail(int id) async {
    final body = await _send(() => _http.get(_uri('/api/requests/$id/'), headers: _headers));
    return DocumentRequestDetail.fromJson(_asMap(body));
  }

  Future<DocumentRequestDetail> createRequest({
    required int documentTypeId,
    required int copies,
    required String purpose,
  }) async {
    final body = await _send(
      () => _http.post(
        _uri('/api/requests/'),
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode({
          'document_type': documentTypeId,
          'copies': copies,
          'purpose': purpose,
        }),
      ),
    );
    return DocumentRequestDetail.fromJson(_asMap(body));
  }

  Future<void> uploadAttachment({
    required int requestId,
    required List<int> bytes,
    required String filename,
    int? requirementId,
  }) async {
    final request = http.MultipartRequest('POST', _uri('/api/requests/$requestId/attachments/'));
    request.headers.addAll(_headers);
    request.files.add(http.MultipartFile.fromBytes('file', bytes, filename: filename));
    if (requirementId != null) {
      request.fields['requirement'] = '$requirementId';
    }
    await _send(() async {
      final streamed = await _http.send(request);
      return http.Response.fromStream(streamed);
    });
  }

  Future<void> replaceAttachment({
    required int requestId,
    required int attachmentId,
    required List<int> bytes,
    required String filename,
  }) async {
    final request = http.MultipartRequest(
      'POST',
      _uri('/api/requests/$requestId/attachments/$attachmentId/replace/'),
    );
    request.headers.addAll(_headers);
    request.files.add(http.MultipartFile.fromBytes('file', bytes, filename: filename));
    await _send(() async {
      final streamed = await _http.send(request);
      return http.Response.fromStream(streamed);
    });
  }

  Future<void> removeAttachment({
    required int requestId,
    required int attachmentId,
  }) async {
    await _send(
      () => _http.post(
        _uri('/api/requests/$requestId/attachments/$attachmentId/remove/'),
        headers: _headers,
      ),
    );
  }

  Future<DocumentRequestDetail> changeStatus({
    required int requestId,
    required String status,
    String notes = '',
  }) async {
    final body = await _send(
      () => _http.post(
        _uri('/api/requests/$requestId/status/'),
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode({'status': status, 'notes': notes}),
      ),
    );
    return DocumentRequestDetail.fromJson(_asMap(body));
  }

  Future<List<StaffMember>> staffMembers() async {
    final body = await _send(() => _http.get(_uri('/api/auth/staff/'), headers: _headers));
    if (body is! List) {
      throw ApiException('Unexpected staff list response.');
    }
    return body
        .whereType<Map>()
        .map((row) => StaffMember.fromJson(Map<String, dynamic>.from(row)))
        .toList();
  }

  Future<DocumentRequestDetail> assignRequest({
    required int requestId,
    required int assigneeId,
  }) async {
    final body = await _send(
      () => _http.post(
        _uri('/api/requests/$requestId/assign/'),
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode({'assignee': assigneeId}),
      ),
    );
    return DocumentRequestDetail.fromJson(_asMap(body));
  }

  Future<DocumentRequestDetail> releaseRequest({
    required int requestId,
    required String recipientName,
    required String deliveryMethod,
    String instructions = '',
  }) async {
    final body = await _send(
      () => _http.post(
        _uri('/api/requests/$requestId/release/'),
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode({
          'recipient_name': recipientName,
          'delivery_method': deliveryMethod,
          'instructions': instructions,
        }),
      ),
    );
    return DocumentRequestDetail.fromJson(_asMap(body));
  }

  Future<List<AppNotification>> notifications() async {
    final rows = await _getAll('/api/notifications/');
    return rows.map(AppNotification.fromJson).toList();
  }

  Future<int> unreadCount() async {
    final body = await _send(
      () => _http.get(_uri('/api/notifications/', {'is_read': 'false', 'page': '1'}), headers: _headers),
    );
    final map = _asMap(body);
    return map['count'] as int? ?? 0;
  }

  Future<void> markRead(int notificationId) async {
    await _send(
      () => _http.post(_uri('/api/notifications/$notificationId/read/'), headers: _headers),
    );
  }

  Future<void> markAllRead() async {
    await _send(
      () => _http.post(_uri('/api/notifications/read-all/'), headers: _headers),
    );
  }

  AuthResult _auth(Object? body) {
    final map = _asMap(body);
    final user = map['user'];
    if (user is! Map<String, dynamic> || map['token'] is! String) {
      throw ApiException('The server did not return a sign-in token.');
    }
    return AuthResult(token: map['token'] as String, user: AppUser.fromJson(user));
  }

  Future<List<Map<String, dynamic>>> _getAll(String path) async {
    final collected = <Map<String, dynamic>>[];
    var page = 1;
    while (page < 50) {
      final body = await _send(
        () => _http.get(_uri(path, {'page': '$page'}), headers: _headers),
      );
      if (body is List) {
        return body.whereType<Map<String, dynamic>>().toList();
      }
      final map = _asMap(body);
      final results = map['results'];
      if (results is! List) {
        throw ApiException('Unexpected response from $path.');
      }
      collected.addAll(results.whereType<Map<String, dynamic>>());
      if (map['next'] == null) {
        return collected;
      }
      page += 1;
    }
    return collected;
  }

  Future<Object?> _send(Future<http.Response> Function() call) async {
    http.Response response;
    try {
      response = await call().timeout(const Duration(seconds: 20));
    } on TimeoutException {
      throw ApiException('The server at $baseUrl took too long to answer.');
    } on http.ClientException catch (error) {
      throw ApiException('Cannot reach the server at $baseUrl. ${error.message}');
    } on Exception catch (error) {
      throw ApiException('Cannot reach the server at $baseUrl. $error');
    }
    if (response.statusCode == 204 || response.body.isEmpty) {
      if (response.statusCode >= 400) {
        throw ApiException('The server returned ${response.statusCode}.', statusCode: response.statusCode);
      }
      return <String, dynamic>{};
    }
    Object? decoded;
    try {
      decoded = jsonDecode(response.body);
    } catch (_) {
      if (response.statusCode >= 400) {
        throw ApiException(
          'The server returned ${response.statusCode}.',
          statusCode: response.statusCode,
        );
      }
      throw ApiException('The server sent a response that was not JSON.');
    }
    if (response.statusCode >= 400) {
      throw ApiException(describeApiError(decoded), statusCode: response.statusCode);
    }
    return decoded;
  }

  Map<String, dynamic> _asMap(Object? body) {
    if (body is Map<String, dynamic>) {
      return body;
    }
    if (body is Map) {
      return body.map((key, value) => MapEntry(key.toString(), value));
    }
    throw ApiException('The server sent an unexpected response.');
  }
}
