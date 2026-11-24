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
  List<StaffMember>? _staff;
  int? _assigneeId;
  bool _loadingStaff = false;

  @override
  void initState() {
    super.initState();
    _detail = widget.session.client().requestDetail(widget.requestId);
    if (widget.session.user?.isAdministrator == true) {
      _loadStaff();
    }
  }

  Future<void> _loadStaff() async {
    setState(() => _loadingStaff = true);
    try {
      final staff = await widget.session.client().staffMembers();
      if (!mounted) return;
      setState(() {
        _staff = staff;
        _assigneeId ??= staff.isEmpty ? null : staff.first.id;
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() => _error = error.message);
    } finally {
      if (mounted) {
        setState(() => _loadingStaff = false);
      }
    }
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
          final canEditFiles = user.isStudent && request.canEditAttachments;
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
                title: 'Request information',
                children: [
                  _infoRow('Document', request.documentTypeName),
                  _infoRow('Copies', '${request.copies}'),
                  _infoRow('Student', request.studentUsername),
                  _infoRow('Submitted', formatWhen(request.submittedAt)),
                  if (request.assignedToUsername != null)
                    _infoRow('Assigned to', request.assignedToUsername!),
                  const SizedBox(height: 8),
                  const Text('Purpose', style: TextStyle(fontWeight: FontWeight.w600, color: AppColors.navy)),
                  const SizedBox(height: 4),
                  Text(request.purpose),
                ],
              ),
              if (request.rejectionReason.isNotEmpty) ...[
                const SizedBox(height: 12),
                _DetailCard(
                  title: 'Rejection reason',
                  children: [
                    Text(request.rejectionReason, style: const TextStyle(color: AppColors.error)),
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
                  if (!canEditFiles && request.attachments.isEmpty)
                    const Text('No files were uploaded.', style: TextStyle(color: AppColors.muted)),
                  ..._buildRequirementSlots(request, canEditFiles),
                  ..._buildUnlinkedAttachments(request, canEditFiles),
                  if (canEditFiles) ...[
                    const SizedBox(height: 8),
                    OutlinedButton.icon(
                      onPressed: _busy ? null : () => _addFile(request.id),
                      icon: const Icon(Icons.attach_file),
                      label: const Text('Add a supporting file'),
                    ),
                  ] else if (user.isStudent)
                    const Padding(
                      padding: EdgeInsets.only(top: 4),
                      child: Text(
                        'Attachments can only be changed while the request is submitted or under verification.',
                        style: TextStyle(color: AppColors.muted, fontSize: 12),
                      ),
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
                Text(_error!, style: const TextStyle(color: AppColors.error)),
              ],
              if (user.isAdministrator) ..._assignActions(request),
              if (user.canProcessRequests) ..._staffActions(request),
              const SizedBox(height: 24),
            ],
          );
        },
      ),
    );
  }

  List<Widget> _buildRequirementSlots(DocumentRequestDetail request, bool canEdit) {
    final requirements = request.documentType?.requirements ?? const <DocumentRequirement>[];
    if (requirements.isEmpty) {
      return const [];
    }
    return [
      for (final requirement in requirements) ...[
        _AttachmentSlot(
          title: requirement.description,
          badge: requirement.isMandatory ? 'Required' : 'Optional',
          badgeColor: requirement.isMandatory ? AppColors.warning : AppColors.navyMid,
          attachment: _attachmentForRequirement(request.attachments, requirement.id),
          canEdit: canEdit && !_busy,
          onOpen: (file) => _openFile(file.file),
          onReplace: (file) => _replaceFile(request.id, file),
          onRemove: (file) => _removeFile(request.id, file),
          onUpload: () => _addFile(request.id, requirementId: requirement.id),
        ),
        const SizedBox(height: 8),
      ],
    ];
  }

  RequestAttachment? _attachmentForRequirement(List<RequestAttachment> attachments, int requirementId) {
    for (final item in attachments) {
      if (item.requirementId == requirementId) {
        return item;
      }
    }
    return null;
  }

  List<Widget> _buildUnlinkedAttachments(DocumentRequestDetail request, bool canEdit) {
    final linkedIds = {
      for (final item in request.documentType?.requirements ?? const <DocumentRequirement>[]) item.id,
    };
    final extras = request.attachments
        .where((item) => item.requirementId == null || !linkedIds.contains(item.requirementId))
        .toList();
    if (extras.isEmpty) {
      return const [];
    }
    return [
      if ((request.documentType?.requirements.isNotEmpty ?? false))
        const Padding(
          padding: EdgeInsets.only(top: 4, bottom: 6),
          child: Text('Additional attachments', style: TextStyle(fontWeight: FontWeight.w600)),
        ),
      for (final file in extras) ...[
        _AttachmentSlot(
          title: file.requirementDescription?.isNotEmpty == true
              ? file.requirementDescription!
              : 'Supporting file',
          badge: 'Uploaded',
          badgeColor: AppColors.navyMid,
          attachment: file,
          canEdit: canEdit && !_busy,
          onOpen: (item) => _openFile(item.file),
          onReplace: (item) => _replaceFile(request.id, item),
          onRemove: (item) => _removeFile(request.id, item),
          onUpload: () => _addFile(request.id),
        ),
        const SizedBox(height: 8),
      ],
    ];
  }

  Widget _infoRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 96,
            child: Text(label, style: const TextStyle(color: AppColors.muted, fontSize: 13)),
          ),
          Expanded(child: Text(value)),
        ],
      ),
    );
  }

  List<Widget> _assignActions(DocumentRequestDetail request) {
    final finished = request.status == 'released' || request.status == 'rejected';
    if (finished) {
      return const [];
    }
    return [
      const SizedBox(height: 16),
      Text('Assign staff', style: Theme.of(context).textTheme.titleSmall),
      const SizedBox(height: 8),
      if (_loadingStaff)
        const Padding(
          padding: EdgeInsets.symmetric(vertical: 8),
          child: LinearProgressIndicator(),
        )
      else if (_staff == null || _staff!.isEmpty)
        const Text('No staff accounts are available to assign.')
      else ...[
        DropdownButtonFormField<int>(
          initialValue: _assigneeId,
          decoration: const InputDecoration(
            labelText: 'Assign to',
            border: OutlineInputBorder(),
          ),
          items: [
            for (final person in _staff!)
              DropdownMenuItem<int>(
                value: person.id,
                child: Text(person.displayName),
              ),
          ],
          onChanged: _busy ? null : (value) => setState(() => _assigneeId = value),
        ),
        const SizedBox(height: 8),
        FilledButton(
          onPressed: _busy || _assigneeId == null
              ? null
              : () => _run(
                    () => widget.session.client().assignRequest(
                          requestId: request.id,
                          assigneeId: _assigneeId!,
                        ),
                  ),
          child: Text(_busy ? 'Saving…' : 'Assign request'),
        ),
      ],
    ];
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

  Future<void> _addFile(int requestId, {int? requirementId}) async {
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
              requirementId: requirementId,
            );
        return widget.session.client().requestDetail(requestId);
      });
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    }
  }

  Future<void> _replaceFile(int requestId, RequestAttachment attachment) async {
    try {
      final picked = await pickSupportingFile();
      if (picked == null || !mounted) {
        return;
      }
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Replace file?'),
          content: Text(
            'Replace "${attachment.originalName}" with "${picked.name}"?\n\n'
            'The old file stays until the new upload succeeds.',
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
            FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Replace')),
          ],
        ),
      );
      if (confirmed != true) {
        return;
      }
      await _run(() async {
        await widget.session.client().replaceAttachment(
              requestId: requestId,
              attachmentId: attachment.id,
              bytes: picked.bytes,
              filename: picked.name,
            );
        return widget.session.client().requestDetail(requestId);
      });
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    }
  }

  Future<void> _removeFile(int requestId, RequestAttachment attachment) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Remove file?'),
        content: Text('Remove "${attachment.originalName}" from this request?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.error),
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (confirmed != true) {
      return;
    }
    await _run(() async {
      await widget.session.client().removeAttachment(
            requestId: requestId,
            attachmentId: attachment.id,
          );
      return widget.session.client().requestDetail(requestId);
    });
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
    switch (event.action) {
      case 'submitted':
        return 'Submitted by $actor';
      case 'assigned':
        return 'Assigned by $actor';
      case 'attachment_added':
        return 'File uploaded by $actor';
      case 'attachment_replaced':
        return 'File replaced by $actor';
      case 'attachment_removed':
        return 'File removed by $actor';
      default:
        if (event.fromStatus.isEmpty) {
          return '${event.toStatus} · $actor';
        }
        return '${event.fromStatus} → ${event.toStatus} · $actor';
    }
  }
}

class _AttachmentSlot extends StatelessWidget {
  const _AttachmentSlot({
    required this.title,
    required this.badge,
    required this.badgeColor,
    required this.attachment,
    required this.canEdit,
    required this.onOpen,
    required this.onReplace,
    required this.onRemove,
    required this.onUpload,
  });

  final String title;
  final String badge;
  final Color badgeColor;
  final RequestAttachment? attachment;
  final bool canEdit;
  final ValueChanged<RequestAttachment> onOpen;
  final ValueChanged<RequestAttachment> onReplace;
  final ValueChanged<RequestAttachment> onRemove;
  final VoidCallback onUpload;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(12, 10, 8, 10),
      decoration: BoxDecoration(
        color: AppColors.background,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: AppColors.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.navy),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(
                  color: badgeColor.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: Text(
                  badge,
                  style: TextStyle(color: badgeColor, fontSize: 11, fontWeight: FontWeight.w700),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          if (attachment == null) ...[
            const Text('No file uploaded yet.', style: TextStyle(color: AppColors.muted, fontSize: 13)),
            if (canEdit) ...[
              const SizedBox(height: 8),
              OutlinedButton.icon(
                onPressed: onUpload,
                icon: const Icon(Icons.upload_file, size: 18),
                label: const Text('Upload'),
              ),
            ],
          ] else ...[
            Text(attachment!.originalName, maxLines: 2, overflow: TextOverflow.ellipsis),
            const SizedBox(height: 2),
            Text(
              formatWhen(attachment!.uploadedAt),
              style: const TextStyle(color: AppColors.muted, fontSize: 12),
            ),
            const SizedBox(height: 6),
            Wrap(
              spacing: 4,
              children: [
                IconButton(
                  tooltip: 'View',
                  onPressed: () => onOpen(attachment!),
                  icon: const Icon(Icons.open_in_new, color: AppColors.navy),
                ),
                if (canEdit) ...[
                  IconButton(
                    tooltip: 'Replace',
                    onPressed: () => onReplace(attachment!),
                    icon: const Icon(Icons.swap_horiz, color: AppColors.navyMid),
                  ),
                  IconButton(
                    tooltip: 'Remove',
                    onPressed: () => onRemove(attachment!),
                    icon: const Icon(Icons.delete_outline, color: AppColors.error),
                  ),
                ],
              ],
            ),
          ],
        ],
      ),
    );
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
            Text(title, style: Theme.of(context).textTheme.titleMedium?.copyWith(color: AppColors.navy)),
            const SizedBox(height: 8),
            ...children,
          ],
        ),
      ),
    );
  }
}
