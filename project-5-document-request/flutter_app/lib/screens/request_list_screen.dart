import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../session.dart';
import '../theme/app_theme.dart';
import '../widgets/status_badge.dart';
import '../widgets/ui_kit.dart';
import 'catalog_screen.dart';
import 'notifications_screen.dart';
import 'profile_screen.dart';
import 'request_detail_screen.dart';

class RequestListScreen extends StatefulWidget {
  const RequestListScreen({super.key, required this.session});

  final Session session;

  @override
  State<RequestListScreen> createState() => _RequestListScreenState();
}

class _RequestListScreenState extends State<RequestListScreen> {
  late Future<_HomeData> _data;
  String _statusFilter = '';
  final _filterScroll = ScrollController();

  @override
  void initState() {
    super.initState();
    _data = _load();
  }

  Future<_HomeData> _load() async {
    final client = widget.session.client();
    final results = await Future.wait([client.requests(), client.unreadCount()]);
    final requests = List<RequestSummary>.from(results[0] as List<RequestSummary>)
      ..sort((a, b) => b.submittedAt.compareTo(a.submittedAt));
    return _HomeData(requests: requests, unread: results[1] as int);
  }

  Future<void> _reload() async {
    final next = _load();
    setState(() {
      _data = next;
    });
    await next;
  }

  Future<void> _openCatalog() async {
    final created = await Navigator.of(context).push<bool>(
      MaterialPageRoute(builder: (_) => CatalogScreen(session: widget.session)),
    );
    if (created == true) {
      _reload();
    }
  }

  @override
  void dispose() {
    _filterScroll.dispose();
    super.dispose();
  }

  void _selectFilter(String code) {
    setState(() {
      _statusFilter = code;
    });
    final index = requestStatusFilters.indexWhere((item) => item.code == code);
    if (index <= 0 || !_filterScroll.hasClients) {
      return;
    }
    final target = (index * 118.0).clamp(0.0, _filterScroll.position.maxScrollExtent);
    _filterScroll.animateTo(
      target,
      duration: const Duration(milliseconds: 250),
      curve: Curves.easeOut,
    );
  }

  @override
  Widget build(BuildContext context) {
    final user = widget.session.user!;
    final title = user.isStudent
        ? 'My requests'
        : user.isAdministrator
            ? 'All requests'
            : 'Assigned requests';
    final showFab = user.isStudent;
    final bottomInset = showFab ? 96.0 : 24.0;

    return Scaffold(
      appBar: AppBar(
        title: Text(title),
        actions: [
          FutureBuilder<_HomeData>(
            future: _data,
            builder: (context, snapshot) {
              final unread = snapshot.data?.unread ?? 0;
              return IconButton(
                tooltip: 'Messages',
                onPressed: () async {
                  await Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => NotificationsScreen(session: widget.session),
                    ),
                  );
                  _reload();
                },
                icon: Badge(
                  isLabelVisible: unread > 0,
                  label: Text('$unread'),
                  child: const Icon(Icons.notifications_outlined),
                ),
              );
            },
          ),
          IconButton(
            tooltip: 'Profile',
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => ProfileScreen(session: widget.session)),
              );
            },
            icon: const Icon(Icons.person_outline),
          ),
        ],
      ),
      floatingActionButtonLocation: FloatingActionButtonLocation.endFloat,
      floatingActionButton: showFab
          ? SafeArea(
              child: FloatingActionButton.extended(
                onPressed: _openCatalog,
                icon: const Icon(Icons.add, size: 20),
                label: const Text('New request'),
                elevation: 2,
              ),
            )
          : null,
      body: FutureBuilder<_HomeData>(
        future: _data,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            final message = snapshot.error is ApiException
                ? (snapshot.error! as ApiException).message
                : 'Could not load requests.';
            return Center(child: _Note(message: message, onRetry: _reload));
          }

          final requests = snapshot.data?.requests ?? const <RequestSummary>[];
          final pending = requests.where((item) => item.status != 'released' && item.status != 'rejected').length;
          final released = requests.where((item) => item.status == 'released').length;
          final filtered = _statusFilter.isEmpty
              ? requests
              : requests.where((item) => item.status == _statusFilter).toList();

          return RefreshIndicator(
            onRefresh: () async => _reload(),
            child: LayoutBuilder(
              builder: (context, constraints) {
                final wide = constraints.maxWidth >= 720;
                final horizontal = wide ? 28.0 : 16.0;

                return ListView(
                  physics: const AlwaysScrollableScrollPhysics(),
                  padding: EdgeInsets.fromLTRB(horizontal, 4, horizontal, bottomInset),
                  children: [
                    Text(
                      user.isStudent
                          ? '${user.displayName} · Track from submission to release'
                          : '${user.displayName} · Requests you can process',
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: AppColors.muted,
                            height: 1.35,
                          ),
                    ),
                    const SizedBox(height: 12),
                    _SummaryRow(
                      pending: pending,
                      released: released,
                      total: requests.length,
                      wide: wide,
                    ),
                    const SizedBox(height: 14),
                    _StatusFilterBar(
                      controller: _filterScroll,
                      selected: _statusFilter,
                      onSelected: _selectFilter,
                    ),
                    const SizedBox(height: 12),
                    if (requests.isEmpty)
                      _EmptyState(
                        icon: Icons.folder_open_outlined,
                        message: user.isStudent
                            ? 'You have not submitted a request yet.'
                            : user.isAdministrator
                                ? 'No document requests have been submitted.'
                                : 'No requests are assigned to you yet.',
                        actionLabel: user.isStudent ? 'New request' : 'Retry',
                        onAction: user.isStudent ? _openCatalog : _reload,
                      )
                    else if (filtered.isEmpty)
                      _EmptyState(
                        icon: Icons.filter_alt_off_outlined,
                        message: 'No requests found for this status.',
                        actionLabel: 'Show all',
                        onAction: () => _selectFilter(''),
                      )
                    else
                      for (final item in filtered) ...[
                        _RequestCard(
                          item: item,
                          onTap: () async {
                            await Navigator.of(context).push(
                              MaterialPageRoute<void>(
                                builder: (_) =>
                                    RequestDetailScreen(session: widget.session, requestId: item.id),
                              ),
                            );
                            _reload();
                          },
                        ),
                        const SizedBox(height: 8),
                      ],
                  ],
                );
              },
            ),
          );
        },
      ),
    );
  }
}

class _StatusFilterBar extends StatelessWidget {
  const _StatusFilterBar({
    required this.controller,
    required this.selected,
    required this.onSelected,
  });

  final ScrollController controller;
  final String selected;
  final ValueChanged<String> onSelected;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 40,
      child: ListView.separated(
        controller: controller,
        scrollDirection: Axis.horizontal,
        itemCount: requestStatusFilters.length,
        separatorBuilder: (_, _) => const SizedBox(width: 8),
        itemBuilder: (context, index) {
          final filter = requestStatusFilters[index];
          return StatusFilterChip(
            label: filter.label,
            selected: selected == filter.code,
            onTap: () => onSelected(filter.code),
          );
        },
      ),
    );
  }
}

class _SummaryRow extends StatelessWidget {
  const _SummaryRow({
    required this.pending,
    required this.released,
    required this.total,
    required this.wide,
  });

  final int pending;
  final int released;
  final int total;
  final bool wide;

  @override
  Widget build(BuildContext context) {
    final gap = wide ? 12.0 : 8.0;
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(
            child: StatCard(
              label: 'Open',
              value: '$pending',
              icon: Icons.schedule_outlined,
              accent: AppColors.gold,
            ),
          ),
          SizedBox(width: gap),
          Expanded(
            child: StatCard(
              label: 'Released',
              value: '$released',
              icon: Icons.check_circle_outline,
              accent: AppColors.teal,
            ),
          ),
          SizedBox(width: gap),
          Expanded(
            child: StatCard(
              label: 'Total',
              value: '$total',
              icon: Icons.folder_outlined,
              emphasize: true,
            ),
          ),
        ],
      ),
    );
  }
}

class _RequestCard extends StatelessWidget {
  const _RequestCard({required this.item, required this.onTap});

  final RequestSummary item;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Container(
          decoration: BoxDecoration(
            border: Border(
              left: BorderSide(color: statusColor(item.status), width: 3),
            ),
          ),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 8, 12),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: Text(
                              item.requestNumber,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontWeight: FontWeight.w700,
                                color: AppColors.navy,
                                fontSize: 14,
                                height: 1.25,
                                fontFeatures: [FontFeature.tabularFigures()],
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          StatusBadge(status: item.status, label: item.statusLabel),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        item.documentTypeName,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: AppColors.text,
                          fontSize: 13,
                          height: 1.3,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        formatWhen(item.submittedAt),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: AppColors.muted,
                          fontSize: 12,
                          height: 1.2,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 4),
                const Icon(Icons.chevron_right, color: AppColors.muted, size: 22),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _HomeData {
  const _HomeData({required this.requests, required this.unread});

  final List<RequestSummary> requests;
  final int unread;
}

class _Note extends StatelessWidget {
  const _Note({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return _EmptyState(
      icon: Icons.error_outline,
      message: message,
      actionLabel: 'Retry',
      onAction: onRetry,
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({
    required this.icon,
    required this.message,
    required this.actionLabel,
    required this.onAction,
  });

  final IconData icon;
  final String message;
  final String actionLabel;
  final VoidCallback onAction;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 28),
      child: Column(
        children: [
          Icon(icon, size: 36, color: AppColors.muted),
          const SizedBox(height: 10),
          Text(
            message,
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppColors.muted),
          ),
          const SizedBox(height: 12),
          FilledButton(onPressed: onAction, child: Text(actionLabel)),
        ],
      ),
    );
  }
}
