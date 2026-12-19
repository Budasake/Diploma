import 'package:flutter/foundation.dart';

import '../core/api.dart';
import '../models/models.dart';

/// Who is logged in. Screens listen to it (provider) and the router uses it
/// to send logged-out users to the login screen.
class Session extends ChangeNotifier {
  Session(this.api) {
    api.onUnauthorized = _expired;
  }

  final Api api;
  User? user;
  bool ready = false; // finished checking an existing login at start-up

  bool get loggedIn => user != null;

  /// The server no longer accepts the login (cookie expired): the router then
  /// sends the user to the login screen. A wrong password at login also gives
  /// 401, but then nobody is logged in yet, so nothing changes.
  void _expired() {
    if (user == null) return;
    user = null;
    notifyListeners();
  }

  /// At start-up: is there still a valid login cookie?
  Future<void> restore() async {
    try {
      final me = User.fromJson(await api.get('/auth/me') as Map<String, dynamic>);
      // A teacher's website login is not used here: the app is for students only.
      user = me.role == 'student' ? me : null;
    } catch (_) {
      user = null;
    }
    ready = true;
    notifyListeners();
  }

  Future<void> login(String email, String password) async {
    final json = await api.post('/auth/login', {'email': email.trim(), 'password': password});
    final me = User.fromJson(json as Map<String, dynamic>);
    if (me.role != 'student') {
      await api.post('/auth/logout');
      throw ApiException(403, 'students_only_app');
    }
    user = me;
    notifyListeners();
  }

  Future<void> register({
    required String fullName,
    required String email,
    required String password,
    required int organizationId,
  }) async {
    await api.post('/auth/register', {
      'full_name': fullName.trim(),
      'email': email.trim(),
      'password': password,
      'role': 'student',
      'organization_id': organizationId,
    });
    await login(email, password);
  }

  Future<void> logout() async {
    try {
      await api.post('/auth/logout');
    } catch (_) {
      // Logged out locally even if the server is unreachable.
    }
    user = null;
    notifyListeners();
  }
}
