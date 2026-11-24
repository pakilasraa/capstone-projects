import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../models/user.dart';
import '../services/api_client.dart';
import '../state/app_state.dart';
import '../widgets/dashboard_widgets.dart';
import '../widgets/status_badge.dart';
import '../widgets/valex_widgets.dart';

/// Tab indexes used by [HomeShell]; quick actions jump to these existing screens.
class HomeTab {
  static const home = 0;
  static const attendance = 1;
  static const reports = 2;
  static const progress = 3;
  static const alerts = 4;
}

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key, this.onNavigate});

  /// Switches the bottom-navigation tab (provided by the home shell).
  final ValueChanged<int>? onNavigate;

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  Map<String, dynamic>? stats;
  Map<String, dynamic>? progressRow;
  Map<String, dynamic>? placement;
  Map<String, dynamic>? openAttendance;
  String? error;
  bool loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<List<dynamic>?> _optional(
      Future<List<dynamic>> Function() call) async {
    try {
      return await call();
    } catch (_) {
      // Secondary data: the dashboard still renders without it.
      return null;
    }
  }

  Future<void> _load() async {
    final state = context.read<AppState>();
    final user = state.user;
    if (stats == null) setState(() => loading = true);
    setState(() => error = null);
    try {
      final data = await state.ojt.dashboard();
      Map<String, dynamic>? primaryProgress;
      Map<String, dynamic>? primaryPlacement;
      Map<String, dynamic>? open;

      if (user != null && user.isIntern) {
        final results = await Future.wait([
          _optional(state.ojt.progress),
          _optional(state.ojt.placements),
          _optional(() => state.ojt.attendance()),
        ]);
        final rows =
            (results[0] ?? const []).whereType<Map<String, dynamic>>().toList();
        final placements =
            (results[1] ?? const []).whereType<Map<String, dynamic>>().toList();
        final attendance =
            (results[2] ?? const []).whereType<Map<String, dynamic>>().toList();

        if (rows.isNotEmpty) {
          primaryProgress = rows.firstWhere(
            (r) => '${r['status']}' == 'active',
            orElse: () => rows.first,
          );
          final id = primaryProgress['placement_id'];
          for (final p in placements) {
            if (p['id'] == id) primaryPlacement = p;
          }
        }
        for (final a in attendance) {
          if (a['time_out'] == null) {
            open = a;
            break;
          }
        }
      }

      if (!mounted) return;
      setState(() {
        stats = data;
        progressRow = primaryProgress;
        placement = primaryPlacement;
        openAttendance = open;
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => error = e.message);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  void _go(int tab) => widget.onNavigate?.call(tab);

  // --- sections --------------------------------------------------------------

  Widget _banner(AppUser user, Map<String, dynamic> s) {
    if (user.isSupervisor) {
      final total = '${s['placements'] ?? 0}';
      final active = '${s['active_placements'] ?? 0}';
      return SoftBanner(
        compact: true,
        margin: const EdgeInsets.only(bottom: 10),
        icon: Icons.supervisor_account_rounded,
        title: 'Supervisor workspace',
        subtitle: '$total placement${total == '1' ? '' : 's'} · $active active',
      );
    }

    final row = progressRow;
    if (row != null) {
      final position = '${placement?['position_title'] ?? ''}'.trim();
      return SoftBanner(
        compact: true,
        margin: const EdgeInsets.only(bottom: 10),
        icon: Icons.business_center_rounded,
        title: '${row['organization']}',
        subtitle: position.isEmpty ? 'Internship placement' : position,
        trailing: StatusBadge(status: '${row['status']}'),
      );
    }
    final active = '${s['active_placements'] ?? 0}';
    return SoftBanner(
      compact: true,
      margin: const EdgeInsets.only(bottom: 10),
      icon: Icons.school_rounded,
      title: 'Intern workspace',
      subtitle: active == '0'
          ? 'No placement assigned yet'
          : '$active active placement${active == '1' ? '' : 's'}',
    );
  }

  Widget _statRow(Widget a, Widget b) {
    // IntrinsicHeight keeps both cards in a row the same height at any text scale.
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(child: a),
          const SizedBox(width: 8),
          Expanded(child: b),
        ],
      ),
    );
  }

  Widget _stats(Map<String, dynamic> s) {
    return Column(
      children: [
        _statRow(
          StatTile(
            label: 'Approved hours',
            value: formatHours(parseNum(s['approved_hours'])),
            unit: 'hrs',
            icon: Icons.timelapse_outlined,
          ),
          StatTile(
            label: 'Active placements',
            value: '${s['active_placements'] ?? 0}',
            icon: Icons.check_circle_outline,
          ),
        ),
        const SizedBox(height: 8),
        _statRow(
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
        ),
      ],
    );
  }

  Widget? _progress(AppUser user) {
    final row = progressRow;
    if (!user.isIntern || row == null) return null;
    return ProgressSummaryCard(
      percent: parseNum(row['progress_percent']),
      requiredHours: parseNum(row['required_hours']),
      completedHours: parseNum(row['validated_hours']),
      remainingHours: parseNum(row['remaining_hours']),
    );
  }

  Widget _quickActions(AppUser user, Map<String, dynamic> s) {
    final List<Widget> tiles;
    if (user.isSupervisor) {
      final pendingAttendance = '${s['pending_attendance'] ?? 0}';
      final pendingReports = '${s['pending_accomplishments'] ?? 0}';
      tiles = [
        QuickActionTile(
          icon: Icons.schedule_rounded,
          label: 'Attendance',
          caption: '$pendingAttendance pending',
          onTap: () => _go(HomeTab.attendance),
        ),
        QuickActionTile(
          icon: Icons.assignment_rounded,
          label: 'Reports',
          caption: '$pendingReports pending',
          onTap: () => _go(HomeTab.reports),
        ),
        QuickActionTile(
          icon: Icons.insights_rounded,
          label: 'Progress',
          caption: 'Evaluations',
          onTap: () => _go(HomeTab.progress),
        ),
      ];
    } else {
      final open = openAttendance;
      final since = open == null
          ? null
          : DateTime.tryParse('${open['time_in']}')?.toLocal();
      tiles = [
        QuickActionTile(
          icon: open == null ? Icons.login_rounded : Icons.logout_rounded,
          label: open == null ? 'Time in' : 'Time out',
          caption: open == null
              ? 'Start your shift'
              : (since == null
                  ? 'Clocked in'
                  : 'Since ${DateFormat('h:mm a').format(since)}'),
          highlighted: open != null,
          onTap: () => _go(HomeTab.attendance),
        ),
        QuickActionTile(
          icon: Icons.edit_note_rounded,
          label: 'Daily report',
          caption: 'Log today’s work',
          onTap: () => _go(HomeTab.reports),
        ),
        QuickActionTile(
          icon: Icons.insights_rounded,
          label: 'Progress',
          caption: 'View hours',
          onTap: () => _go(HomeTab.progress),
        ),
      ];
    }

    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (var i = 0; i < tiles.length; i++) ...[
            if (i > 0) const SizedBox(width: 10),
            Expanded(child: tiles[i]),
          ],
        ],
      ),
    );
  }

  // --- build -----------------------------------------------------------------

  @override
  Widget build(BuildContext context) {
    if (loading && stats == null) {
      return const Center(child: CircularProgressIndicator());
    }
    if (error != null && stats == null) {
      return ErrorState(message: error!, onRetry: _load);
    }

    final s = stats ?? {};
    final user = context.watch<AppState>().user!;
    final progress = _progress(user);

    return SafeArea(
      top: false,
      bottom: false,
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 600),
          child: RefreshIndicator(
            onRefresh: _load,
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 16),
              children: [
                _banner(user, s),
                _stats(s),
                if (progress != null) ...[
                  const SizedBox(height: 10),
                  progress,
                ],
                const SizedBox(height: 14),
                const SectionLabel('Quick actions'),
                _quickActions(user, s),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
