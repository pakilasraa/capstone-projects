import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config.dart';
import '../models/user.dart';
import '../services/api_client.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/status_badge.dart';
import '../widgets/valex_widgets.dart';

/// Profile (read and edit through `auth/me/`) and app settings.
class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _formKey = GlobalKey<FormState>();
  final _firstName = TextEditingController();
  final _lastName = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _studentId = TextEditingController();
  final _course = TextEditingController();
  final _yearLevel = TextEditingController();

  bool _editing = false;
  bool _saving = false;

  @override
  void dispose() {
    for (final c in [
      _firstName,
      _lastName,
      _email,
      _phone,
      _studentId,
      _course,
      _yearLevel,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  void _startEditing(AppUser user) {
    _firstName.text = user.firstName;
    _lastName.text = user.lastName;
    _email.text = user.email;
    _phone.text = user.phone;
    _studentId.text = user.studentId;
    _course.text = user.course;
    _yearLevel.text = user.yearLevel;
    setState(() => _editing = true);
  }

  Future<void> _save(AppUser user) async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _saving = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      await context.read<AppState>().updateProfile({
        'first_name': _firstName.text.trim(),
        'last_name': _lastName.text.trim(),
        'email': _email.text.trim(),
        'phone': _phone.text.trim(),
        if (user.isIntern) ...{
          'student_id': _studentId.text.trim(),
          'course': _course.text.trim(),
          'year_level': _yearLevel.text.trim(),
        },
      });
      if (!mounted) return;
      setState(() => _editing = false);
      messenger.showSnackBar(const SnackBar(content: Text('Profile updated')));
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    } catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.toString())));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _signOut() async {
    final state = context.read<AppState>();
    Navigator.of(context).popUntil((route) => route.isFirst);
    await state.logout();
  }

  Widget _field(
    String label,
    TextEditingController controller, {
    IconData? icon,
    TextInputType? keyboard,
    String? Function(String?)? validator,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: LabeledField(
        label: label,
        child: TextFormField(
          controller: controller,
          keyboardType: keyboard,
          textInputAction: TextInputAction.next,
          validator: validator,
          decoration:
              InputDecoration(prefixIcon: icon == null ? null : Icon(icon)),
        ),
      ),
    );
  }

  String _initials(AppUser user) {
    final parts = user.fullName
        .trim()
        .split(RegExp(r'\s+'))
        .where((p) => p.isNotEmpty)
        .toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts.first[0].toUpperCase();
    return (parts.first[0] + parts.last[0]).toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AppState>().user;
    if (user == null) return const SizedBox.shrink();
    final roleLabel = user.isSupervisor ? 'Supervisor' : 'Intern';

    return Scaffold(
      appBar: AppBar(
        title: const Text('Account'),
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(1),
          child: Container(height: 1, color: AppColors.border),
        ),
      ),
      body: Container(
        decoration: const BoxDecoration(gradient: AppGradients.page),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
          children: [
            // Identity header
            ValexCard(
              child: Row(
                children: [
                  Container(
                    width: 56,
                    height: 56,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: AppColors.blush,
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: Text(
                      _initials(user),
                      style: const TextStyle(
                        fontSize: 19,
                        fontWeight: FontWeight.w700,
                        color: AppColors.roseDeep,
                      ),
                    ),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          user.fullName,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 17,
                            fontWeight: FontWeight.w700,
                            color: AppColors.text,
                            letterSpacing: -0.2,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '@${user.username}',
                          style: const TextStyle(
                              color: AppColors.muted, fontSize: 13),
                        ),
                        const SizedBox(height: 8),
                        StatusBadge(status: 'assigned', label: roleLabel),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Profile details (read or edit)
            ValexCard(
              title: 'Profile',
              child: _editing
                  ? Form(
                      key: _formKey,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          _field(
                            'First name',
                            _firstName,
                            validator: (v) => (v == null || v.trim().isEmpty)
                                ? 'Required'
                                : null,
                          ),
                          _field(
                            'Last name',
                            _lastName,
                            validator: (v) => (v == null || v.trim().isEmpty)
                                ? 'Required'
                                : null,
                          ),
                          _field(
                            'Email',
                            _email,
                            icon: Icons.mail_outline_rounded,
                            keyboard: TextInputType.emailAddress,
                            validator: (v) {
                              final value = v?.trim() ?? '';
                              return value.isEmpty || value.contains('@')
                                  ? null
                                  : 'Enter a valid email';
                            },
                          ),
                          _field(
                            'Phone',
                            _phone,
                            icon: Icons.phone_outlined,
                            keyboard: TextInputType.phone,
                          ),
                          if (user.isIntern) ...[
                            _field('Student ID', _studentId,
                                icon: Icons.badge_outlined),
                            _field('Course', _course,
                                icon: Icons.menu_book_outlined),
                            _field('Year level', _yearLevel,
                                icon: Icons.stairs_outlined),
                          ],
                          const SizedBox(height: 2),
                          Row(
                            children: [
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: _saving
                                      ? null
                                      : () => setState(() => _editing = false),
                                  child: const Text('Cancel'),
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: FilledButton(
                                  onPressed: _saving ? null : () => _save(user),
                                  child: Text(
                                      _saving ? 'Saving…' : 'Save changes'),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        DetailRow(
                          label: 'Full name',
                          value: user.fullName,
                          icon: Icons.person_outline_rounded,
                        ),
                        DetailRow(
                          label: 'Email',
                          value: user.email,
                          icon: Icons.mail_outline_rounded,
                        ),
                        DetailRow(
                          label: 'Phone',
                          value: user.phone,
                          icon: Icons.phone_outlined,
                        ),
                        if (user.isIntern) ...[
                          DetailRow(
                            label: 'Student ID',
                            value: user.studentId,
                            icon: Icons.badge_outlined,
                          ),
                          DetailRow(
                            label: 'Course',
                            value: user.course,
                            icon: Icons.menu_book_outlined,
                          ),
                          DetailRow(
                            label: 'Year level',
                            value: user.yearLevel,
                            icon: Icons.stairs_outlined,
                          ),
                        ],
                        const SizedBox(height: 10),
                        OutlinedButton.icon(
                          onPressed: () => _startEditing(user),
                          icon: const Icon(Icons.edit_outlined, size: 18),
                          label: const Text('Edit profile'),
                        ),
                      ],
                    ),
            ),
            const SizedBox(height: 14),

            // Settings
            ValexCard(
              title: 'Settings',
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  DetailRow(
                    label: 'Server',
                    value: AppConfig.resolvedApiBaseUrl,
                    icon: Icons.dns_outlined,
                  ),
                  const DetailRow(
                    label: 'Web portal',
                    value:
                        'Coordinators and administrators manage placements on the web portal.',
                    icon: Icons.language_rounded,
                  ),
                  const SizedBox(height: 10),
                  OutlinedButton.icon(
                    onPressed: _signOut,
                    style: AppButtons.dangerOutline,
                    icon: const Icon(Icons.logout_rounded, size: 18),
                    label: const Text('Sign out'),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
