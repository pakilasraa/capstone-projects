import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../pick_file.dart';
import '../session.dart';
import '../theme/app_theme.dart';
import '../widgets/status_badge.dart';

class RequestDetailScreen extends StatefulWidget {
  const RequestDetailScreen({super.key, required this.session, required this.requestId});

  final Session session;
  final int requestId;

  @override
  State<RequestDetailScreen> createState() => _RequestDetailScreenState();
}

class _RequestDetailScreenState extends State<RequestDetailScreen> {
  late Future<DocumentRequestDetail> _detail;
  final _reason = TextEditingController();
  final _recipient = TextEditingController();
  final _instructions = TextEditingController();
  String _delivery = 'pickup';
  bool _rejecting = false;
  String? _error;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _detail = widget.session.client().requestDetail(widget.requestId);
  }

  @override
  void dispose() {
    _reason.dispose();
    _recipient.dispose();
    _instructions.dispose();
    super.dispose();
  }

  Future<void> _run(Future<DocumentRequestDetail> Function() action) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final updated = await action();
      setState(() {
        _detail = Future.value(updated);
        _rejecting = false;
      });
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Request')),
      body: FutureBuilder<DocumentRequestDetail>(
        future: _detail,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            final message = snapshot.error is ApiException
                ? (snapshot.error! as ApiException).message
                : 'Could not load this request.';
            return Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(message)));
          }
          final request = snapshot.data!;
          final user = widget.session.user!;
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Text(request.requestNumber, style: Theme.of(context).textTheme.headlineSmall),
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerLeft,
                child: StatusBadge(status: request.status, label: request.statusLabel),
              ),
              const SizedBox(height: 16),
              _DetailCard(
                title: 'Request',
                children: [
                  Text(request.documentTypeName),
                  Text('Copies: ${request.copies}'),
                  Text('Student: ${request.studentUsername}'),
                  Text('Submitted: ${formatWhen(request.submittedAt)}'),
                  if (request.assignedToUsername != null) Text('Assigned to: ${request.assignedToUsername}'),
                  const SizedBox(height: 8),
                  const Text('Purpose', style: TextStyle(fontWeight: FontWeight.w600)),
                  Text(request.purpose),
                ],
              ),
              if (request.rejectionReason.isNotEmpty) ...[
                const SizedBox(height: 12),
                _DetailCard(
                  title: 'Rejection reason',
                  children: [
                    Text(request.rejectionReason, style: TextStyle(color: Theme.of(context).colorScheme.error)),
                  ],
                ),
              ],
              if (request.release != null) ...[
                const SizedBox(height: 12),
                _DetailCard(
                  title: 'Release',
                  children: [
                    Text('Recipient: ${request.release!.recipientName}'),
                    Text(request.release!.deliveryMethodLabel),
                    Text(formatWhen(request.release!.releasedAt)),
                    if (request.release!.instructions.isNotEmpty) Text(request.release!.instructions),
                  ],
                ),
              ],
              const SizedBox(height: 12),
              _DetailCard(
                title: 'Supporting files',
                children: [
                  if (request.attachments.isEmpty) const Text('No files were uploaded.'),
                  for (final file in request.attachments)
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(file.originalName),
                      subtitle: Text(formatWhen(file.uploadedAt)),
                      trailing: const Icon(Icons.open_in_new),
                      onTap: () => _openFile(file.file),
                    ),
                  if (user.isStudent && request.canAddFiles)
                    OutlinedButton(
                      onPressed: _busy ? null : () => _addFile(request.id),
                      child: const Text('Add a supporting file'),
                    ),
                ],
              ),
              const SizedBox(height: 12),
              _DetailCard(
                title: 'History',
                children: [
                  if (request.events.isEmpty) const Text('No history yet.'),
                  for (final event in request.events)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(_eventTitle(event), style: const TextStyle(fontWeight: FontWeight.w600)),
                          Text(
                            [
                              formatWhen(event.createdAt),
                              if (event.notes.isNotEmpty) event.notes,
                            ].join('\n'),
                            style: const TextStyle(color: AppColors.muted),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
              if (_error != null) ...[
                const SizedBox(height: 8),
                Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
              ],
              if (user.canProcessRequests) ..._staffActions(request),
              const SizedBox(height: 24),
            ],
          );
        },
      ),
    );
  }

  List<Widget> _staffActions(DocumentRequestDetail request) {
    final next = forwardStatus[request.status];
    return [
      const SizedBox(height: 16),
      if (next != null)
        FilledButton(
          onPressed: _busy
              ? null
              : () => _run(
                    () => widget.session.client().changeStatus(
                          requestId: request.id,
                          status: next.status,
                        ),
                  ),
          child: Text(_busy ? 'Saving…' : next.label),
        ),
      if (request.status == 'under_verification') ...[
        const SizedBox(height: 8),
        if (!_rejecting)
          OutlinedButton(
            onPressed: _busy ? null : () => setState(() => _rejecting = true),
            child: const Text('Reject request'),
          )
        else ...[
          TextField(
            controller: _reason,
            decoration: const InputDecoration(
              labelText: 'Reason for rejection',
              border: OutlineInputBorder(),
            ),
            minLines: 2,
            maxLines: 4,
          ),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _busy
                ? null
                : () {
                    if (_reason.text.trim().isEmpty) {
                      setState(() => _error = 'Enter the reason for rejecting this request.');
                      return;
                    }
                    _run(
                      () => widget.session.client().changeStatus(
                            requestId: request.id,
                            status: 'rejected',
                            notes: _reason.text.trim(),
                          ),
                    );
                  },
            child: const Text('Confirm rejection'),
          ),
        ],
      ],
      if (request.status == 'ready_for_release') ...[
        const SizedBox(height: 12),
        Text('Record the release', style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: 8),
        TextField(
          controller: _recipient,
          decoration: const InputDecoration(
            labelText: 'Recipient name',
            border: OutlineInputBorder(),
          ),
        ),
        RadioGroup<String>(
          groupValue: _delivery,
          onChanged: (value) => setState(() => _delivery = value ?? 'pickup'),
          child: const Column(
            children: [
              RadioListTile<String>(
                value: 'pickup',
                title: Text('Pickup at the records office'),
              ),
              RadioListTile<String>(
                value: 'authorized_representative',
                title: Text('Authorized representative'),
              ),
            ],
          ),
        ),
        TextField(
          controller: _instructions,
          decoration: const InputDecoration(
            labelText: 'Instructions (optional)',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 8),
        FilledButton(
          onPressed: _busy
              ? null
              : () {
                  if (_recipient.text.trim().isEmpty) {
                    setState(() => _error = 'Enter the name of the person who received the document.');
                    return;
                  }
                  _run(
                    () => widget.session.client().releaseRequest(
                          requestId: request.id,
                          recipientName: _recipient.text.trim(),
                          deliveryMethod: _delivery,
                          instructions: _instructions.text.trim(),
                        ),
                  );
                },
          child: const Text('Record release'),
        ),
      ],
    ];
  }

  Future<void> _addFile(int requestId) async {
    try {
      final picked = await pickSupportingFile();
      if (picked == null) {
        return;
      }
      await _run(() async {
        await widget.session.client().uploadAttachment(
              requestId: requestId,
              bytes: picked.bytes,
              filename: picked.name,
            );
        return widget.session.client().requestDetail(requestId);
      });
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    }
  }

  Future<void> _openFile(String file) async {
    final url = Uri.parse(resolveFileUrl(widget.session.baseUrl, file));
    final opened = await launchUrl(url, mode: LaunchMode.externalApplication);
    if (!opened && mounted) {
      setState(() => _error = 'Could not open ${url.toString()}.');
    }
  }

  String _eventTitle(WorkflowEvent event) {
    final actor = event.actorUsername.isEmpty ? 'Someone' : event.actorUsername;
    if (event.action == 'submitted') {
      return 'Submitted by $actor';
    }
    if (event.action == 'assigned') {
      return 'Assigned by $actor';
    }
    if (event.fromStatus.isEmpty) {
      return '${event.toStatus} · $actor';
    }
    return '${event.fromStatus} → ${event.toStatus} · $actor';
  }
}

class _DetailCard extends StatelessWidget {
  const _DetailCard({required this.title, required this.children});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            ...children,
          ],
        ),
      ),
    );
  }
}
