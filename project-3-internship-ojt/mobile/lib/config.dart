class AppConfig {
  /// Android emulator reaches host machine via 10.0.2.2
  /// Physical device: replace with your PC LAN IP (e.g. http://192.168.1.10:8000)
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api',
  );
}
