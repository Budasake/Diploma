import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/common.dart';
import 'chat_tab.dart';
import 'flashcards_tab.dart';
import 'labs_tab.dart';
import 'materials_tab.dart';

/// One course: header + tabs Материал / AI чат / Даалгавар / Карт (Figma «CourseTab»).
class CourseScreen extends StatelessWidget {
  const CourseScreen({super.key, required this.courseId, this.initialTab = 0});

  final int courseId;
  final int initialTab;

  @override
  Widget build(BuildContext context) => Scaffold(
        body: AsyncView<Course>(
          load: () => context.api.course(courseId),
          builder: (context, course, _) => DefaultTabController(
            length: 4,
            initialIndex: initialTab.clamp(0, 3),
            child: Column(children: [
              CourseHeader(course: course),
              Expanded(
                child: TabBarView(children: [
                  MaterialsTab(course: course),
                  ChatTab(course: course),
                  LabsTab(course: course),
                  FlashcardsTab(course: course),
                ]),
              ),
            ]),
          ),
        ),
      );
}

class CourseHeader extends StatelessWidget {
  const CourseHeader({super.key, required this.course});

  final Course course;

  @override
  Widget build(BuildContext context) => Container(
        decoration: const BoxDecoration(
          color: AppColors.surface,
          border: Border(bottom: BorderSide(color: AppColors.border)),
        ),
        child: SafeArea(
          bottom: false,
          child: Column(children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
              child: Row(children: [
                BackSquare(onTap: () => context.canPop() ? context.pop() : context.go('/courses')),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(course.title, maxLines: 1, overflow: TextOverflow.ellipsis, style: display(16, weight: FontWeight.w700)),
                    Muted(
                      [
                        if (course.code != null) course.code!,
                        if (course.currentWeek != null) '${course.currentWeek}-р 7 хоног',
                      ].join(' · '),
                    ),
                  ]),
                ),
              ]),
            ),
            const TabBar(
              isScrollable: false,
              labelColor: AppColors.primarySoftFg,
              unselectedLabelColor: AppColors.muted,
              indicatorColor: AppColors.primary,
              indicatorSize: TabBarIndicatorSize.label,
              dividerColor: Colors.transparent,
              labelPadding: EdgeInsets.zero,
              labelStyle: TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
              tabs: [Tab(text: 'Материал'), Tab(text: 'AI чат'), Tab(text: 'Даалгавар'), Tab(text: 'Карт')],
            ),
          ]),
        ),
      );
}

/// The square «←» button from the Figma header.
class BackSquare extends StatelessWidget {
  const BackSquare({super.key, required this.onTap});

  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Tooltip(
        message: 'Буцах',
        child: Material(
          color: AppColors.surface2,
          borderRadius: BorderRadius.circular(12),
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: onTap,
            child: const SizedBox(width: 40, height: 40, child: Icon(LucideIcons.arrowLeft, size: 20)),
          ),
        ),
      );
}
