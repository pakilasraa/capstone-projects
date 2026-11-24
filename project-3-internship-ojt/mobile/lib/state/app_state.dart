import 'package:flutter/foundation.dart';

import '../models/user.dart';
import '../services/api_client.dart';
import '../services/auth_service.dart';
import '../services/ojt_service.dart';

class AppState extends ChangeNotifier {
  AppState() {
    _api = ApiClient();
    auth = AuthService(_api);
    ojt = OjtService(_api);
  }

  late final ApiClient _api;
  late final AuthService auth;
  late final OjtService ojt;

  bool bootstrapping = true;
  bool busy = false;
  String? error;

  AppUser? get user => auth.currentUser;

  Future<void> bootstrap() async {
    bootstrapping = true;
    notifyListeners();
    try {
      await auth.restoreSession();
    } finally {
      bootstrapping = false;
      notifyListeners();
    }
  }

  Future<bool> login(String username, String password) async {
    busy = true;
    error = null;
    notifyListeners();
    try {
      await auth.login(username, password);
      final loggedIn = auth.currentUser;
      if (loggedIn != null && loggedIn.isCoordinator) {
        await auth.logout();
        error =
            'Coordinators and administrators use the Django web portal at http://127.0.0.1:8000/';
        return false;
      }
      return true;
    } on ApiException catch (e) {
      error = e.message;
      return false;
    } catch (e) {
      error = e.toString();
      return false;
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<bool> register(Map<String, dynamic> body) async {
    busy = true;
    error = null;
    notifyListeners();
    try {
      await auth.register(body);
      return true;
    } on ApiException catch (e) {
      error = e.message;
      return false;
    } catch (e) {
      error = e.toString();
      return false;
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  /// Throws [ApiException] when the server rejects the update.
  Future<void> updateProfile(Map<String, dynamic> body) async {
    await auth.updateProfile(body);
    notifyListeners();
  }

  Future<void> logout() async {
    await auth.logout();
    notifyListeners();
  }
}
