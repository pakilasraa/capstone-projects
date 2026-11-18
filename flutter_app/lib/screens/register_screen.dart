import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../session.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key, required this.session, required this.server});

  final Session session;
  final String server;

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _username = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  final _firstName = TextEditingController();
  final _lastName = TextEditingController();
  final _studentNumber = TextEditingController();
  final _program = TextEditingController();
  final _contact = TextEditingController();
  String _yearLevel = '1st Year';
  String? _error;
  bool _busy = false;

  static const _years = ['1st Year', '2nd Year', '3rd Year', '4th Year', '5th Year'];

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    _confirm.dispose();
    _firstName.dispose();
    _lastName.dispose();
    _studentNumber.dispose();
    _program.dispose();
    _contact.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final missing = <String>[];
    if (_username.text.trim().isEmpty) missing.add('username');
    if (_password.text.isEmpty) missing.add('password');
    if (_firstName.text.trim().isEmpty) missing.add('first name');
    if (_lastName.text.trim().isEmpty) missing.add('last name');
    if (_studentNumber.text.trim().isEmpty) missing.add('student number');
    if (_program.text.trim().isEmpty) missing.add('program');
    if (_contact.text.trim().isEmpty) missing.add('contact number');
    if (missing.isNotEmpty) {
      setState(() => _error = 'Enter your ${missing.join(', ')}.');
      return;
    }
    if (_password.text != _confirm.text) {
      setState(() => _error = 'Passwords do not match.');
      return;
    }
    setState(() {
      _error = null;
      _busy = true;
    });
    try {
      await widget.session.register(
        server: widget.server,
        fields: {
          'username': _username.text.trim(),
          'password': _password.text,
          'password_confirm': _confirm.text,
          'first_name': _firstName.text.trim(),
          'last_name': _lastName.text.trim(),
          'email': '',
          'student_number': _studentNumber.text.trim(),
          'program': _program.text.trim(),
          'year_level': _yearLevel,
          'contact_number': _contact.text.trim(),
        },
      );
      if (mounted) {
        Navigator.of(context).pop();
      }
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Create a student account')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const Text(
            'This account can submit document requests. Records staff accounts are created by an administrator on the office website.',
          ),
          const SizedBox(height: 16),
          _field(_username, 'Username'),
          _field(_firstName, 'First name'),
          _field(_lastName, 'Last name'),
          _field(_studentNumber, 'Student number'),
          _field(_program, 'Program'),
          DropdownButtonFormField<String>(
            initialValue: _yearLevel,
            decoration: const InputDecoration(
              labelText: 'Year level',
              border: OutlineInputBorder(),
            ),
            items: [
              for (final year in _years) DropdownMenuItem(value: year, child: Text(year)),
            ],
            onChanged: (value) => setState(() => _yearLevel = value ?? _yearLevel),
          ),
          const SizedBox(height: 12),
          _field(_contact, 'Contact number', keyboard: TextInputType.phone),
          _field(_password, 'Password', obscure: true),
          _field(_confirm, 'Confirm password', obscure: true),
          const Text('Use at least 8 characters, and do not use only numbers.'),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          const SizedBox(height: 16),
          FilledButton(
            onPressed: _busy ? null : _submit,
            child: Text(_busy ? 'Creating account…' : 'Create account'),
          ),
        ],
      ),
    );
  }

  Widget _field(
    TextEditingController controller,
    String label, {
    bool obscure = false,
    TextInputType? keyboard,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: TextField(
        controller: controller,
        obscureText: obscure,
        keyboardType: keyboard,
        decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
        autocorrect: false,
      ),
    );
  }
}
