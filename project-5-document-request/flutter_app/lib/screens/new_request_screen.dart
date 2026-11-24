import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../pick_file.dart';
import '../session.dart';
import '../theme/app_theme.dart';

class _PickedFile {
  const _PickedFile({required this.name, required this.bytes});

  final String name;
  final List<int> bytes;
}

class NewRequestScreen extends StatefulWidget {
  const NewRequestScreen({super.key, required this.session, required this.documentType});

  final Session session;
  final DocumentType documentType;

  @override
  State<NewRequestScreen> createState() => _NewRequestScreenState();
}

class _NewRequestScreenState extends State<NewRequestScreen> {
  final _copies = TextEditingController(text: '1');
  final _purpose = TextEditingController();
  final Map<int, _PickedFile> _requirementFiles = {};
  final List<_PickedFile> _extraFiles = [];
  String? _error;
  bool _busy = false;
  String? _progress;

  @override
  void dispose() {
    _copies.dispose();
    _purpose.dispose();
    super.dispose();
  }

  List<DocumentRequirement> get _requirements => widget.documentType.requirements;

  int get _mandatoryCount => _requirements.where((item) => item.isMandatory).length;

  int get _mandatoryFilled =>
      _requirements.where((item) => item.isMandatory && _requirementFiles.containsKey(item.id)).length;

  Future<void> _pickForRequirement(DocumentRequirement requirement) async {
    try {
      final picked = await pickSupportingFile();
      if (picked == null) {
        return;
      }
      setState(() {
        _requirementFiles[requirement.id] = _PickedFile(name: picked.name, bytes: picked.bytes);
        _error = null;
      });
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    }
  }

  Future<void> _pickExtra() async {
    try {
      final picked = await pickSupportingFile();
      if (picked == null) {
        return;
      }
      setState(() {
        _extraFiles.add(_PickedFile(name: picked.name, bytes: picked.bytes));
        _error = null;
      });
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    }
  }

  Future<void> _submit() async {
    final copies = int.tryParse(_copies.text.trim());
    if (copies == null || copies < 1) {
      setState(() => _error = 'Enter at least one copy.');
      return;
    }
    if (_purpose.text.trim().isEmpty) {
      setState(() => _error = 'Enter the purpose of the request.');
      return;
    }
    final missing = _requirements
        .where((item) => item.isMandatory && !_requirementFiles.containsKey(item.id))
        .map((item) => item.description)
        .toList();
    if (missing.isNotEmpty) {
      setState(() {
        _error = 'Upload required documents first: ${missing.join('; ')}.';
      });
      return;
    }

    setState(() {
      _error = null;
      _busy = true;
      _progress = 'Creating request…';
    });
    try {
      final created = await widget.session.client().createRequest(
            documentTypeId: widget.documentType.id,
            copies: copies,
            purpose: _purpose.text.trim(),
          );

      final uploads = <({_PickedFile file, int? requirementId})>[
        for (final entry in _requirementFiles.entries)
          (file: entry.value, requirementId: entry.key),
        for (final file in _extraFiles) (file: file, requirementId: null),
      ];

      for (var index = 0; index < uploads.length; index++) {
        final item = uploads[index];
        setState(() {
          _progress = 'Uploading ${index + 1} of ${uploads.length}: ${item.file.name}';
        });
        await widget.session.client().uploadAttachment(
              requestId: created.id,
              bytes: item.file.bytes,
              filename: item.file.name,
              requirementId: item.requirementId,
            );
      }

      if (mounted) {
        Navigator.of(context).pop(true);
      }
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    } finally {
      if (mounted) {
        setState(() {
          _busy = false;
          _progress = null;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final type = widget.documentType;
    return Scaffold(
      appBar: AppBar(title: Text('Request ${type.code}')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(type.name, style: Theme.of(context).textTheme.titleLarge?.copyWith(color: AppColors.navy)),
          if (type.guidelines.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(type.guidelines, style: const TextStyle(color: AppColors.muted)),
          ],
          const SizedBox(height: 16),
          TextField(
            controller: _copies,
            decoration: const InputDecoration(
              labelText: 'Number of copies',
              border: OutlineInputBorder(),
            ),
            keyboardType: TextInputType.number,
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _purpose,
            decoration: const InputDecoration(
              labelText: 'Purpose',
              border: OutlineInputBorder(),
            ),
            minLines: 3,
            maxLines: 5,
          ),
          const SizedBox(height: 18),
          Text(
            'Required supporting documents',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(color: AppColors.navy),
          ),
          const SizedBox(height: 4),
          Text(
            _mandatoryCount == 0
                ? 'No required documents are configured for this type. You may still add optional files.'
                : '$_mandatoryFilled of $_mandatoryCount required documents selected.',
            style: TextStyle(
              color: _mandatoryFilled >= _mandatoryCount ? AppColors.success : AppColors.warning,
              fontWeight: FontWeight.w600,
              fontSize: 13,
            ),
          ),
          const SizedBox(height: 10),
          if (_requirements.isEmpty)
            const Text(
              'No catalog requirements listed. Optional files can still be attached below.',
              style: TextStyle(color: AppColors.muted),
            )
          else
            for (final requirement in _requirements) ...[
              _RequirementSlot(
                requirement: requirement,
                selected: _requirementFiles[requirement.id],
                enabled: !_busy,
                onUpload: () => _pickForRequirement(requirement),
                onClear: () {
                  setState(() {
                    _requirementFiles.remove(requirement.id);
                  });
                },
              ),
              const SizedBox(height: 8),
            ],
          const SizedBox(height: 8),
          Text('Additional files (optional)', style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: 4),
          const Text(
            'PDF, Word, JPEG, or PNG. 5 MB maximum per file.',
            style: TextStyle(color: AppColors.muted, fontSize: 12),
          ),
          const SizedBox(height: 8),
          for (var i = 0; i < _extraFiles.length; i++) ...[
            Card(
              child: ListTile(
                title: Text(_extraFiles[i].name, maxLines: 1, overflow: TextOverflow.ellipsis),
                subtitle: const Text('Optional attachment'),
                trailing: IconButton(
                  tooltip: 'Remove',
                  onPressed: _busy
                      ? null
                      : () {
                          setState(() {
                            _extraFiles.removeAt(i);
                          });
                        },
                  icon: const Icon(Icons.delete_outline, color: AppColors.error),
                ),
              ),
            ),
            const SizedBox(height: 8),
          ],
          OutlinedButton.icon(
            onPressed: _busy ? null : _pickExtra,
            icon: const Icon(Icons.attach_file),
            label: const Text('Add optional file'),
          ),
          if (_progress != null) ...[
            const SizedBox(height: 12),
            Text(_progress!, style: const TextStyle(color: AppColors.muted)),
            const SizedBox(height: 8),
            const LinearProgressIndicator(),
          ],
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: const TextStyle(color: AppColors.error)),
          ],
          const SizedBox(height: 16),
          FilledButton(
            onPressed: _busy ? null : _submit,
            child: Text(_busy ? 'Submitting…' : 'Submit request'),
          ),
          const SizedBox(height: 20),
        ],
      ),
    );
  }
}

class _RequirementSlot extends StatelessWidget {
  const _RequirementSlot({
    required this.requirement,
    required this.selected,
    required this.enabled,
    required this.onUpload,
    required this.onClear,
  });

  final DocumentRequirement requirement;
  final _PickedFile? selected;
  final bool enabled;
  final VoidCallback onUpload;
  final VoidCallback onClear;

  @override
  Widget build(BuildContext context) {
    final ready = selected != null;
    return Card(
      color: ready ? const Color(0xFFF0FDF4) : AppColors.surface,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 12, 8, 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    requirement.description,
                    style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.navy),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: requirement.isMandatory
                        ? AppColors.warning.withValues(alpha: 0.12)
                        : AppColors.softBlue,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    requirement.isMandatory ? 'Required' : 'Optional',
                    style: TextStyle(
                      color: requirement.isMandatory ? AppColors.warning : AppColors.navyMid,
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (ready) ...[
              Text(selected!.name, maxLines: 1, overflow: TextOverflow.ellipsis),
              const SizedBox(height: 4),
              const Text('Ready to upload', style: TextStyle(color: AppColors.success, fontSize: 12)),
              const SizedBox(height: 8),
              Row(
                children: [
                  TextButton.icon(
                    onPressed: enabled ? onUpload : null,
                    icon: const Icon(Icons.swap_horiz, size: 18),
                    label: const Text('Replace'),
                  ),
                  TextButton.icon(
                    onPressed: enabled ? onClear : null,
                    icon: const Icon(Icons.delete_outline, size: 18, color: AppColors.error),
                    label: const Text('Remove', style: TextStyle(color: AppColors.error)),
                  ),
                ],
              ),
            ] else
              OutlinedButton.icon(
                onPressed: enabled ? onUpload : null,
                icon: const Icon(Icons.upload_file),
                label: const Text('Upload file'),
              ),
          ],
        ),
      ),
    );
  }
}
