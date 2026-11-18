import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../session.dart';
import '../theme/app_theme.dart';
import '../widgets/status_badge.dart';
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

  @override
  void initState() {
    super.initState();
    _data = _load();
  }

  Future<_HomeData> _load() async {
    final client = widget.session.client();
    final results = await Future.wait([client.requests(), client.unreadCount()]);
    return _HomeData(requests: results[0] as List<RequestSummary>, unread: results[1] as int);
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
  Widget build(BuildContext context) {
    final user = widget.session.user!;
    final title = user.isStudent
        ? 'My requests'
        : user.isAdministrator
            ? 'All requests'
            : 'Assigned requests';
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
      floatingActionButton: user.isStudent
          ? FloatingActionButton.extended(
              onPressed: _openCatalog,
              icon: const Icon(Icons.add),
              label: const Text('New request'),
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
          return RefreshIndicator(
            onRefresh: () async => _reload(),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(20, 8, 20, 96),
              children: [
                Text('Hello, ${user.displayName}', style: Theme.of(context).textTheme.headlineSmall),
                const SizedBox(height: 4),
                Text(
                  user.isStudent
                      ? 'Track a document request from submission to release.'
                      : 'These are the requests you can process.',
                  style: const TextStyle(color: AppColors.muted),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    _Summary(label: 'Open', value: '$pending'),
                    const SizedBox(width: 10),
                    _Summary(label: 'Released', value: '$released'),
                    const SizedBox(width: 10),
                    _Summary(label: 'Total', value: '${requests.length}'),
                  ],
                ),
                const SizedBox(height: 20),
                if (requests.isEmpty)
                  _Note(
                    message: user.isStudent
                        ? 'You have not submitted a request yet.'
                        : user.isAdministrator
                            ? 'No document requests have been submitted.'
                            : 'No requests are assigned to you yet.',
                    onRetry: _reload,
                  )
                else
                  for (final item in requests) ...[
                    Card(
                      child: InkWell(
                        borderRadius: BorderRadius.circular(14),
                        onTap: () async {
                          await Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) => RequestDetailScreen(session: widget.session, requestId: item.id),
                            ),
                          );
                          _reload();
                        },
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Row(
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(item.requestNumber, style: const TextStyle(fontWeight: FontWeight.w600)),
                                    const SizedBox(height: 4),
                                    Text(item.documentTypeName),
                                    const SizedBox(height: 8),
                                    StatusBadge(status: item.status, label: item.statusLabel),
                                    const SizedBox(height: 6),
                                    Text(
                                      formatWhen(item.submittedAt),
                                      style: const TextStyle(color: AppColors.muted, fontSize: 12),
                                    ),
                                  ],
                                ),
                              ),
                              const Icon(Icons.chevron_right, color: AppColors.muted),
                            ],
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 10),
                  ],
              ],
            ),
          );
        },
      ),
    );
  }
}

class _Summary extends StatelessWidget {
  const _Summary({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: const TextStyle(color: AppColors.muted, fontSize: 12)),
              const SizedBox(height: 4),
              Text(value, style: Theme.of(context).textTheme.titleLarge),
            ],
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
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Column(
        children: [
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: 12),
          FilledButton(onPressed: onRetry, child: const Text('Retry')),
        ],
      ),
    );
  }
}
