import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_client.dart';
import '../state/app_state.dart';
import '../widgets/valex_widgets.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  Map<String, dynamic>? stats;
  String? error;
  bool loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final data = await context.read<AppState>().ojt.dashboard();
      setState(() => stats = data);
    } on ApiException catch (e) {
      setState(() => error = e.message);
    } catch (e) {
      setState(() => error = e.toString());
    } finally {
      setState(() => loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error != null) return ErrorState(message: error!, onRetry: _load);

    final s = stats ?? {};
    final user = context.watch<AppState>().user!;

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          PageHeader(
            title: 'Welcome back',
            subtitle: user.isSupervisor
                ? 'Review intern attendance and accomplishments.'
                : 'Log attendance, submit daily work, and track validated hours.',
          ),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 12,
            crossAxisSpacing: 12,
            childAspectRatio: 1.35,
            children: [
              StatTile(
                label: 'Placements',
                value: '${s['placements'] ?? 0}',
                icon: Icons.work_outline_rounded,
              ),
              StatTile(
                label: 'Active',
                value: '${s['active_placements'] ?? 0}',
                icon: Icons.check_circle_outline,
              ),
              StatTile(
                label: 'Pending attendance',
                value: '${s['pending_attendance'] ?? 0}',
                icon: Icons.schedule_outlined,
              ),
              StatTile(
                label: 'Pending reports',
                value: '${s['pending_accomplishments'] ?? 0}',
                icon: Icons.assignment_outlined,
              ),
              StatTile(
                label: 'Approved hours',
                value: '${s['approved_hours'] ?? 0}',
                icon: Icons.timelapse_outlined,
              ),
              StatTile(
                label: 'Unread alerts',
                value: '${s['unread_notifications'] ?? 0}',
                icon: Icons.notifications_outlined,
              ),
            ],
          ),
        ],
      ),
    );
  }
}
