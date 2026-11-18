import 'package:flutter/material.dart';

import '../api/api_exception.dart';
import '../models.dart';
import '../pick_file.dart';
import '../session.dart';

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
  String? _fileName;
  List<int>? _fileBytes;
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _copies.dispose();
    _purpose.dispose();
    super.dispose();
  }

  Future<void> _pickFile() async {
    try {
      final picked = await pickSupportingFile();
      if (picked == null) {
        return;
      }
      setState(() {
        _fileName = picked.name;
        _fileBytes = picked.bytes;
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
    setState(() {
      _error = null;
      _busy = true;
    });
    try {
      final created = await widget.session.client().createRequest(
            documentTypeId: widget.documentType.id,
            copies: copies,
            purpose: _purpose.text.trim(),
          );
      if (_fileBytes != null && _fileName != null) {
        await widget.session.client().uploadAttachment(
              requestId: created.id,
              bytes: _fileBytes!,
              filename: _fileName!,
            );
      }
      if (mounted) {
        Navigator.of(context).pop(true);
      }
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
    final type = widget.documentType;
    return Scaffold(
      appBar: AppBar(title: Text('Request ${type.code}')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          Text(type.name, style: Theme.of(context).textTheme.titleLarge),
          if (type.guidelines.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(type.guidelines),
          ],
          if (type.requirements.isNotEmpty) ...[
            const SizedBox(height: 12),
            Text('Requirements', style: Theme.of(context).textTheme.titleSmall),
            for (final item in type.requirements)
              Text(item.isMandatory ? '• ${item.description} (required)' : '• ${item.description}'),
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
          const SizedBox(height: 12),
          OutlinedButton(
            onPressed: _busy ? null : _pickFile,
            child: Text(_fileName == null ? 'Add a supporting file (optional)' : 'File: $_fileName'),
          ),
          const SizedBox(height: 4),
          const Text('PDF, Word, JPEG, or PNG. 5 MB maximum.'),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          const SizedBox(height: 16),
          FilledButton(
            onPressed: _busy ? null : _submit,
            child: Text(_busy ? 'Submitting…' : 'Submit request'),
          ),
        ],
      ),
    );
  }
}
