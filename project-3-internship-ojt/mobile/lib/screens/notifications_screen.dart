import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_client.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/valex_widgets.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  List<dynamic> items = [];
  bool loading = true;
  String? error;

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
      items = await context.read<AppState>().ojt.notifications();
    } on ApiException catch (e) {
      error = e.message;
    } catch (e) {
      error = e.toString();
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error != null) return ErrorState(message: error!, onRetry: _load);

    final unread = items.where((raw) => (raw as Map)['is_read'] != true).length;

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          const PageHeader(
            title: 'Notifications',
            subtitle: 'Assignment, attendance, and evaluation updates.',
          ),
          SoftBanner(
            icon: Icons.notifications_active_rounded,
            title: unread == 0
                ? 'You are caught up'
                : '$unread unread alert${unread == 1 ? '' : 's'}',
            subtitle: 'Pull down to refresh the latest updates.',
          ),
          if (items.isEmpty)
            const EmptyNote(
              message: 'No notifications yet.',
              icon: Icons.notifications_none_rounded,
            )
          else
            ...items.map((raw) {
              final item = raw as Map<String, dynamic>;
              final unreadItem = item['is_read'] != true;
              return Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Container(
                  decoration: cardDecoration(
                    borderColor: unreadItem
                        ? AppColors.rose.withValues(alpha: 0.45)
                        : AppColors.border,
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          width: 42,
                          height: 42,
                          decoration: BoxDecoration(
                            color: unreadItem
                                ? AppColors.blush
                                : AppColors.chipMutedBg,
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Icon(
                            unreadItem
                                ? Icons.notifications_active_rounded
                                : Icons.notifications_none_rounded,
                            color: unreadItem
                                ? AppColors.roseDeep
                                : AppColors.muted,
                            size: 20,
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      '${item['title']}',
                                      style: TextStyle(
                                        fontWeight: unreadItem
                                            ? FontWeight.w700
                                            : FontWeight.w600,
                                        color: AppColors.text,
                                      ),
                                    ),
                                  ),
                                  if (unreadItem)
                                    Container(
                                      width: 8,
                                      height: 8,
                                      decoration: const BoxDecoration(
                                        color: AppColors.rose,
                                        shape: BoxShape.circle,
                                      ),
                                    ),
                                ],
                              ),
                              const SizedBox(height: 4),
                              Text(
                                '${item['message']}',
                                style: const TextStyle(
                                  color: AppColors.muted,
                                  fontSize: 13,
                                  height: 1.35,
                                ),
                              ),
                              const SizedBox(height: 8),
                              Text(
                                '${item['created_at']}',
                                style: const TextStyle(
                                  color: AppColors.muted,
                                  fontSize: 11,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            }),
        ],
      ),
    );
  }
}
