import 'package:flutter/foundation.dart';

class AppConfig {
  /// Override with `--dart-define=API_BASE_URL=...`
  /// - Chrome / desktop: http://127.0.0.1:8000/api
  /// - Android emulator: http://10.0.2.2:8000/api
  /// - Physical phone: http://<PC-LAN-IP>:8000/api
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );

  static String get resolvedApiBaseUrl {
    if (apiBaseUrl.isNotEmpty) return apiBaseUrl;
    if (kIsWeb) return 'http://127.0.0.1:8000/api';
    return 'http://10.0.2.2:8000/api';
  }
}
