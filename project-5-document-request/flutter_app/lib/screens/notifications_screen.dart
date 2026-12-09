import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../session.dart';
import '../theme/app_theme.dart';
import 'request_detail_screen.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key, required this.session});

  final Session session;

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  late Future<List<AppNotification>> _items;
  bool _markingAll = false;

  @override
  void initState() {
    super.initState();
    _items = widget.session.client().notifications();
  }

  Future<void> _reload() async {
    final next = widget.session.client().notifications();
    setState(() {
      _items = next;
    });
    await next;
  }

  Future<void> _markAllRead(List<AppNotification> items) async {
    if (_markingAll || items.every((item) => item.isRead)) {
      return;
    }
    setState(() {
      _markingAll = true;
    });
    try {
      await widget.session.client().markAllRead();
      await _reload();
    } on ApiException catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
      }
    } finally {
      if (mounted) {
        setState(() {
          _markingAll = false;
        });
      }
    }
  }

  Future<void> _openNotification(AppNotification item) async {
    if (!item.isRead) {
      try {
        await widget.session.client().markRead(item.id);
      } on ApiException {
        // Opening the request still works if marking it read fails.
      }
    }
    if (!mounted) {
      return;
    }
    if (item.requestId == null) {
      await _reload();
      return;
    }
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => RequestDetailScreen(
          session: widget.session,
          requestId: item.requestId!,
        ),
      ),
    );
    if (mounted) {
      await _reload();
    }
  }

  Map<String, List<AppNotification>> _group(List<AppNotification> items) {
    final groups = <String, List<AppNotification>>{
      'Today': <AppNotification>[],
      'Yesterday': <AppNotification>[],
      'Earlier': <AppNotification>[],
    };
    for (final item in items) {
      groups[notificationGroupLabel(item.createdAt)]!.add(item);
    }
    return {
      for (final entry in groups.entries)
        if (entry.value.isNotEmpty) entry.key: entry.value,
    };
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Messages'),
        actions: [
          FutureBuilder<List<AppNotification>>(
            future: _items,
            builder: (context, snapshot) {
              final items = snapshot.data ?? const <AppNotification>[];
              final hasUnread = items.any((item) => !item.isRead);
              if (!hasUnread) {
                return const SizedBox.shrink();
              }
              return TextButton(
                onPressed: _markingAll ? null : () => _markAllRead(items),
                child: _markingAll
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Mark all read'),
              );
            },
          ),
        ],
      ),
      body: FutureBuilder<List<AppNotification>>(
        future: _items,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            final message = snapshot.error is ApiException
                ? (snapshot.error! as ApiException).message
                : 'Could not load messages.';
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(message, textAlign: TextAlign.center, style: const TextStyle(color: AppColors.muted)),
                    const SizedBox(height: 12),
                    FilledButton(onPressed: _reload, child: const Text('Retry')),
                  ],
                ),
              ),
            );
          }
          final items = snapshot.data ?? const <AppNotification>[];
          if (items.isEmpty) {
            return const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.notifications_none_outlined, size: 42, color: AppColors.muted),
                    SizedBox(height: 10),
                    Text('No notifications yet', style: TextStyle(color: AppColors.navy, fontWeight: FontWeight.w700)),
                    SizedBox(height: 4),
                    Text(
                      'Status updates for your requests will appear here.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: AppColors.muted),
                    ),
                  ],
                ),
              ),
            );
          }

          final grouped = _group(items);
          return RefreshIndicator(
            onRefresh: _reload,
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
              children: [
                for (final entry in grouped.entries) ...[
                  Padding(
                    padding: const EdgeInsets.fromLTRB(2, 10, 2, 8),
                    child: Text(
                      entry.key,
                      style: const TextStyle(
                        color: AppColors.muted,
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 0.04,
                      ),
                    ),
                  ),
                  for (final item in entry.value) ...[
                    _NotificationCard(item: item, onTap: () => _openNotification(item)),
                    const SizedBox(height: 8),
                  ],
                ],
              ],
            ),
          );
        },
      ),
    );
  }
}

class _NotificationCard extends StatelessWidget {
  const _NotificationCard({required this.item, required this.onTap});

  final AppNotification item;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final unread = !item.isRead;
    final tone = notificationTone(kind: item.kind, title: item.title);
    final color = statusColor(tone);
    return Material(
      color: unread ? AppColors.softTeal : AppColors.surface,
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Container(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: unread ? const Color(0xFFB9E0DA) : AppColors.line),
            boxShadow: unread
                ? const [BoxShadow(color: Color(0x140B1F36), blurRadius: 10, offset: Offset(0, 3))]
                : null,
          ),
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 12),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: statusSoftBackground(tone),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(notificationIconForTone(tone), color: color, size: 20),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Text(
                            item.title,
                            style: TextStyle(
                              color: AppColors.navy,
                              fontWeight: unread ? FontWeight.w800 : FontWeight.w600,
                              fontSize: 14,
                              height: 1.3,
                            ),
                          ),
                        ),
                        if (unread)
                          Container(
                            width: 8,
                            height: 8,
                            margin: const EdgeInsets.only(top: 5, left: 8),
                            decoration: const BoxDecoration(
                              color: AppColors.teal,
                              shape: BoxShape.circle,
                            ),
                          ),
                      ],
                    ),
                    if (item.requestNumber != null && item.requestNumber!.isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Text(
                        item.requestNumber!,
                        style: const TextStyle(
                          color: AppColors.navyMid,
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          fontFeatures: [FontFeature.tabularFigures()],
                        ),
                      ),
                    ],
                    const SizedBox(height: 4),
                    Text(
                      item.message,
                      style: TextStyle(
                        color: unread ? AppColors.text : AppColors.muted,
                        fontSize: 13,
                        height: 1.35,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      formatWhen(item.createdAt),
                      style: const TextStyle(color: AppColors.muted, fontSize: 11, height: 1.2),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
