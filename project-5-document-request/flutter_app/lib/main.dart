import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

import 'screens/login_screen.dart';
import 'screens/request_list_screen.dart';
import 'session.dart';
import 'storage/token_storage.dart';
import 'theme/app_theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const DocumentRequestApp(storage: SecureTokenStorage()));
}

class DocumentRequestApp extends StatefulWidget {
  const DocumentRequestApp({super.key, required this.storage, this.httpClient});

  final TokenStorage storage;
  final http.Client? httpClient;

  @override
  State<DocumentRequestApp> createState() => _DocumentRequestAppState();
}

class _DocumentRequestAppState extends State<DocumentRequestApp> {
  late final Session _session = Session(storage: widget.storage, httpClient: widget.httpClient);

  @override
  void initState() {
    super.initState();
    _session.restore();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: _session,
      builder: (context, _) {
        // Rebuild the whole navigator when auth changes so pushed screens
        // (Profile, detail, etc.) cannot stay on top of the login page.
        final authKey = _session.user == null ? 'signed-out' : 'signed-in-${_session.user!.id}';
        return MaterialApp(
          key: ValueKey(authKey),
          title: 'Document Request',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light(),
          home: !_session.ready
              ? const Scaffold(body: Center(child: CircularProgressIndicator()))
              : _session.user == null
                  ? LoginScreen(session: _session)
                  : (!_session.user!.isStudent && !_session.user!.canProcessRequests)
                      ? _UnsupportedAccount(session: _session)
                      : RequestListScreen(session: _session),
        );
      },
    );
  }
}

class _UnsupportedAccount extends StatelessWidget {
  const _UnsupportedAccount({required this.session});

  final Session session;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Document Request')),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('This account cannot use the mobile app. Sign in as a student or as records staff.'),
            const SizedBox(height: 16),
            FilledButton(onPressed: session.signOut, child: const Text('Sign out')),
          ],
        ),
      ),
    );
  }
}
