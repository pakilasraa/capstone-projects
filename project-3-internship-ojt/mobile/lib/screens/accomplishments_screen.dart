import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_client.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/status_badge.dart';
import '../widgets/valex_widgets.dart';

class AccomplishmentsScreen extends StatefulWidget {
  const AccomplishmentsScreen({super.key});

  @override
  State<AccomplishmentsScreen> createState() => _AccomplishmentsScreenState();
}

class _AccomplishmentsScreenState extends State<AccomplishmentsScreen> {
  List<dynamic> items = [];
  List<dynamic> placements = [];
  bool loading = true;
  String? error;
  bool acting = false;

  final _title = TextEditingController();
  final _narrative = TextEditingController();
  int? placementId;
  String? filePath;
  String? fileName;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _title.dispose();
    _narrative.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final state = context.read<AppState>();
      final user = state.user!;
      placements = await state.ojt.placements();
      items = await state.ojt.accomplishments(status: user.isSupervisor ? 'pending' : null);
      if (placements.isNotEmpty) {
        placementId ??= (placements.first as Map)['id'] as int;
      }
    } on ApiException catch (e) {
      error = e.message;
    } catch (e) {
      error = e.toString();
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> _pickFile() async {
    final result = await FilePicker.platform.pickFiles();
    if (result != null && result.files.single.path != null) {
      setState(() {
        filePath = result.files.single.path;
        fileName = result.files.single.name;
      });
    }
  }

  Future<void> _submit() async {
    if (placementId == null || _title.text.trim().isEmpty || _narrative.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Title, narrative, and placement are required.')),
      );
      return;
    }
    setState(() => acting = true);
    try {
      await context.read<AppState>().ojt.createAccomplishment(
            placementId: placementId!,
            title: _title.text.trim(),
            narrative: _narrative.text.trim(),
            filePath: filePath,
            fileName: fileName,
          );
      _title.clear();
      _narrative.clear();
      filePath = null;
      fileName = null;
      await _load();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
      }
    } finally {
      if (mounted) setState(() => acting = false);
    }
  }

  Future<void> _review(int id, String status) async {
    setState(() => acting = true);
    try {
      await context.read<AppState>().ojt.reviewAccomplishment(id, status);
      await _load();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
      }
    } finally {
      if (mounted) setState(() => acting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AppState>().user!;
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error != null) return ErrorState(message: error!, onRetry: _load);

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          PageHeader(
            title: user.isSupervisor ? 'Accomplishment queue' : 'Daily reports',
            subtitle: user.isSupervisor
                ? 'Review pending activity reports and attachments.'
                : 'Submit narratives and supporting files for supervisor validation.',
          ),
          if (user.isIntern) ...[
            ValexCard(
              title: 'New accomplishment',
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  DropdownButtonFormField<int>(
                    value: placementId,
                    items: placements
                        .map(
                          (p) => DropdownMenuItem(
                            value: (p as Map)['id'] as int,
                            child: Text('${p['organization_name']}'),
                          ),
                        )
                        .toList(),
                    onChanged: (v) => setState(() => placementId = v),
                    decoration: const InputDecoration(labelText: 'Placement'),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _title,
                    decoration: const InputDecoration(labelText: 'Title'),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _narrative,
                    maxLines: 4,
                    decoration: const InputDecoration(labelText: 'Narrative'),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: _pickFile,
                    icon: const Icon(Icons.attach_file_rounded),
                    label: Text(fileName ?? 'Attach supporting file'),
                  ),
                  const SizedBox(height: 12),
                  FilledButton(
                    onPressed: acting ? null : _submit,
                    child: const Text('Submit report'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
          ],
          Text(
            user.isSupervisor ? 'Pending accomplishments' : 'My accomplishments',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w600,
                  color: AppColors.ink,
                ),
          ),
          const SizedBox(height: 10),
          if (items.isEmpty)
            const EmptyNote(message: 'No accomplishments yet.'),
          ...items.map((raw) {
            final item = raw as Map<String, dynamic>;
            final status = '${item['status']}';
            return Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: ValexCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${item['title']}',
                            style: const TextStyle(
                              fontWeight: FontWeight.w600,
                              color: AppColors.ink,
                            ),
                          ),
                        ),
                        StatusBadge(status: status),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      '${item['date']}',
                      style: const TextStyle(color: AppColors.muted, fontSize: 12),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      '${item['narrative']}',
                      maxLines: 3,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 13),
                    ),
                    if (user.isSupervisor && status == 'pending') ...[
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: FilledButton(
                              onPressed: acting
                                  ? null
                                  : () => _review(item['id'] as int, 'approved'),
                              child: const Text('Approve'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: OutlinedButton(
                              onPressed: acting
                                  ? null
                                  : () => _review(item['id'] as int, 'rejected'),
                              style: OutlinedButton.styleFrom(
                                foregroundColor: AppColors.error,
                                side: const BorderSide(color: AppColors.error),
                              ),
                              child: const Text('Reject'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}
