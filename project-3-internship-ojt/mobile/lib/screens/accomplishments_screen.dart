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
      items = await state.ojt
          .accomplishments(status: user.isSupervisor ? 'pending' : null);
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
    if (placementId == null ||
        _title.text.trim().isEmpty ||
        _narrative.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('Title, narrative, and placement are required.')),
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
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(e.message)));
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
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(e.message)));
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
          SoftBanner(
            icon: Icons.assignment_rounded,
            title: user.isSupervisor ? 'Review queue' : 'Submit today’s work',
            subtitle: user.isSupervisor
                ? '${items.length} waiting for validation'
                : 'Add a clear title, narrative, and optional attachment.',
          ),
          if (user.isIntern) ...[
            ValexCard(
              title: 'New accomplishment',
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  LabeledField(
                    label: 'Placement',
                    child: DropdownButtonFormField<int>(
                      // Long organization names must ellipsize, not overflow.
                      isExpanded: true,
                      initialValue: placementId,
                      items: placements
                          .map(
                            (p) => DropdownMenuItem(
                              value: (p as Map)['id'] as int,
                              child: Text('${p['organization_name']}'),
                            ),
                          )
                          .toList(),
                      onChanged: (v) => setState(() => placementId = v),
                      decoration: const InputDecoration(
                        hintText: 'Select placement',
                        prefixIcon: Icon(Icons.work_outline_rounded),
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),
                  LabeledField(
                    label: 'Title',
                    child: TextField(
                      controller: _title,
                      decoration: const InputDecoration(
                        hintText: 'What did you work on?',
                        prefixIcon: Icon(Icons.title_rounded),
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),
                  LabeledField(
                    label: 'Narrative',
                    child: TextField(
                      controller: _narrative,
                      maxLines: 4,
                      decoration: const InputDecoration(
                        hintText: 'Describe today’s activities',
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: _pickFile,
                    icon: Icon(
                      fileName == null
                          ? Icons.attach_file_rounded
                          : Icons.check_circle_outline,
                      color: fileName == null ? null : AppColors.success,
                    ),
                    label: Text(fileName ?? 'Attach supporting file'),
                  ),
                  const SizedBox(height: 12),
                  FilledButton(
                    onPressed: acting ? null : _submit,
                    child: Text(acting ? 'Submitting…' : 'Submit report'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
          ],
          SectionLabel(user.isSupervisor
              ? 'Pending accomplishments'
              : 'My accomplishments'),
          if (items.isEmpty)
            const EmptyNote(
              message: 'No accomplishments yet.',
              icon: Icons.description_outlined,
            ),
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
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Text(
                            '${item['title']}',
                            style: const TextStyle(
                              fontWeight: FontWeight.w700,
                              color: AppColors.text,
                              fontSize: 15,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        StatusBadge(status: status),
                      ],
                    ),
                    const SizedBox(height: 8),
                    MetaChip(
                        icon: Icons.calendar_today_outlined,
                        label: '${item['date']}'),
                    const SizedBox(height: 10),
                    Text(
                      '${item['narrative']}',
                      maxLines: 3,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                          fontSize: 13, height: 1.4, color: AppColors.text),
                    ),
                    if (user.isSupervisor && status == 'pending') ...[
                      const SizedBox(height: 14),
                      Row(
                        children: [
                          Expanded(
                            child: FilledButton(
                              onPressed: acting
                                  ? null
                                  : () =>
                                      _review(item['id'] as int, 'approved'),
                              child: const Text('Approve'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: OutlinedButton(
                              onPressed: acting
                                  ? null
                                  : () =>
                                      _review(item['id'] as int, 'rejected'),
                              style: AppButtons.dangerOutline,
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
