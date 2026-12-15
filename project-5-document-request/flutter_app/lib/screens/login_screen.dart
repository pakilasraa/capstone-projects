import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../session.dart';
import '../theme/app_theme.dart';
import '../widgets/ui_kit.dart';
import 'register_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.session});

  final Session session;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _server = TextEditingController(text: defaultBaseUrl);
  final _username = TextEditingController();
  final _password = TextEditingController();
  String? _error;
  bool _busy = false;
  bool _obscure = true;
  bool _showConnection = false;

  @override
  void initState() {
    super.initState();
    _server.text = widget.session.baseUrl;
  }

  @override
  void dispose() {
    _server.dispose();
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  String? _validateServer(String value) {
    final text = value.trim();
    if (text.isEmpty) {
      return 'Enter the server address.';
    }
    final uri = Uri.tryParse(normalizeBaseUrl(text));
    if (uri == null || !uri.hasScheme || uri.host.isEmpty) {
      return 'Enter a valid server address, for example $productionBaseUrl.';
    }
    return null;
  }

  Future<void> _submit() async {
    final username = _username.text.trim();
    final password = _password.text;
    if (username.isEmpty || password.isEmpty) {
      setState(() => _error = 'Enter your username and password.');
      return;
    }
    final serverError = _validateServer(_server.text);
    if (serverError != null) {
      setState(() {
        _error = serverError;
        _showConnection = true;
      });
      return;
    }

    setState(() {
      _error = null;
      _busy = true;
    });
    try {
      await widget.session.signIn(
        server: _server.text,
        username: username,
        password: password,
      );
    } on ApiException catch (error) {
      setState(() => _error = _friendlyAuthError(error));
    } catch (_) {
      setState(() => _error = 'Could not reach the server. Check your connection settings.');
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  String _friendlyAuthError(ApiException error) {
    final message = error.message.toLowerCase();
    if (error.statusCode == 400 || message.contains('invalid') || message.contains('credentials')) {
      return 'Invalid username or password.';
    }
    if (message.contains('failed host lookup') ||
        message.contains('connection') ||
        message.contains('socket') ||
        message.contains('timed out') ||
        error.statusCode == null && message.contains('server')) {
      return 'Server unavailable. Check Connection Settings and try again.';
    }
    if (message.contains('network')) {
      return 'Network error. Check your internet or local Wi-Fi connection.';
    }
    return error.message;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 28, 20, 28),
          children: [
            Container(
              padding: const EdgeInsets.fromLTRB(18, 22, 18, 22),
              decoration: BoxDecoration(
                gradient: AppGradients.primary,
                borderRadius: BorderRadius.circular(20),
                boxShadow: const [
                  BoxShadow(color: Color(0x33102A43), blurRadius: 18, offset: Offset(0, 8)),
                ],
              ),
              child: Stack(
                children: [
                  Positioned(
                    right: -18,
                    top: -24,
                    child: Container(
                      width: 110,
                      height: 110,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: AppColors.teal.withValues(alpha: 0.22),
                      ),
                    ),
                  ),
                  Positioned(
                    right: 28,
                    bottom: -30,
                    child: Container(
                      width: 90,
                      height: 90,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: AppColors.gold.withValues(alpha: 0.18),
                      ),
                    ),
                  ),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        width: 48,
                        height: 48,
                        decoration: BoxDecoration(
                          color: Colors.white.withValues(alpha: 0.16),
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: Colors.white.withValues(alpha: 0.22)),
                        ),
                        child: const Center(
                          child: Text(
                            'DR',
                            style: TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.w800,
                              letterSpacing: 0.4,
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(height: 16),
                      const Text(
                        'Document Request',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 24,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.3,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        'Submit, track, and receive academic documents with a clear request workflow.',
                        style: TextStyle(color: Colors.white.withValues(alpha: 0.86), height: 1.35),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 22),
            SectionCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Sign in',
                    style: TextStyle(color: AppColors.navy, fontSize: 18, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Students and authorized records staff can continue here.',
                    style: TextStyle(color: AppColors.muted, fontSize: 13),
                  ),
                  const SizedBox(height: 16),
                  AppTextField(
                    controller: _username,
                    label: 'Username',
                    prefixIcon: Icons.person_outline,
                    textInputAction: TextInputAction.next,
                    autofillHints: const [AutofillHints.username],
                    enabled: !_busy,
                  ),
                  const SizedBox(height: 12),
                  AppTextField(
                    controller: _password,
                    label: 'Password',
                    prefixIcon: Icons.lock_outline,
                    obscureText: _obscure,
                    textInputAction: TextInputAction.done,
                    onSubmitted: (_) => _busy ? null : _submit(),
                    autofillHints: const [AutofillHints.password],
                    enabled: !_busy,
                    suffixIcon: IconButton(
                      tooltip: _obscure ? 'Show password' : 'Hide password',
                      onPressed: _busy ? null : () => setState(() => _obscure = !_obscure),
                      icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                    ),
                  ),
                  const SizedBox(height: 10),
                  Theme(
                    data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
                    child: ExpansionTile(
                      key: ValueKey('connection-$_showConnection'),
                      initiallyExpanded: _showConnection,
                      onExpansionChanged: (open) => setState(() => _showConnection = open),
                      tilePadding: EdgeInsets.zero,
                      childrenPadding: EdgeInsets.zero,
                      title: const Text(
                        'Connection Settings',
                        style: TextStyle(fontWeight: FontWeight.w600, color: AppColors.navy, fontSize: 14),
                      ),
                      subtitle: const Text(
                        'Change the API server if needed',
                        style: TextStyle(color: AppColors.muted, fontSize: 12),
                      ),
                      children: [
                        AppTextField(
                          controller: _server,
                          label: 'Server address',
                          prefixIcon: Icons.dns_outlined,
                          keyboardType: TextInputType.url,
                          enabled: !_busy,
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          'Online server: $productionBaseUrl\n'
                          'Local server in Chrome: http://127.0.0.1:8000\n'
                          'Android emulator: http://10.0.2.2:8000\n'
                          'Phone on Wi-Fi: http://YOUR_PC_IP:8000',
                          style: TextStyle(color: AppColors.muted, fontSize: 12, height: 1.4),
                        ),
                        const SizedBox(height: 8),
                      ],
                    ),
                  ),
                  if (_error != null) ...[
                    const SizedBox(height: 8),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppColors.error.withValues(alpha: 0.08),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: AppColors.error.withValues(alpha: 0.25)),
                      ),
                      child: Text(_error!, style: const TextStyle(color: AppColors.error, fontSize: 13)),
                    ),
                  ],
                  const SizedBox(height: 14),
                  GradientButton(
                    label: _busy ? 'Signing in…' : 'Sign in',
                    busy: _busy,
                    onPressed: _busy ? null : _submit,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
            TextButton(
              onPressed: _busy
                  ? null
                  : () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => RegisterScreen(session: widget.session, server: _server.text),
                        ),
                      );
                    },
              child: const Text('Create a student account'),
            ),
          ],
        ),
      ),
    );
  }
}
