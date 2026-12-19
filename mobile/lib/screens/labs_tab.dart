import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../core/format.dart';
import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/common.dart';

/// Figma screen 05 · Даалгавар: labs and бие даалт with deadline, status and grade.
class LabsTab extends StatefulWidget {
  const LabsTab({super.key, required this.course});

  final Course course;

  @override
  State<LabsTab> createState() => _LabsTabState();
}

class _LabsTabState extends State<LabsTab> with AutomaticKeepAliveClientMixin {
  String? _kind; // null = all
  Key _reloadKey = UniqueKey();

  @override
  bool get wantKeepAlive => true;

  Future<void> _open(Lab lab) async {
    await context.push('/course/${widget.course.id}/lab/${lab.id}');
    if (mounted) setState(() => _reloadKey = UniqueKey()); // status may have changed
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    return AsyncView<List<Lab>>(
      key: _reloadKey,
      load: () => context.api.labs(widget.course.id),
      builder: (context, labs, reload) {
        final shown = labs.where((l) => _kind == null || l.kind == _kind).toList()
          ..sort((a, b) => (b.week ?? 0).compareTo(a.week ?? 0));
        return RefreshIndicator(
          onRefresh: reload,
          child: ListView(padding: const EdgeInsets.all(16), children: [
            Wrap(spacing: 8, children: [
              for (final (label, kind) in const [('Бүгд', null), ('Лаборатори', 'lab'), ('Бие даалт', 'assignment')])
                ChoiceChip(
                  label: Text(label),
                  selected: _kind == kind,
                  showCheckmark: false,
                  onSelected: (_) => setState(() => _kind = kind),
                  selectedColor: AppColors.foreground,
                  backgroundColor: AppColors.surface,
                  side: const BorderSide(color: AppColors.border),
                  shape: const StadiumBorder(),
                  labelStyle: TextStyle(
                    fontWeight: FontWeight.w600,
                    color: _kind == kind ? Colors.white : AppColors.foreground,
                  ),
                ),
            ]),
            const SizedBox(height: 12),
            if (shown.isEmpty)
              const EmptyState(icon: LucideIcons.clipboardList, title: 'Даалгавар алга', text: 'Багш нийтлэхэд энд харагдана.'),
            for (final lab in shown) ...[
              WorkCard(lab: lab, onTap: () => _open(lab)),
              const SizedBox(height: 12),
            ],
          ]),
        );
      },
    );
  }
}

/// One lab / бие даалт card.
class WorkCard extends StatelessWidget {
  const WorkCard({super.key, required this.lab, required this.onTap});

  final Lab lab;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final style = KindStyle.of(lab.kind);
    final sub = lab.mySubmission;
    final urgent = sub == null && lab.dueAt != null && !lab.isPastDue && lab.dueAt!.difference(DateTime.now()).inDays < 3;
    final subtitle = [
      if (lab.week != null) '${lab.week}-р 7 хоног' else if (lab.dueAt == null) 'Хугацаагүй',
      '${lab.maxScore} оноо',
    ].join(' · ');
    return AppCard(
      onTap: onTap,
      borderColor: urgent ? AppColors.primary.withValues(alpha: 0.5) : null,
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          IconBox(style.icon, bg: style.bg, fg: style.fg),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(lab.title, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15)),
              Muted(subtitle),
            ]),
          ),
          const Icon(LucideIcons.chevronRight, size: 18, color: AppColors.muted),
        ]),
        const SizedBox(height: 10),
        Wrap(spacing: 6, runSpacing: 6, children: statusPills(lab)),
        if (sub?.returned == true && (sub!.feedback ?? '').isNotEmpty) ...[
          const SizedBox(height: 8),
          Text('Багшийн санал: «${sub.feedback}»', style: const TextStyle(fontSize: 13, color: AppColors.muted, height: 1.4)),
        ],
      ]),
    );
  }
}

/// Status labels shared by the list and the detail screen.
List<Widget> statusPills(Lab lab) {
  final sub = lab.mySubmission;
  if (sub != null && sub.returned) {
    final score = sub.score == null ? '—' : sub.score!.toStringAsFixed(sub.score! % 1 == 0 ? 0 : 1);
    return [Pill('Дүн: $score / ${lab.maxScore}', bg: AppColors.greenSoft, fg: AppColors.green, icon: LucideIcons.award)];
  }
  if (sub != null) {
    return [
      const Pill('Илгээсэн', bg: AppColors.primarySoft, fg: AppColors.primarySoftFg, icon: LucideIcons.check),
      if (sub.isLate) const Pill('Хоцорсон', bg: AppColors.amberSoft, fg: AppColors.red),
      const Pill('Багш шалгаж байна'),
    ];
  }
  final due = lab.dueAt;
  return [
    if (due == null)
      const Pill('Хугацаагүй', icon: LucideIcons.clock)
    else if (lab.isPastDue)
      Pill('${dateTime(due)} · Хугацаа дууссан', bg: AppColors.amberSoft, fg: AppColors.red, icon: LucideIcons.clock)
    else
      Pill('${dateTime(due)} · ${timeLeft(due)}', bg: AppColors.amberSoft, fg: AppColors.amber, icon: LucideIcons.clock),
    const Pill('Илгээгээгүй'),
  ];
}
