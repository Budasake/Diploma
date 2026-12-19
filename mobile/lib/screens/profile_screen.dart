import 'package:material_ui/material_ui.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:provider/provider.dart';

import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../state/session.dart';
import '../widgets/common.dart';

class _ProfileData {
  _ProfileData(this.courses, this.submitted, this.average, this.progress);

  final List<Course> courses;
  final int submitted;
  final double? average; // returned grades, scaled to 10
  final Map<int, double> progress; // course id → mastered share 0..1
}

/// Figma screen 08 · Профайл
class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  Future<_ProfileData> _load(BuildContext context) async {
    final api = context.api;
    final courses = await api.courses();
    final labs = (await Future.wait(courses.map((c) => api.labs(c.id).catchError((_) => <Lab>[])))).expand((l) => l).toList();
    final graded = labs.where((l) => l.mySubmission?.returned == true && l.mySubmission?.score != null).toList();
    final progress = <int, double>{};
    await Future.wait(courses.map((c) async {
      try {
        final p = await api.progress(c.id);
        progress[c.id] = p.terms == 0 ? 0 : p.mastered / p.terms;
      } catch (_) {
        progress[c.id] = 0;
      }
    }));
    return _ProfileData(
      courses,
      labs.where((l) => l.mySubmission != null).length,
      graded.isEmpty ? null : graded.map((l) => l.mySubmission!.score! / l.maxScore * 10).reduce((a, b) => a + b) / graded.length,
      progress,
    );
  }

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    final user = session.user;
    if (user == null) return const SizedBox.shrink();
    return SafeArea(
      child: AsyncView<_ProfileData>(
        load: () => _load(context),
        builder: (context, data, reload) => RefreshIndicator(
          onRefresh: reload,
          child: ListView(padding: const EdgeInsets.fromLTRB(20, 16, 20, 24), children: [
            Text('Профайл', style: display(26)),
            const SizedBox(height: 16),
            AppCard(
              radius: 18,
              padding: const EdgeInsets.all(16),
              child: Row(children: [
                CircleAvatar(
                  radius: 30,
                  backgroundColor: AppColors.primary,
                  child: Text(user.initials, style: display(22, color: Colors.white)),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(user.fullName, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
                    Muted(user.email, size: 13, maxLines: 1),
                    const SizedBox(height: 6),
                    Wrap(spacing: 6, children: [
                      const Pill('Оюутан', bg: AppColors.primarySoft, fg: AppColors.primarySoftFg),
                      if (user.organizationShort != null) Pill(user.organizationShort!),
                    ]),
                  ]),
                ),
              ]),
            ),
            const SizedBox(height: 14),
            Row(children: [
              _StatBox(icon: LucideIcons.graduationCap, value: '${data.courses.length}', label: 'Хичээл', bg: AppColors.primarySoft, fg: AppColors.primarySoftFg),
              const SizedBox(width: 10),
              _StatBox(icon: LucideIcons.flaskConical, value: '${data.submitted}', label: 'Илгээсэн ажил', bg: AppColors.tealSoft, fg: AppColors.teal),
              const SizedBox(width: 10),
              _StatBox(
                icon: LucideIcons.award,
                value: data.average == null ? '—' : data.average!.toStringAsFixed(1),
                label: 'Дундаж дүн',
                bg: AppColors.greenSoft,
                fg: AppColors.green,
              ),
            ]),
            const SizedBox(height: 14),
            AppCard(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('Миний ахиц', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 15)),
                const SizedBox(height: 12),
                if (data.courses.isEmpty) const Muted('Хичээлд нэгдсэний дараа энд харагдана.', size: 13),
                for (final (i, c) in data.courses.indexed) ...[
                  _ProgressRow(title: c.title, value: data.progress[c.id] ?? 0, color: i.isEven ? AppColors.primary : AppColors.teal),
                  const SizedBox(height: 12),
                ],
                const Muted('Флэшкартаар сайн цээжилсэн нэр томьёоны хувь', size: 11),
              ]),
            ),
            const SizedBox(height: 14),
            AppCard(
              padding: EdgeInsets.zero,
              child: Column(children: [
                _SettingRow(icon: LucideIcons.bell, label: 'Мэдэгдэл', value: 'Хугацаа, дүн'),
                const Divider(height: 1, color: AppColors.border),
                _SettingRow(icon: LucideIcons.lock, label: 'Нууц үг солих'),
                const Divider(height: 1, color: AppColors.border),
                _SettingRow(icon: LucideIcons.eye, label: 'Харагдах байдал', value: 'Цайвар'),
              ]),
            ),
            const SizedBox(height: 16),
            OutlinedButton(
              onPressed: () => session.logout(),
              style: OutlinedButton.styleFrom(
                foregroundColor: AppColors.red,
                side: BorderSide(color: AppColors.red.withValues(alpha: 0.35)),
              ),
              child: const Text('Гарах'),
            ),
          ]),
        ),
      ),
    );
  }
}

class _StatBox extends StatelessWidget {
  const _StatBox({required this.icon, required this.value, required this.label, required this.bg, required this.fg});

  final IconData icon;
  final String value;
  final String label;
  final Color bg;
  final Color fg;

  @override
  Widget build(BuildContext context) => Expanded(
        child: AppCard(
          padding: const EdgeInsets.all(12),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            IconBox(icon, size: 32, radius: 10, bg: bg, fg: fg),
            const SizedBox(height: 6),
            Text(value, style: display(20)),
            Muted(label, size: 11, maxLines: 1),
          ]),
        ),
      );
}

class _ProgressRow extends StatelessWidget {
  const _ProgressRow({required this.title, required this.value, required this.color});

  final String title;
  final double value;
  final Color color;

  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13))),
          Text('${(value * 100).round()}%', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: color)),
        ]),
        const SizedBox(height: 6),
        ClipRRect(
          borderRadius: BorderRadius.circular(999),
          child: LinearProgressIndicator(value: value, minHeight: 8, backgroundColor: AppColors.surface2, color: color),
        ),
      ]);
}

class _SettingRow extends StatelessWidget {
  const _SettingRow({required this.icon, required this.label, this.value});

  final IconData icon;
  final String label;
  final String? value;

  @override
  Widget build(BuildContext context) => InkWell(
        onTap: () => showMessage(context, 'Энэ тохиргоо удахгүй нэмэгдэнэ.'),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 13, 14, 13),
          child: Row(children: [
            Icon(icon, size: 18, color: AppColors.muted),
            const SizedBox(width: 12),
            Expanded(child: Text(label, style: const TextStyle(fontWeight: FontWeight.w500))),
            if (value != null) Muted(value!, size: 13),
            const SizedBox(width: 4),
            const Icon(LucideIcons.chevronRight, size: 16, color: AppColors.muted),
          ]),
        ),
      );
}
