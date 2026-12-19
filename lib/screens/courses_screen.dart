import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:provider/provider.dart';

import '../core/format.dart';
import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../state/session.dart';
import '../widgets/common.dart';

/// Figma screen 02 · Миний хичээлүүд
class CoursesScreen extends StatelessWidget {
  const CoursesScreen({super.key});

  Future<(List<Course>, Deadline?)> _load(BuildContext context) async {
    final api = context.api;
    final now = DateTime.now();
    final results = await Future.wait([
      api.courses(),
      api.deadlines(now, now.add(const Duration(days: 30))).catchError((_) => <Deadline>[]),
    ]);
    final deadlines = (results[1] as List<Deadline>).where((d) => !d.submitted).toList();
    return (results[0] as List<Course>, deadlines.isEmpty ? null : deadlines.first);
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<Session>().user;
    return SafeArea(
      child: AsyncView<(List<Course>, Deadline?)>(
        load: () => _load(context),
        builder: (context, data, reload) {
          final (courses, next) = data;
          return RefreshIndicator(
            onRefresh: reload,
            child: ListView(padding: const EdgeInsets.fromLTRB(20, 16, 20, 24), children: [
              Muted('Сайн уу, ${user?.firstName ?? ''}', size: 14),
              const SizedBox(height: 2),
              Text('Миний хичээлүүд', style: display(26)),
              const SizedBox(height: 16),
              _JoinCard(onJoined: reload),
              const SizedBox(height: 20),
              SectionLabel('Хичээлүүд (${courses.length})'),
              if (courses.isEmpty)
                const EmptyState(
                  icon: LucideIcons.graduationCap,
                  title: 'Хичээл алга байна',
                  text: 'Багшаасаа нэгдэх код аваад дээр оруулна уу.',
                ),
              for (final (i, c) in courses.indexed) ...[
                _CourseCard(course: c, tint: i.isEven),
                const SizedBox(height: 12),
              ],
              if (next != null) ...[
                const SizedBox(height: 8),
                const SectionLabel('Ойрын хугацаа'),
                _NextDeadline(deadline: next),
              ],
            ]),
          );
        },
      ),
    );
  }
}

class _JoinCard extends StatefulWidget {
  const _JoinCard({required this.onJoined});

  final Future<void> Function() onJoined;

  @override
  State<_JoinCard> createState() => _JoinCardState();
}

class _JoinCardState extends State<_JoinCard> {
  final _code = TextEditingController();
  bool _busy = false;

  Future<void> _join() async {
    if (_code.text.trim().length < 4) {
      showMessage(context, 'Нэгдэх кодоо оруулна уу.');
      return;
    }
    setState(() => _busy = true);
    try {
      final course = await context.api.joinCourse(_code.text);
      if (!mounted) return;
      _code.clear();
      showMessage(context, '«${course.title}» хичээлд нэгдлээ.');
      await widget.onJoined();
    } catch (e) {
      if (mounted) showMessage(context, errorMessage(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(18)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('Шинэ хичээлд нэгдэх',
              style: TextStyle(fontWeight: FontWeight.w700, color: AppColors.primarySoftFg, fontSize: 15)),
          const SizedBox(height: 12),
          Row(children: [
            Expanded(
              child: TextField(
                controller: _code,
                textCapitalization: TextCapitalization.characters,
                onSubmitted: (_) => _join(),
                decoration: const InputDecoration(hintText: 'Нэгдэх код'),
              ),
            ),
            const SizedBox(width: 10),
            FilledButton.icon(
              onPressed: _busy ? null : _join,
              icon: const Icon(LucideIcons.plus, size: 18),
              label: const Text('Нэгдэх'),
            ),
          ]),
        ]),
      );
}

class _CourseCard extends StatelessWidget {
  const _CourseCard({required this.course, required this.tint});

  final Course course;
  final bool tint;

  @override
  Widget build(BuildContext context) => AppCard(
        onTap: () => context.push('/course/${course.id}'),
        padding: const EdgeInsets.all(16),
        child: Row(children: [
          IconBox(
            LucideIcons.graduationCap,
            size: 52,
            radius: 14,
            bg: tint ? AppColors.primarySoft : AppColors.tealSoft,
            fg: tint ? AppColors.primarySoftFg : AppColors.teal,
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(course.title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
              const SizedBox(height: 2),
              Muted([if (course.code != null) course.code!, course.teacherName].join(' · '), size: 13, maxLines: 1),
              if (course.currentWeek != null) ...[
                const SizedBox(height: 6),
                Pill('${course.currentWeek}-р 7 хоног · Одоо', bg: AppColors.primarySoft, fg: AppColors.primarySoftFg),
              ],
            ]),
          ),
          const Icon(LucideIcons.chevronRight, size: 20, color: AppColors.muted),
        ]),
      );
}

class _NextDeadline extends StatelessWidget {
  const _NextDeadline({required this.deadline});

  final Deadline deadline;

  @override
  Widget build(BuildContext context) => AppCard(
        color: AppColors.amberSoft,
        borderColor: AppColors.amberSoft,
        onTap: () => context.push('/course/${deadline.courseId}/lab/${deadline.labId}'),
        child: Row(children: [
          Icon(KindStyle.of(deadline.kind).icon, color: AppColors.amber),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(deadline.title, style: const TextStyle(fontWeight: FontWeight.w600)),
              Text('${dateTime(deadline.dueAt)} · ${timeLeft(deadline.dueAt)}',
                  style: const TextStyle(fontSize: 12, color: AppColors.amber)),
            ]),
          ),
        ]),
      );
}
