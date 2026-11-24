import '../models/user.dart';
import 'api_client.dart';

class AuthService {
  AuthService(this._api);

  final ApiClient _api;
  AppUser? currentUser;

  Future<AppUser> login(String username, String password) async {
    final data = await _api.post(
      'auth/login/',
      body: {'username': username, 'password': password},
      auth: false,
    ) as Map<String, dynamic>;

    await _api.saveTokens(
      access: data['access'] as String,
      refresh: data['refresh'] as String,
    );
    currentUser = AppUser.fromJson(data['user'] as Map<String, dynamic>);
    return currentUser!;
  }

  /// Public registration (`auth/register/`), then sign in with the new account.
  Future<AppUser> register(Map<String, dynamic> body) async {
    await _api.post('auth/register/', body: body, auth: false);
    return login(body['username'] as String, body['password'] as String);
  }

  /// Updates the signed-in user's own profile (`PATCH auth/me/`).
  Future<AppUser> updateProfile(Map<String, dynamic> body) async {
    final data =
        await _api.patch('auth/me/', body: body) as Map<String, dynamic>;
    currentUser = AppUser.fromJson(data);
    return currentUser!;
  }

  Future<AppUser?> restoreSession() async {
    final token = await _api.accessToken;
    if (token == null || token.isEmpty) return null;
    try {
      final data = await _api.get('auth/me/') as Map<String, dynamic>;
      currentUser = AppUser.fromJson(data);
      return currentUser;
    } catch (_) {
      await _api.clearTokens();
      currentUser = null;
      return null;
    }
  }

  Future<void> logout() async {
    await _api.clearTokens();
    currentUser = null;
  }
}
