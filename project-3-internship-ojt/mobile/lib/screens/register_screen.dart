import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/valex_widgets.dart';

/// Public sign-up through the existing `auth/register/` endpoint.
/// The backend only allows the intern and supervisor roles here.
class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _firstName = TextEditingController();
  final _lastName = TextEditingController();
  final _username = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  final _studentId = TextEditingController();
  final _course = TextEditingController();
  final _yearLevel = TextEditingController();

  String _role = 'intern';
  bool _obscure = true;

  @override
  void dispose() {
    for (final c in [
      _firstName,
      _lastName,
      _username,
      _email,
      _phone,
      _password,
      _confirm,
      _studentId,
      _course,
      _yearLevel,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  String? _required(String? v) =>
      (v == null || v.trim().isEmpty) ? 'Required' : null;

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final isIntern = _role == 'intern';
    final state = context.read<AppState>();
    final ok = await state.register({
      'username': _username.text.trim(),
      'email': _email.text.trim(),
      'password': _password.text,
      'first_name': _firstName.text.trim(),
      'last_name': _lastName.text.trim(),
      'role': _role,
      'phone': _phone.text.trim(),
      'student_id': isIntern ? _studentId.text.trim() : '',
      'course': isIntern ? _course.text.trim() : '',
      'year_level': isIntern ? _yearLevel.text.trim() : '',
    });
    if (!mounted) return;
    if (ok) {
      // The root gate swaps to the home shell once the user is set.
      Navigator.of(context).popUntil((route) => route.isFirst);
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(state.error ?? 'Registration failed')),
      );
    }
  }

  Widget _text(
    String label,
    TextEditingController controller, {
    String? hint,
    IconData? icon,
    TextInputType? keyboard,
    String? Function(String?)? validator,
    TextInputAction action = TextInputAction.next,
  }) {
    return LabeledField(
      label: label,
      child: TextFormField(
        controller: controller,
        keyboardType: keyboard,
        textInputAction: action,
        validator: validator,
        decoration: InputDecoration(
          hintText: hint,
          prefixIcon: icon == null ? null : Icon(icon),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final busy = context.watch<AppState>().busy;
    final isIntern = _role == 'intern';
    const gap = SizedBox(height: 14);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Create account'),
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(1),
          child: Container(height: 1, color: AppColors.border),
        ),
      ),
      body: Container(
        decoration: const BoxDecoration(gradient: AppGradients.page),
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Form(
                key: _formKey,
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
                  children: [
                    const PageHeader(
                      title: 'Join OJT Monitor',
                      subtitle:
                          'Interns and supervisors can sign up here. Coordinators use the web portal.',
                    ),
                    ValexCard(
                      title: 'Account type',
                      child: SizedBox(
                        width: double.infinity,
                        child: SegmentedButton<String>(
                          showSelectedIcon: false,
                          segments: const [
                            ButtonSegment(
                              value: 'intern',
                              icon: Icon(Icons.school_outlined, size: 18),
                              label: Text('Intern'),
                            ),
                            ButtonSegment(
                              value: 'supervisor',
                              icon: Icon(Icons.supervisor_account_outlined,
                                  size: 18),
                              label: Text('Supervisor'),
                            ),
                          ],
                          selected: {_role},
                          onSelectionChanged: (s) =>
                              setState(() => _role = s.first),
                        ),
                      ),
                    ),
                    const SizedBox(height: 14),
                    ValexCard(
                      title: 'Your details',
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          _text('First name', _firstName,
                              hint: 'Ana', validator: _required),
                          gap,
                          _text('Last name', _lastName,
                              hint: 'Dela Cruz', validator: _required),
                          gap,
                          _text(
                            'Email',
                            _email,
                            hint: 'name@example.com',
                            icon: Icons.mail_outline_rounded,
                            keyboard: TextInputType.emailAddress,
                            validator: (v) {
                              final value = v?.trim() ?? '';
                              if (value.isEmpty) return null;
                              return value.contains('@')
                                  ? null
                                  : 'Enter a valid email';
                            },
                          ),
                          gap,
                          _text(
                            'Phone',
                            _phone,
                            hint: 'Optional',
                            icon: Icons.phone_outlined,
                            keyboard: TextInputType.phone,
                          ),
                        ],
                      ),
                    ),
                    if (isIntern) ...[
                      const SizedBox(height: 14),
                      ValexCard(
                        title: 'Student information',
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            _text('Student ID', _studentId,
                                hint: 'e.g. 2021-00123',
                                icon: Icons.badge_outlined),
                            gap,
                            _text('Course', _course,
                                hint: 'e.g. BS Information Technology',
                                icon: Icons.menu_book_outlined),
                            gap,
                            _text('Year level', _yearLevel,
                                hint: 'e.g. 4th year',
                                icon: Icons.stairs_outlined),
                          ],
                        ),
                      ),
                    ],
                    const SizedBox(height: 14),
                    ValexCard(
                      title: 'Sign-in credentials',
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          _text(
                            'Username',
                            _username,
                            hint: 'Choose a username',
                            icon: Icons.person_outline_rounded,
                            validator: _required,
                          ),
                          gap,
                          LabeledField(
                            label: 'Password',
                            child: TextFormField(
                              controller: _password,
                              obscureText: _obscure,
                              textInputAction: TextInputAction.next,
                              decoration: InputDecoration(
                                hintText: 'At least 8 characters',
                                prefixIcon:
                                    const Icon(Icons.lock_outline_rounded),
                                suffixIcon: IconButton(
                                  onPressed: () =>
                                      setState(() => _obscure = !_obscure),
                                  icon: Icon(
                                    _obscure
                                        ? Icons.visibility_outlined
                                        : Icons.visibility_off_outlined,
                                  ),
                                ),
                              ),
                              validator: (v) => (v == null || v.length < 8)
                                  ? 'Use at least 8 characters'
                                  : null,
                            ),
                          ),
                          gap,
                          LabeledField(
                            label: 'Confirm password',
                            child: TextFormField(
                              controller: _confirm,
                              obscureText: _obscure,
                              decoration: const InputDecoration(
                                hintText: 'Re-enter your password',
                                prefixIcon: Icon(Icons.lock_outline_rounded),
                              ),
                              validator: (v) => v == _password.text
                                  ? null
                                  : 'Passwords do not match',
                              onFieldSubmitted: (_) => busy ? null : _submit(),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 18),
                    FilledButton(
                      onPressed: busy ? null : _submit,
                      child: busy
                          ? const SizedBox(
                              height: 18,
                              width: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Text('Create account'),
                    ),
                    const SizedBox(height: 8),
                    TextButton(
                      onPressed:
                          busy ? null : () => Navigator.of(context).pop(),
                      child: const Text('Already have an account? Sign in'),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
