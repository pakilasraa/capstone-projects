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
    return MaterialApp(
      title: 'Document Request',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light(),
      home: ListenableBuilder(
        listenable: _session,
        builder: (context, _) {
          if (!_session.ready) {
            return const Scaffold(body: Center(child: CircularProgressIndicator()));
          }
          final user = _session.user;
          if (user == null) {
            return LoginScreen(session: _session);
          }
          if (!user.isStudent && !user.canProcessRequests) {
            return _UnsupportedAccount(session: _session);
          }
          return RequestListScreen(session: _session);
        },
      ),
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
