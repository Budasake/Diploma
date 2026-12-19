import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:pdfrx/pdfrx.dart';

import '../core/repo.dart';
import '../core/theme.dart';
import '../widgets/common.dart';
import 'course_screen.dart';

/// Shows a course PDF inside the app, opened at [page] (from a citation chip).
class PdfScreen extends StatelessWidget {
  const PdfScreen({super.key, required this.courseId, required this.materialId, required this.title, this.page});

  final int courseId;
  final int materialId;
  final String title;
  final int? page;

  @override
  Widget build(BuildContext context) => Scaffold(
        body: Column(children: [
          Container(
            color: AppColors.surface,
            child: SafeArea(
              bottom: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
                child: Row(children: [
                  BackSquare(onTap: () => context.canPop() ? context.pop() : context.go('/course/$courseId')),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(title, maxLines: 1, overflow: TextOverflow.ellipsis, style: display(16, weight: FontWeight.w700)),
                      if (page != null) Muted('$page-р хуудас'),
                    ]),
                  ),
                ]),
              ),
            ),
          ),
          Expanded(
            // Download with the login cookie, then show the bytes.
            child: AsyncView<Uint8List>(
              load: () => context.api.bytes('/courses/$courseId/materials/$materialId/file'),
              builder: (context, bytes, _) => PdfViewer.data(
                bytes,
                sourceName: 'material-$materialId',
                initialPageNumber: page ?? 1,
                params: const PdfViewerParams(backgroundColor: AppColors.background),
              ),
            ),
          ),
        ]),
      );
}
