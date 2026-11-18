import 'package:flutter/material.dart';

import '../session.dart';
import '../theme/app_theme.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key, required this.session});

  final Session session;

  @override
  Widget build(BuildContext context) {
    final user = session.user!;
    final profile = user.profile;
    final role = user.isStudent
        ? 'Student'
        : user.isAdministrator
            ? 'Administrator'
            : 'Records personnel';
    return Scaffold(
      appBar: AppBar(title: const Text('Profile')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(user.displayName, style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 4),
          Text(role, style: const TextStyle(color: AppColors.muted)),
          const SizedBox(height: 18),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  _row('Username', user.username),
                  if (profile != null) ...[
                    _row('Student number', profile.studentNumber),
                    _row('Program', profile.program),
                    _row('Year level', profile.yearLevel),
                    _row('Contact', profile.contactNumber),
                  ],
                  _row('Server', session.baseUrl),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          FilledButton(onPressed: session.signOut, child: const Text('Sign out')),
        ],
      ),
    );
  }

  Widget _row(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 120, child: Text(label, style: const TextStyle(color: AppColors.muted))),
          Expanded(child: Text(value)),
        ],
      ),
    );
  }
}
