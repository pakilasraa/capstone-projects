import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Saves the sign-in token on the phone. Tests use [MemoryTokenStorage].
abstract class TokenStorage {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> delete(String key);
}

class MemoryTokenStorage implements TokenStorage {
  final Map<String, String> values = {};

  @override
  Future<String?> read(String key) async => values[key];

  @override
  Future<void> write(String key, String value) async {
    values[key] = value;
  }

  @override
  Future<void> delete(String key) async {
    values.remove(key);
  }
}

class SecureTokenStorage implements TokenStorage {
  const SecureTokenStorage();

  static const FlutterSecureStorage _box = FlutterSecureStorage();

  @override
  Future<String?> read(String key) => _box.read(key: key);

  @override
  Future<void> write(String key, String value) => _box.write(key: key, value: value);

  @override
  Future<void> delete(String key) => _box.delete(key: key);
}
