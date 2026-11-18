/// A problem reported by the API, or a failure to reach it.
class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

/// Turns a Django REST error body into one readable sentence.
String describeApiError(Object? body) {
  if (body == null) {
    return 'The server did not explain the problem.';
  }
  if (body is String) {
    final text = body.trim();
    return text.isEmpty ? 'The server did not explain the problem.' : text;
  }
  if (body is List) {
    return body.map(describeApiError).where((part) => part.isNotEmpty).join('\n');
  }
  if (body is Map) {
    final parts = <String>[];
    body.forEach((key, value) {
      final text = describeApiError(value);
      if (text.isEmpty) {
        return;
      }
      if (key == 'detail' || key == 'non_field_errors') {
        parts.add(text);
      } else {
        parts.add(text);
      }
    });
    if (parts.isEmpty) {
      return 'The server rejected the request.';
    }
    return parts.join('\n');
  }
  return body.toString();
}
