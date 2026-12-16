import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../pick_file.dart';
import '../session.dart';
import '../theme/app_theme.dart';

typedef SupportingFileSelector =
    Future<({List<int> bytes, String name})?> Function();

class _PickedFile {
  const _PickedFile({required this.name, required this.bytes});

  final String name;
  final List<int> bytes;
}

class NewRequestScreen extends StatefulWidget {
  const NewRequestScreen({
    super.key,
    required this.session,
    required this.documentType,
    this.selectFile,
  });

  final Session session;
  final DocumentType documentType;
  final SupportingFileSelector? selectFile;

  @override
  State<NewRequestScreen> createState() => _NewRequestScreenState();
}

class _NewRequestScreenState extends State<NewRequestScreen> {
  final _copies = TextEditingController(text: '1');
  final _purpose = TextEditingController();
  final Map<int, _PickedFile> _requirementFiles = {};
  final List<_PickedFile> _extraFiles = [];
  final Set<_PickedFile> _uploadedFiles = {};
  final Map<_PickedFile, String> _uploadErrors = {};
  int? _createdRequestId;
  String? _createdRequestNumber;
  _PickedFile? _uploadingFile;
  String? _error;
  bool _busy = false;
  String? _progress;

  @override
  void dispose() {
    _copies.dispose();
    _purpose.dispose();
    super.dispose();
  }

  List<DocumentRequirement> get _requirements =>
      widget.documentType.requirements;

  int get _mandatoryCount =>
      _requirements.where((item) => item.isMandatory).length;

  int get _mandatoryFilled => _requirements
      .where(
        (item) => item.isMandatory && _requirementFiles.containsKey(item.id),
      )
      .length;

  Future<({List<int> bytes, String name})?> _selectSupportingFile() =>
      widget.selectFile?.call() ?? pickSupportingFile();

  bool _isUploadedRequirement(int id) {
    final file = _requirementFiles[id];
    return file != null && _uploadedFiles.contains(file);
  }

  bool _isUploadingRequirement(int id) =>
      _uploadingFile == _requirementFiles[id];

  String? _requirementUploadError(int id) {
    final file = _requirementFiles[id];
    return file == null ? null : _uploadErrors[file];
  }

  Future<void> _pickForRequirement(DocumentRequirement requirement) async {
    try {
      final picked = await _selectSupportingFile();
      if (picked == null) {
        return;
      }
      setState(() {
        _requirementFiles[requirement.id] = _PickedFile(
          name: picked.name,
          bytes: picked.bytes,
        );
        _error = null;
      });
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    }
  }

  Future<void> _pickExtra() async {
    try {
      final picked = await _selectSupportingFile();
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
        .where(
          (item) => item.isMandatory && !_requirementFiles.containsKey(item.id),
        )
        .map((item) => item.description)
        .toList();
    if (missing.isNotEmpty) {
      setState(
        () =>
            _error = 'Upload required documents first: ${missing.join('; ')}.',
      );
      return;
    }

    setState(() {
      _error = null;
      _busy = true;
      _progress = _createdRequestId == null
          ? 'Creating request...'
          : 'Retrying failed uploads...';
    });
    try {
      if (_createdRequestId == null) {
        final created = await widget.session.client().createRequest(
          documentTypeId: widget.documentType.id,
          copies: copies,
          purpose: _purpose.text.trim(),
        );
        _createdRequestId = created.id;
        _createdRequestNumber = created.requestNumber;
      }

      final uploads = <({_PickedFile file, int? requirementId})>[
        for (final entry in _requirementFiles.entries)
          (file: entry.value, requirementId: entry.key),
        for (final file in _extraFiles) (file: file, requirementId: null),
      ];
      final pendingUploads = uploads
          .where((item) => !_uploadedFiles.contains(item.file))
          .toList();

      for (var index = 0; index < pendingUploads.length; index++) {
        final item = pendingUploads[index];
        setState(() {
          _uploadingFile = item.file;
          _progress =
              'Uploading ${index + 1} of ${pendingUploads.length}: ${item.file.name}';
        });
        try {
          await widget.session.client().uploadAttachment(
            requestId: _createdRequestId!,
            bytes: item.file.bytes,
            filename: item.file.name,
            requirementId: item.requirementId,
          );
          _uploadedFiles.add(item.file);
          _uploadErrors.remove(item.file);
        } on ApiException catch (error) {
          _uploadErrors[item.file] = error.message;
        } finally {
          if (mounted) {
            setState(() => _uploadingFile = null);
          }
        }
      }

      final failedCount = uploads
          .where((item) => !_uploadedFiles.contains(item.file))
          .length;
      if (failedCount > 0) {
        final requestLabel = _createdRequestNumber ?? '#$_createdRequestId';
        final previousUploads = uploads.length - failedCount;
        setState(() {
          _error =
              'Request $requestLabel was created, but $failedCount attachment'
              '${failedCount == 1 ? '' : 's'} could not be uploaded. '
              '${previousUploads > 0 ? '$previousUploads successful upload${previousUploads == 1 ? '' : 's'} were kept. ' : ''}'
              'Retry the failed uploads without submitting another request.';
        });
        return;
      }

      if (mounted) {
        Navigator.of(context).pop(true);
      }
    } on ApiException catch (error) {
      setState(() {
        _error = _createdRequestId == null
            ? error.message
            : 'Request ${_createdRequestNumber ?? '#$_createdRequestId'} was created. ${error.message}';
      });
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
          Text(
            type.name,
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(color: AppColors.navy),
          ),
          if (type.guidelines.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(
              type.guidelines,
              style: const TextStyle(color: AppColors.muted),
            ),
          ],
          const SizedBox(height: 16),
          TextField(
            controller: _copies,
            enabled: _createdRequestId == null && !_busy,
            decoration: const InputDecoration(
              labelText: 'Number of copies',
              border: OutlineInputBorder(),
            ),
            keyboardType: TextInputType.number,
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _purpose,
            enabled: _createdRequestId == null && !_busy,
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
            style: Theme.of(
              context,
            ).textTheme.titleMedium?.copyWith(color: AppColors.navy),
          ),
          const SizedBox(height: 4),
          Text(
            _mandatoryCount == 0
                ? 'No required documents are configured for this type. You may still add optional files.'
                : '$_mandatoryFilled of $_mandatoryCount required documents selected.',
            style: TextStyle(
              color: _mandatoryFilled >= _mandatoryCount
                  ? AppColors.success
                  : AppColors.warning,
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
                uploaded: _isUploadedRequirement(requirement.id),
                uploading: _isUploadingRequirement(requirement.id),
                error: _requirementUploadError(requirement.id),
                enabled: !_busy,
                onUpload: () => _pickForRequirement(requirement),
                onClear: () {
                  setState(() {
                    final removed = _requirementFiles.remove(requirement.id);
                    if (removed != null) {
                      _uploadErrors.remove(removed);
                    }
                  });
                },
              ),
              const SizedBox(height: 8),
            ],
          const SizedBox(height: 8),
          Text(
            'Additional files (optional)',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: 4),
          const Text(
            'PDF, Word, JPEG, or PNG. 4 MB maximum per file.',
            style: TextStyle(color: AppColors.muted, fontSize: 12),
          ),
          const SizedBox(height: 8),
          for (var i = 0; i < _extraFiles.length; i++) ...[
            Card(
              child: ListTile(
                title: Text(
                  _extraFiles[i].name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                subtitle: Text(
                  _uploadErrors.containsKey(_extraFiles[i])
                      ? 'Upload failed: ${_uploadErrors[_extraFiles[i]]}'
                      : _uploadedFiles.contains(_extraFiles[i])
                      ? 'Uploaded successfully'
                      : _uploadingFile == _extraFiles[i]
                      ? 'Uploading...'
                      : 'Ready to upload',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: _uploadErrors.containsKey(_extraFiles[i])
                        ? AppColors.error
                        : _uploadedFiles.contains(_extraFiles[i])
                        ? AppColors.success
                        : AppColors.muted,
                  ),
                ),
                trailing: IconButton(
                  tooltip: 'Remove',
                  onPressed: _busy || _uploadedFiles.contains(_extraFiles[i])
                      ? null
                      : () {
                          setState(() {
                            final removed = _extraFiles.removeAt(i);
                            _uploadErrors.remove(removed);
                          });
                        },
                  icon: const Icon(
                    Icons.delete_outline,
                    color: AppColors.error,
                  ),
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
            child: Text(
              _busy
                  ? 'Submitting...'
                  : _createdRequestId == null
                  ? 'Submit request'
                  : 'Retry uploads',
            ),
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
    required this.uploaded,
    required this.uploading,
    required this.error,
    required this.enabled,
    required this.onUpload,
    required this.onClear,
  });

  final DocumentRequirement requirement;
  final _PickedFile? selected;
  final bool uploaded;
  final bool uploading;
  final String? error;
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
                    style: const TextStyle(
                      fontWeight: FontWeight.w600,
                      color: AppColors.navy,
                    ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 3,
                  ),
                  decoration: BoxDecoration(
                    color: requirement.isMandatory
                        ? AppColors.warning.withValues(alpha: 0.12)
                        : AppColors.softBlue,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    requirement.isMandatory ? 'Required' : 'Optional',
                    style: TextStyle(
                      color: requirement.isMandatory
                          ? AppColors.warning
                          : AppColors.navyMid,
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (ready) ...[
              Text(
                selected!.name,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 4),
              Text(
                error != null
                    ? 'Upload failed: $error'
                    : uploaded
                    ? 'Uploaded successfully'
                    : uploading
                    ? 'Uploading...'
                    : 'Ready to upload',
                style: TextStyle(
                  color: error != null
                      ? AppColors.error
                      : uploaded
                      ? AppColors.success
                      : AppColors.muted,
                  fontSize: 12,
                ),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  TextButton.icon(
                    onPressed: enabled ? onUpload : null,
                    icon: const Icon(Icons.swap_horiz, size: 18),
                    label: const Text('Replace'),
                  ),
                  if (!uploaded)
                    TextButton.icon(
                      onPressed: enabled ? onClear : null,
                      icon: const Icon(
                        Icons.delete_outline,
                        size: 18,
                        color: AppColors.error,
                      ),
                      label: const Text(
                        'Remove',
                        style: TextStyle(color: AppColors.error),
                      ),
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
