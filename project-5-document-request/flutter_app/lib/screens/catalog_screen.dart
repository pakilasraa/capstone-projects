import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../session.dart';
import '../theme/app_theme.dart';
import 'new_request_screen.dart';

class CatalogScreen extends StatefulWidget {
  const CatalogScreen({super.key, required this.session});

  final Session session;

  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

class _CatalogScreenState extends State<CatalogScreen> {
  late Future<List<DocumentType>> _types;

  @override
  void initState() {
    super.initState();
    _types = widget.session.client().documentTypes();
  }

  @override
  Widget build(BuildContext context) {
    final student = widget.session.user?.isStudent ?? false;
    return Scaffold(
      appBar: AppBar(title: const Text('Document catalog')),
      body: FutureBuilder<List<DocumentType>>(
        future: _types,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            final message = snapshot.error is ApiException
                ? (snapshot.error! as ApiException).message
                : 'Could not load the catalog.';
            return _Message(
              message: message,
              onRetry: () {
                final next = widget.session.client().documentTypes();
                setState(() {
                  _types = next;
                });
              },
            );
          }
          final types = snapshot.data ?? const [];
          if (types.isEmpty) {
            return const _Message(message: 'No document types are available yet.');
          }
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const Text(
                'This app tracks requests. It does not create or change official academic records.',
                style: TextStyle(color: AppColors.muted),
              ),
              const SizedBox(height: 12),
              for (final type in types) ...[
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('${type.code} · ${type.name}', style: Theme.of(context).textTheme.titleMedium),
                        if (type.description.isNotEmpty) ...[
                          const SizedBox(height: 8),
                          Text(type.description),
                        ],
                        if (type.guidelines.isNotEmpty) ...[
                          const SizedBox(height: 8),
                          Text('Guidelines', style: Theme.of(context).textTheme.titleSmall),
                          const SizedBox(height: 4),
                          Text(type.guidelines),
                        ],
                        if (type.requirements.isNotEmpty) ...[
                          const SizedBox(height: 8),
                          Text('Requirements', style: Theme.of(context).textTheme.titleSmall),
                          const SizedBox(height: 4),
                          for (final item in type.requirements)
                            Text(item.isMandatory ? '• ${item.description} (required)' : '• ${item.description}'),
                        ],
                        if (student) ...[
                          const SizedBox(height: 12),
                          FilledButton(
                            onPressed: () async {
                              final created = await Navigator.of(context).push<bool>(
                                MaterialPageRoute(
                                  builder: (_) => NewRequestScreen(session: widget.session, documentType: type),
                                ),
                              );
                              if (created == true && context.mounted) {
                                Navigator.of(context).pop(true);
                              }
                            },
                            child: const Text('Request this document'),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 8),
              ],
            ],
          );
        },
      ),
    );
  }
}

class _Message extends StatelessWidget {
  const _Message({required this.message, this.onRetry});

  final String message;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(message, textAlign: TextAlign.center),
            if (onRetry != null) ...[
              const SizedBox(height: 12),
              FilledButton(onPressed: onRetry, child: const Text('Retry')),
            ],
          ],
        ),
      ),
    );
  }
}
