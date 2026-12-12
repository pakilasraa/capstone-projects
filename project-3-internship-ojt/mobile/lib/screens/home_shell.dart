import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../models/user.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/valex_widgets.dart';
import 'accomplishments_screen.dart';
import 'attendance_screen.dart';
import 'dashboard_screen.dart';
import 'notifications_screen.dart';
import 'profile_screen.dart';
import 'progress_screen.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  static const _headerMaxTextScale = 1.2;

  int index = 0;

  static const _titles = [
    'Dashboard',
    'Attendance',
    'Reports',
    'Progress',
    'Alerts',
  ];

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AppState>().user!;
    final pages = [
      DashboardScreen(onNavigate: (tab) => setState(() => index = tab)),
      const AttendanceScreen(),
      const AccomplishmentsScreen(),
      const ProgressScreen(),
      const NotificationsScreen(),
    ];

    return Scaffold(
      appBar: AppBar(
        titleSpacing: 14,
        toolbarHeight: 56,
        // The app bar has a fixed height, so its text scale is capped.
        title: MediaQuery.withClampedTextScaling(
          maxScaleFactor: _headerMaxTextScale,
          child: Row(
            children: [
              const BrandMark(size: 30),
              const SizedBox(width: 10),
              Expanded(
                child: index == 0
                    ? _GreetingTitle(user: user)
                    : Text(_titles[index], overflow: TextOverflow.ellipsis),
              ),
            ],
          ),
        ),
        actions: [
          // Web header user block: name over role.
          // Tapping the user block opens Profile and Settings.
          InkWell(
            borderRadius: BorderRadius.circular(AppRadius.control),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(builder: (_) => const ProfileScreen()),
            ),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
              child: MediaQuery.withClampedTextScaling(
                maxScaleFactor: _headerMaxTextScale,
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 96),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    mainAxisAlignment: MainAxisAlignment.center,
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        user.fullName,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 13,
                          color: AppColors.text,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      Text(
                        user.isSupervisor ? 'Supervisor' : 'Intern',
                        style: const TextStyle(
                          fontSize: 11,
                          color: AppColors.muted,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Logout',
            onPressed: () => context.read<AppState>().logout(),
            icon: const Icon(Icons.logout_rounded),
          ),
          const SizedBox(width: 4),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(1),
          child: Container(height: 1, color: AppColors.border),
        ),
      ),
      body: pages[index],
      // Charcoal bar mirrors the web sidebar; the selected item uses the web's
      // blush active pill.
      bottomNavigationBar: Container(
        decoration: const BoxDecoration(
          gradient: AppGradients.nav,
          border: Border(top: BorderSide(color: Color(0x1FFFFFFF))),
        ),
        child: NavigationBar(
          selectedIndex: index,
          onDestinationSelected: (value) => setState(() => index = value),
          destinations: const [
            NavigationDestination(
              icon: Icon(Icons.dashboard_outlined),
              selectedIcon: Icon(Icons.dashboard_rounded),
              label: 'Home',
            ),
            NavigationDestination(
              icon: Icon(Icons.schedule_outlined),
              selectedIcon: Icon(Icons.schedule_rounded),
              // Short label so 5 destinations fit without wrapping on narrow phones.
              label: 'Attend',
            ),
            NavigationDestination(
              icon: Icon(Icons.assignment_outlined),
              selectedIcon: Icon(Icons.assignment_rounded),
              label: 'Reports',
            ),
            NavigationDestination(
              icon: Icon(Icons.insights_outlined),
              selectedIcon: Icon(Icons.insights_rounded),
              label: 'Progress',
            ),
            NavigationDestination(
              icon: Icon(Icons.notifications_outlined),
              selectedIcon: Icon(Icons.notifications_rounded),
              label: 'Alerts',
            ),
          ],
        ),
      ),
    );
  }
}

/// Home-tab app bar title: the greeting is the heading, today's date the subtitle.
class _GreetingTitle extends StatelessWidget {
  const _GreetingTitle({required this.user});

  final AppUser user;

  @override
  Widget build(BuildContext context) {
    final parts = user.fullName.trim().split(RegExp(r'\s+'));
    final first =
        parts.isEmpty || parts.first.isEmpty ? user.username : parts.first;
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Welcome, $first',
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(
            fontSize: 17,
            height: 1.15,
            fontWeight: FontWeight.w700,
            letterSpacing: -0.2,
            color: AppColors.text,
          ),
        ),
        Text(
          DateFormat('EEEE, d MMM').format(DateTime.now()),
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(
            fontSize: 11.5,
            height: 1.2,
            fontWeight: FontWeight.w500,
            color: AppColors.muted,
          ),
        ),
      ],
    );
  }
}
