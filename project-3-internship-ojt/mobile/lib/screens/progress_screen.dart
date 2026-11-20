import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_client.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/status_badge.dart';
import '../widgets/valex_widgets.dart';

class ProgressScreen extends StatefulWidget {
  const ProgressScreen({super.key});

  @override
  State<ProgressScreen> createState() => _ProgressScreenState();
}

class _ProgressScreenState extends State<ProgressScreen> {
  List<dynamic> rows = [];
  bool loading = true;
  String? error;

  final _comments = TextEditingController();
  int technical = 4;
  int communication = 4;
  int professionalism = 4;
  int teamwork = 4;
  int adaptability = 4;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _comments.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      rows = await context.read<AppState>().ojt.progress();
    } on ApiException catch (e) {
      error = e.message;
    } catch (e) {
      error = e.toString();
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> _evaluate(int placementId) async {
    try {
      await context.read<AppState>().ojt.submitEvaluation(
            placementId: placementId,
            technical: technical,
            communication: communication,
            professionalism: professionalism,
            teamwork: teamwork,
            adaptability: adaptability,
            comments: _comments.text.trim(),
          );
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Evaluation submitted.')),
        );
      }
      await _load();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
      }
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
            title: 'Validated hours & progress',
            subtitle: user.isSupervisor
                ? 'Track intern hour completion and submit evaluations.'
                : 'Only approved attendance hours count toward your total.',
          ),
          if (rows.isEmpty)
            const EmptyNote(message: 'No placement progress available.'),
          ...rows.map((raw) {
            final row = raw as Map<String, dynamic>;
            final progress = (row['progress_percent'] as num?)?.toDouble() ?? 0;
            final placementId = row['placement_id'] as int;
            final hasEval = row['has_evaluation'] == true;
            final status = '${row['status']}';
            return Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: ValexCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${row['intern']} · ${row['organization']}',
                            style: const TextStyle(
                              fontWeight: FontWeight.w600,
                              color: AppColors.ink,
                            ),
                          ),
                        ),
                        StatusBadge(status: status),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Text(
                      'Validated ${row['validated_hours']} / ${row['required_hours']} hrs'
                      ' · Remaining ${row['remaining_hours']}',
                      style: const TextStyle(color: AppColors.muted, fontSize: 13),
                    ),
                    const SizedBox(height: 10),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(999),
                      child: LinearProgressIndicator(
                        value: (progress / 100).clamp(0, 1),
                        minHeight: 8,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      '${progress.toStringAsFixed(1)}%',
                      style: const TextStyle(
                        fontWeight: FontWeight.w600,
                        color: AppColors.accent,
                      ),
                    ),
                    if (user.isSupervisor && !hasEval) ...[
                      const Divider(height: 28),
                      const Text(
                        'Submit evaluation',
                        style: TextStyle(
                          fontWeight: FontWeight.w600,
                          color: AppColors.ink,
                        ),
                      ),
                      const SizedBox(height: 8),
                      _RatingRow(
                        label: 'Technical',
                        value: technical,
                        onChanged: (v) => setState(() => technical = v),
                      ),
                      _RatingRow(
                        label: 'Communication',
                        value: communication,
                        onChanged: (v) => setState(() => communication = v),
                      ),
                      _RatingRow(
                        label: 'Professionalism',
                        value: professionalism,
                        onChanged: (v) => setState(() => professionalism = v),
                      ),
                      _RatingRow(
                        label: 'Teamwork',
                        value: teamwork,
                        onChanged: (v) => setState(() => teamwork = v),
                      ),
                      _RatingRow(
                        label: 'Adaptability',
                        value: adaptability,
                        onChanged: (v) => setState(() => adaptability = v),
                      ),
                      const SizedBox(height: 8),
                      TextField(
                        controller: _comments,
                        maxLines: 3,
                        decoration: const InputDecoration(labelText: 'Comments'),
                      ),
                      const SizedBox(height: 12),
                      FilledButton(
                        onPressed: () => _evaluate(placementId),
                        child: const Text('Save evaluation'),
                      ),
                    ],
                    if (hasEval)
                      const Padding(
                        padding: EdgeInsets.only(top: 12),
                        child: StatusBadge(
                          status: 'approved',
                          label: 'Evaluation on file',
                        ),
                      ),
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

class _RatingRow extends StatelessWidget {
  const _RatingRow({
    required this.label,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final int value;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        SizedBox(
          width: 120,
          child: Text(
            label,
            style: const TextStyle(fontSize: 13, color: AppColors.muted),
          ),
        ),
        Expanded(
          child: Slider(
            value: value.toDouble(),
            min: 1,
            max: 5,
            divisions: 4,
            label: '$value',
            onChanged: (v) => onChanged(v.round()),
          ),
        ),
        Text(
          '$value',
          style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.ink),
        ),
      ],
    );
  }
}
