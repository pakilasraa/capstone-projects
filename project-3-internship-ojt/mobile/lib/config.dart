class AppConfig {
  /// The deployed backend on Vercel.
  static const String defaultApiBaseUrl =
      'https://project-3-internship-ojt.vercel.app/api';

  /// Override with `--dart-define=API_BASE_URL=...` to use a local server:
  /// - Chrome / desktop: http://127.0.0.1:8000/api
  /// - Android emulator: http://10.0.2.2:8000/api
  /// - Physical phone: http://<PC-LAN-IP>:8000/api
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );

  static String get resolvedApiBaseUrl =>
      apiBaseUrl.isNotEmpty ? apiBaseUrl : defaultApiBaseUrl;
}
