import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../core/format.dart';
import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/common.dart';

/// Figma screen 09 · Хугацаа: this week's strip + deadlines of all courses by day.
class DeadlinesScreen extends StatelessWidget {
  const DeadlinesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final now = DateTime.now();
    final today = startOfDay(now);
    final weekStart = startOfWeek(now);
    final nextWeek = weekStart.add(const Duration(days: 7));
    return SafeArea(
      child: AsyncView<List<Deadline>>(
        load: () => context.api.deadlines(today, weekStart.add(const Duration(days: 28))),
        builder: (context, all, reload) {
          final upcoming = all.where((d) => !d.dueAt.isBefore(today)).toList();
          final soon = upcoming.where((d) => !d.submitted && d.dueAt.difference(now).inDays < 7).length;
          final todayItems = upcoming.where((d) => startOfDay(d.dueAt) == today).toList();
          final thisWeek = upcoming.where((d) => startOfDay(d.dueAt).isAfter(today) && d.dueAt.isBefore(nextWeek)).toList();
          final later = upcoming.where((d) => !d.dueAt.isBefore(nextWeek)).toList();

          // Group the rest of this week by day: "Ням · 12.14".
          final byDay = <DateTime, List<Deadline>>{};
          for (final d in thisWeek) {
            byDay.putIfAbsent(startOfDay(d.dueAt), () => []).add(d);
          }

          return RefreshIndicator(
            onRefresh: reload,
            child: ListView(padding: const EdgeInsets.fromLTRB(20, 16, 20, 24), children: [
              Row(children: [
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('Хугацаа', style: display(26)),
                    Muted('${now.month}-р сар · ${dayMonth(weekStart)} – ${dayMonth(nextWeek.subtract(const Duration(days: 1)))}', size: 13),
                  ]),
                ),
                if (soon > 0) Pill('$soon удахгүй', bg: AppColors.amberSoft, fg: AppColors.amber, icon: LucideIcons.clock),
              ]),
              const SizedBox(height: 14),
              _WeekStrip(weekStart: weekStart, today: today, items: all),
              const SizedBox(height: 16),
              if (upcoming.isEmpty)
                const EmptyState(icon: LucideIcons.calendarClock, title: 'Ойрын хугацаа алга', text: 'Ирэх 4 долоо хоногт хугацаатай ажил алга байна.'),
              if (todayItems.isNotEmpty) ...[
                const SectionLabel('Өнөөдөр', color: AppColors.foreground),
                for (final d in todayItems) _DeadlineItem(d),
              ],
              for (final day in byDay.keys) ...[
                SectionLabel('${weekdayLong[day.weekday - 1]} · ${dayMonth(day)}'),
                for (final d in byDay[day]!) _DeadlineItem(d),
              ],
              if (later.isNotEmpty) ...[
                const SectionLabel('Дараа 7 хоногуудад'),
                for (final d in later) _DeadlineItem(d, showDate: true),
              ],
            ]),
          );
        },
      ),
    );
  }
}

class _WeekStrip extends StatelessWidget {
  const _WeekStrip({required this.weekStart, required this.today, required this.items});

  final DateTime weekStart;
  final DateTime today;
  final List<Deadline> items;

  @override
  Widget build(BuildContext context) => AppCard(
        radius: 18,
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
        child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
          for (var i = 0; i < 7; i++)
            Builder(builder: (context) {
              final day = weekStart.add(Duration(days: i));
              final isToday = day == today;
              final count = items.where((d) => startOfDay(d.dueAt) == day).length;
              return Container(
                width: 42,
                padding: const EdgeInsets.symmetric(vertical: 6),
                decoration: BoxDecoration(
                  color: isToday ? AppColors.primary : Colors.transparent,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Column(children: [
                  Text(weekdayShort[i], style: TextStyle(fontSize: 11, fontWeight: FontWeight.w500, color: isToday ? Colors.white : AppColors.muted)),
                  Text('${day.day}', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: isToday ? Colors.white : AppColors.foreground)),
                  SizedBox(
                    height: 6,
                    child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                      for (var k = 0; k < count.clamp(0, 3); k++)
                        Container(
                          width: 5,
                          height: 5,
                          margin: const EdgeInsets.symmetric(horizontal: 1.5),
                          decoration: BoxDecoration(shape: BoxShape.circle, color: isToday ? Colors.white : AppColors.amber),
                        ),
                    ]),
                  ),
                ]),
              );
            }),
        ]),
      );
}

class _DeadlineItem extends StatelessWidget {
  const _DeadlineItem(this.d, {this.showDate = false});

  final Deadline d;
  final bool showDate;

  @override
  Widget build(BuildContext context) {
    final style = KindStyle.of(d.kind);
    final urgent = !d.submitted && d.dueAt.difference(DateTime.now()).inHours < 24;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: AppCard(
        padding: const EdgeInsets.all(12),
        borderColor: urgent ? AppColors.amber.withValues(alpha: 0.5) : null,
        onTap: () => context.push('/course/${d.courseId}/lab/${d.labId}'),
        child: Row(children: [
          Container(
            width: 56,
            height: 52,
            decoration: BoxDecoration(color: urgent ? AppColors.amberSoft : AppColors.surface2, borderRadius: BorderRadius.circular(12)),
            child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
              Text(showDate ? dayMonth(d.dueAt) : hourMinute(d.dueAt),
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14, color: urgent ? AppColors.amber : AppColors.foreground)),
              Text(weekdayLong[d.dueAt.weekday - 1], style: TextStyle(fontSize: 10, color: urgent ? AppColors.amber : AppColors.muted)),
            ]),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Icon(style.icon, size: 14, color: style.fg),
                const SizedBox(width: 6),
                Expanded(child: Text(d.title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600))),
              ]),
              Muted(d.courseTitle, maxLines: 1),
              const SizedBox(height: 4),
              if (d.submitted)
                const Pill('Илгээсэн', bg: AppColors.greenSoft, fg: AppColors.green, icon: LucideIcons.check)
              else if (urgent)
                Pill('Илгээгээгүй · ${timeLeft(d.dueAt)}', bg: AppColors.amberSoft, fg: AppColors.amber, icon: LucideIcons.clock)
              else
                const Pill('Илгээгээгүй'),
            ]),
          ),
          const Icon(LucideIcons.chevronRight, size: 16, color: AppColors.muted),
        ]),
      ),
    );
  }
}
