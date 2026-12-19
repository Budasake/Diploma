import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../core/format.dart';
import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/common.dart';

/// Figma screen 03 · Материал: week by week, «Лекц» and «Лаборатори» in separate boxes.
class MaterialsTab extends StatefulWidget {
  const MaterialsTab({super.key, required this.course});

  final Course course;

  @override
  State<MaterialsTab> createState() => _MaterialsTabState();
}

class _MaterialsTabState extends State<MaterialsTab> with AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final course = widget.course;
    return AsyncView<List<CourseMaterial>>(
      load: () => context.api.materials(course.id),
      builder: (context, materials, reload) {
        if (materials.isEmpty) {
          return const EmptyState(icon: LucideIcons.bookOpen, title: 'Материал алга', text: 'Багш материал нийтлэхэд энд харагдана.');
        }
        final byWeek = <int, List<CourseMaterial>>{};
        for (final m in materials.where((m) => m.week != null && m.kind != 'book')) {
          byWeek.putIfAbsent(m.week!, () => []).add(m);
        }
        final weeks = byWeek.keys.toList()..sort((a, b) => b.compareTo(a)); // newest first
        final books = materials.where((m) => m.kind == 'book').toList();
        final other = materials.where((m) => m.week == null && m.kind != 'book').toList();

        return RefreshIndicator(
          onRefresh: reload,
          child: ListView(padding: const EdgeInsets.all(16), children: [
            for (final w in weeks) ...[
              _WeekHeader(course: course, week: w),
              for (final kind in const ['lecture', 'lab', 'assignment'])
                if (byWeek[w]!.any((m) => m.kind == kind))
                  _KindBox(course: course, kind: kind, items: byWeek[w]!.where((m) => m.kind == kind).toList()),
              const SizedBox(height: 8),
            ],
            if (books.isNotEmpty) ...[
              const SectionLabel('Ном, гарын авлага', color: AppColors.foreground),
              _KindBox(course: course, kind: 'book', items: books),
            ],
            if (other.isNotEmpty) ...[
              const SectionLabel('Бусад', color: AppColors.foreground),
              _KindBox(course: course, kind: 'lecture', items: other),
            ],
          ]),
        );
      },
    );
  }
}

class _WeekHeader extends StatelessWidget {
  const _WeekHeader({required this.course, required this.week});

  final Course course;
  final int week;

  @override
  Widget build(BuildContext context) {
    final range = course.weekRange(week);
    return Padding(
      padding: const EdgeInsets.only(top: 4, bottom: 10),
      child: Row(children: [
        Text('$week-р 7 хоног', style: display(18, weight: FontWeight.w700)),
        if (course.currentWeek == week) ...[
          const SizedBox(width: 8),
          const Pill('Одоо', bg: AppColors.primary, fg: Colors.white),
        ],
        if (range != null) ...[
          const SizedBox(width: 8),
          Muted('${dayMonth(range.$1)} – ${dayMonth(range.$2)}'),
        ],
      ]),
    );
  }
}

/// A box with a tinted header (kind + count) and its files.
class _KindBox extends StatelessWidget {
  const _KindBox({required this.course, required this.kind, required this.items});

  final Course course;
  final String kind;
  final List<CourseMaterial> items;

  @override
  Widget build(BuildContext context) {
    final style = KindStyle.of(kind);
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(children: [
        Container(
          color: style.bg,
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
          child: Row(children: [
            Icon(style.icon, size: 15, color: style.fg),
            const SizedBox(width: 6),
            Expanded(child: Text(style.label, style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: style.fg))),
            Text('${items.length}', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: style.fg)),
          ]),
        ),
        for (final m in items) MaterialRow(course: course, material: m),
      ]),
    );
  }
}

/// Figma «MaterialRow»: icon, title, meta, chevron.
class MaterialRow extends StatelessWidget {
  const MaterialRow({super.key, required this.course, required this.material});

  final Course course;
  final CourseMaterial material;

  @override
  Widget build(BuildContext context) {
    final style = KindStyle.of(material.kind);
    final meta = [
      material.fileType.toUpperCase(),
      fileSize(material.sizeBytes),
      if (material.pageCount != null) '${material.pageCount} х.',
    ].join(' · ');
    return InkWell(
      onTap: () => openMaterial(context, course.id, material.id, material.title, isPdf: material.isPdf),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        child: Row(children: [
          IconBox(style.icon, bg: style.bg, fg: style.fg),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(material.title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15)),
              Muted(meta),
            ]),
          ),
          const Icon(LucideIcons.chevronRight, size: 18, color: AppColors.muted),
        ]),
      ),
    );
  }
}

/// Opens a PDF in the app viewer (optionally at a page). DOCX files cannot be shown.
void openMaterial(BuildContext context, int courseId, int materialId, String title, {bool isPdf = true, int? page}) {
  if (!isPdf) {
    showMessage(context, 'Аппад зөвхөн PDF файл нээгдэнэ. Энэ файлыг вэб хувилбараас татна уу.');
    return;
  }
  final query = Uri(queryParameters: {'title': title, if (page != null) 'page': '$page'}).query;
  context.push('/course/$courseId/material/$materialId?$query');
}
