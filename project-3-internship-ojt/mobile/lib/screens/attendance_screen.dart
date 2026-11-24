import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:provider/provider.dart';

import '../services/api_client.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/status_badge.dart';
import '../widgets/valex_widgets.dart';

class AttendanceScreen extends StatefulWidget {
  const AttendanceScreen({super.key});

  @override
  State<AttendanceScreen> createState() => _AttendanceScreenState();
}

class _AttendanceScreenState extends State<AttendanceScreen> {
  List<dynamic> records = [];
  bool loading = true;
  String? error;
  bool acting = false;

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
      final user = context.read<AppState>().user!;
      final status = user.isSupervisor ? 'pending' : null;
      records = await context.read<AppState>().ojt.attendance(status: status);
    } on ApiException catch (e) {
      error = e.message;
    } catch (e) {
      error = e.toString();
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<Position?> _location() async {
    final enabled = await Geolocator.isLocationServiceEnabled();
    if (!enabled) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('Enable location services to capture coordinates.')),
      );
      return null;
    }
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }
    if (permission == LocationPermission.denied ||
        permission == LocationPermission.deniedForever) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('Location permission is required for attendance.')),
      );
      return null;
    }
    return Geolocator.getCurrentPosition();
  }

  Future<void> _timeIn() async {
    setState(() => acting = true);
    try {
      final pos = await _location();
      await context.read<AppState>().ojt.timeIn(
            latitude: pos?.latitude,
            longitude: pos?.longitude,
            locationLabel: pos == null ? '' : 'Device GPS',
          );
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Timed in successfully.')),
        );
      }
      await _load();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(e.message)));
      }
    } finally {
      if (mounted) setState(() => acting = false);
    }
  }

  Future<void> _timeOut(int id) async {
    setState(() => acting = true);
    try {
      final pos = await _location();
      await context.read<AppState>().ojt.timeOut(
            id,
            latitude: pos?.latitude,
            longitude: pos?.longitude,
          );
      await _load();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(e.message)));
      }
    } finally {
      if (mounted) setState(() => acting = false);
    }
  }

  Future<void> _review(int id, String status) async {
    setState(() => acting = true);
    try {
      await context.read<AppState>().ojt.reviewAttendance(id, status);
      await _load();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(e.message)));
      }
    } finally {
      if (mounted) setState(() => acting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AppState>().user!;
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error != null) return ErrorState(message: error!, onRetry: _load);

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          PageHeader(
            title: user.isSupervisor ? 'Attendance queue' : 'Daily attendance',
            subtitle: user.isSupervisor
                ? 'Validate pending time-in / time-out submissions.'
                : 'Time-in captures GPS when permission is granted.',
          ),
          SoftBanner(
            icon: user.isSupervisor
                ? Icons.fact_check_rounded
                : Icons.schedule_rounded,
            title: user.isSupervisor ? 'Supervisor review' : 'Today’s clock',
            subtitle: user.isSupervisor
                ? '${records.length} pending record${records.length == 1 ? '' : 's'}'
                : 'Start your shift, then time out when done.',
          ),
          if (user.isIntern) ...[
            ValexCard(
              title: 'Clock in',
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text(
                    'Start today’s attendance with optional location coordinates.',
                    style: TextStyle(
                        color: AppColors.muted, fontSize: 13, height: 1.35),
                  ),
                  const SizedBox(height: 14),
                  FilledButton.icon(
                    onPressed: acting ? null : _timeIn,
                    icon: acting
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(
                                strokeWidth: 2, color: Colors.white),
                          )
                        : const Icon(Icons.login_rounded),
                    label: Text(acting ? 'Working…' : 'Time in'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
          ],
          SectionLabel(
              user.isSupervisor ? 'Pending validation' : 'My attendance'),
          if (records.isEmpty)
            const EmptyNote(
              message: 'No attendance records yet.',
              icon: Icons.event_busy_outlined,
            ),
          ...records.map((raw) {
            final item = raw as Map<String, dynamic>;
            final id = item['id'] as int;
            final open = item['time_out'] == null;
            final status = '${item['status']}';
            final location = item['location_label'] as String? ?? '';
            final internName = '${item['intern_name'] ?? ''}'.trim();
            return Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: ValexCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                '${item['date']}',
                                style: const TextStyle(
                                  fontWeight: FontWeight.w700,
                                  color: AppColors.text,
                                  fontSize: 15,
                                ),
                              ),
                              const SizedBox(height: 6),
                              Wrap(
                                spacing: 6,
                                runSpacing: 6,
                                children: [
                                  MetaChip(
                                    icon: Icons.timelapse_rounded,
                                    label: '${item['hours']} hrs',
                                    // Web shows zero validated hours in the warning tone.
                                    tone: !open &&
                                            (double.tryParse(
                                                        '${item['hours']}') ??
                                                    1) ==
                                                0
                                        ? MetaTone.warn
                                        : MetaTone.normal,
                                  ),
                                  if (open)
                                    const MetaChip(
                                      icon: Icons.play_circle_outline,
                                      label: 'In progress',
                                    ),
                                ],
                              ),
                            ],
                          ),
                        ),
                        StatusBadge(status: status),
                      ],
                    ),
                    if (internName.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Text(
                        internName,
                        style: const TextStyle(
                            color: AppColors.muted,
                            fontSize: 13,
                            fontWeight: FontWeight.w600),
                      ),
                    ],
                    if (location.isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          const Icon(Icons.place_outlined,
                              size: 14, color: AppColors.muted),
                          const SizedBox(width: 4),
                          Expanded(
                            child: Text(
                              location,
                              style: const TextStyle(
                                  color: AppColors.muted, fontSize: 12),
                            ),
                          ),
                        ],
                      ),
                    ],
                    if (user.isIntern && open) ...[
                      const SizedBox(height: 14),
                      OutlinedButton.icon(
                        onPressed: acting ? null : () => _timeOut(id),
                        icon: const Icon(Icons.logout_rounded),
                        label: const Text('Time out'),
                      ),
                    ],
                    if (user.isSupervisor && status == 'pending') ...[
                      const SizedBox(height: 14),
                      Row(
                        children: [
                          Expanded(
                            child: FilledButton(
                              onPressed:
                                  acting ? null : () => _review(id, 'approved'),
                              child: const Text('Approve'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: OutlinedButton(
                              onPressed:
                                  acting ? null : () => _review(id, 'rejected'),
                              style: AppButtons.dangerOutline,
                              child: const Text('Reject'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}
