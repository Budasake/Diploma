import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../core/format.dart';
import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/common.dart';
import 'course_screen.dart';
import 'labs_tab.dart';
import 'materials_tab.dart';

/// A file chosen to send.
class PickedFile {
  PickedFile(this.name, this.bytes);

  final String name;
  final Uint8List bytes;
}

/// Figma screen 06 · Лабораторийн ажил — илгээх.
class LabDetailScreen extends StatefulWidget {
  const LabDetailScreen({super.key, required this.courseId, required this.labId});

  final int courseId;
  final int labId;

  @override
  State<LabDetailScreen> createState() => _LabDetailScreenState();
}

class _LabDetailScreenState extends State<LabDetailScreen> {
  Key _reloadKey = UniqueKey();

  @override
  Widget build(BuildContext context) => Scaffold(
        body: AsyncView<(Lab, Course)>(
          key: _reloadKey,
          load: () async {
            final api = context.api;
            final results = await Future.wait([api.lab(widget.courseId, widget.labId), api.course(widget.courseId)]);
            return (results[0] as Lab, results[1] as Course);
          },
          builder: (context, data, _) {
            final (lab, course) = data;
            return Column(children: [
              _Header(lab: lab, course: course),
              Expanded(
                child: _Body(
                  lab: lab,
                  onSubmitted: () => setState(() => _reloadKey = UniqueKey()),
                ),
              ),
            ]);
          },
        ),
      );
}

class _Header extends StatelessWidget {
  const _Header({required this.lab, required this.course});

  final Lab lab;
  final Course course;

  @override
  Widget build(BuildContext context) => Container(
        decoration: const BoxDecoration(
          color: AppColors.surface,
          border: Border(bottom: BorderSide(color: AppColors.border)),
        ),
        child: SafeArea(
          bottom: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
            child: Row(children: [
              BackSquare(onTap: () => context.canPop() ? context.pop() : context.go('/course/${course.id}?tab=2')),
              const SizedBox(width: 12),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(lab.title, maxLines: 1, overflow: TextOverflow.ellipsis, style: display(16, weight: FontWeight.w700)),
                  Muted(course.title, maxLines: 1),
                ]),
              ),
            ]),
          ),
        ),
      );
}

class _Body extends StatefulWidget {
  const _Body({required this.lab, required this.onSubmitted});

  final Lab lab;
  final VoidCallback onSubmitted;

  @override
  State<_Body> createState() => _BodyState();
}

class _BodyState extends State<_Body> {
  PickedFile? _file;
  bool _busy = false;

  Future<void> _pickFile() async {
    final files = await FilePicker.pickFiles(type: FileType.custom, allowedExtensions: const ['pdf', 'docx']);
    if (files.isEmpty) return;
    final f = files.single;
    final bytes = await f.readAsBytes();
    setState(() => _file = PickedFile(f.name, bytes));
  }

  /// The server takes PDF / DOCX only, so a photo is wrapped into a one-page PDF.
  Future<void> _takePhoto() async {
    final photo = await ImagePicker().pickImage(source: ImageSource.camera, imageQuality: 80, maxWidth: 2000);
    if (photo == null) return;
    final image = pw.MemoryImage(await photo.readAsBytes());
    final doc = pw.Document()
      ..addPage(pw.Page(
        pageFormat: PdfPageFormat.a4,
        build: (_) => pw.Center(child: pw.Image(image, fit: pw.BoxFit.contain)),
      ));
    final bytes = await doc.save();
    final stamp = DateTime.now();
    setState(() => _file = PickedFile('zurag_${dayMonth(stamp)}_${hourMinute(stamp).replaceAll(':', '')}.pdf', bytes));
  }

  Future<void> _submit() async {
    final file = _file;
    if (file == null) return;
    setState(() => _busy = true);
    try {
      await context.api.upload(
        '/courses/${widget.lab.courseId}/labs/${widget.lab.id}/submission',
        bytes: file.bytes,
        filename: file.name,
      );
      if (!mounted) return;
      showMessage(context, 'Ажил илгээгдлээ.');
      widget.onSubmitted();
    } catch (e) {
      if (mounted) showMessage(context, errorMessage(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final lab = widget.lab;
    final sub = lab.mySubmission;
    final due = lab.dueAt;
    return ListView(padding: const EdgeInsets.all(16), children: [
      AppCard(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            _Stat('Хугацаа', due == null ? 'Хугацаагүй' : dateTime(due), due == null ? AppColors.foreground : AppColors.amber),
            const SizedBox(width: 10),
            _Stat('Үлдсэн', due == null ? '—' : timeLeft(due).replaceAll(' үлдсэн', ''), lab.isPastDue ? AppColors.red : AppColors.amber),
            const SizedBox(width: 10),
            _Stat('Оноо', '${lab.maxScore}', AppColors.foreground),
          ]),
          const SizedBox(height: 12),
          Text(
            (lab.instructions ?? '').isNotEmpty
                ? lab.instructions!
                : 'Даалгаврын файлыг уншаад, тайлангаа PDF эсвэл DOCX хэлбэрээр илгээнэ үү. Багш дүгнэхээс өмнө дахин илгээж болно.',
            style: const TextStyle(fontSize: 13, color: AppColors.muted, height: 1.45),
          ),
        ]),
      ),
      if (lab.materialId != null) ...[
        const SizedBox(height: 14),
        const SectionLabel('Даалгавар'),
        AppCard(
          padding: const EdgeInsets.all(12),
          onTap: () => openMaterial(context, lab.courseId, lab.materialId!, lab.materialFilename ?? lab.title,
              isPdf: (lab.materialFilename ?? '').toLowerCase().endsWith('.pdf')),
          child: Row(children: [
            IconBox(KindStyle.of(lab.kind).icon, bg: KindStyle.of(lab.kind).bg, fg: KindStyle.of(lab.kind).fg),
            const SizedBox(width: 12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(lab.materialFilename ?? lab.title,
                    maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600)),
                const Muted('Дарж нээж унших'),
              ]),
            ),
            const Icon(LucideIcons.chevronRight, size: 18, color: AppColors.muted),
          ]),
        ),
      ],
      const SizedBox(height: 14),
      const SectionLabel('Миний ажил'),
      if (sub != null) ...[
        AppCard(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              const Icon(LucideIcons.fileText, size: 18, color: AppColors.primarySoftFg),
              const SizedBox(width: 10),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(sub.filename, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w500)),
                  Muted('${fileSize(sub.sizeBytes)} · ${dateTime(sub.submittedAt)} · ${sub.attempt}-р оролдлого'),
                ]),
              ),
            ]),
            const SizedBox(height: 10),
            Wrap(spacing: 6, runSpacing: 6, children: statusPills(lab)),
            if (sub.returned && (sub.feedback ?? '').isNotEmpty) ...[
              const SizedBox(height: 10),
              Text('Багшийн санал: «${sub.feedback}»', style: const TextStyle(fontSize: 13, height: 1.4)),
            ],
          ]),
        ),
        const SizedBox(height: 12),
      ],
      if (lab.canSubmit) ...[
        _UploadArea(onFile: _pickFile, onCamera: _takePhoto, replacing: sub != null),
        if (_file != null) ...[
          const SizedBox(height: 12),
          AppCard(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            child: Row(children: [
              const Icon(LucideIcons.fileText, size: 18, color: AppColors.primarySoftFg),
              const SizedBox(width: 10),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(_file!.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w500)),
                  Muted(fileSize(_file!.bytes.length)),
                ]),
              ),
              IconButton(
                tooltip: 'Хасах',
                icon: const Icon(LucideIcons.x, size: 18, color: AppColors.muted),
                onPressed: () => setState(() => _file = null),
              ),
            ]),
          ),
        ],
        const SizedBox(height: 16),
        FilledButton(
          onPressed: _file == null || _busy ? null : _submit,
          child: _busy
              ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
              : Text(sub == null ? 'Илгээх' : 'Дахин илгээх'),
        ),
      ] else if (sub == null)
        const AppCard(child: Muted('Илгээх хугацаа дууссан.', size: 14)),
    ]);
  }
}

class _Stat extends StatelessWidget {
  const _Stat(this.label, this.value, this.color);

  final String label;
  final String value;
  final Color color;

  @override
  Widget build(BuildContext context) => Expanded(
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
          decoration: BoxDecoration(color: AppColors.surface2, borderRadius: BorderRadius.circular(10)),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Muted(label, size: 11),
            const SizedBox(height: 2),
            Text(value, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14, color: color)),
          ]),
        ),
      );
}

/// Dashed «choose a file» area with Файл / Камер buttons.
class _UploadArea extends StatelessWidget {
  const _UploadArea({required this.onFile, required this.onCamera, required this.replacing});

  final VoidCallback onFile;
  final VoidCallback onCamera;
  final bool replacing;

  @override
  Widget build(BuildContext context) => CustomPaint(
        painter: _DashedBorder(),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
          decoration: BoxDecoration(
            color: AppColors.primarySoft.withValues(alpha: 0.4),
            borderRadius: BorderRadius.circular(16),
          ),
          child: Column(children: [
            const Icon(LucideIcons.fileUp, size: 28, color: AppColors.primarySoftFg),
            const SizedBox(height: 8),
            Text(replacing ? 'Шинэ файлаар солих' : 'Файл эсвэл зураг сонгох', style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 2),
            const Muted('PDF, DOCX · зургийг PDF болгоно · 50 MB хүртэл'),
            const SizedBox(height: 12),
            Wrap(spacing: 8, children: [
              _PickButton(icon: LucideIcons.fileText, label: 'Файл', onTap: onFile),
              _PickButton(icon: LucideIcons.camera, label: 'Камер', onTap: onCamera),
            ]),
          ]),
        ),
      );
}

class _PickButton extends StatelessWidget {
  const _PickButton({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => OutlinedButton.icon(
        onPressed: onTap,
        style: OutlinedButton.styleFrom(minimumSize: const Size(0, 40), shape: const StadiumBorder()),
        icon: Icon(icon, size: 16),
        label: Text(label, style: const TextStyle(fontSize: 13)),
      );
}

class _DashedBorder extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = AppColors.primary.withValues(alpha: 0.45)
      ..strokeWidth = 1.5
      ..style = PaintingStyle.stroke;
    final path = Path()..addRRect(RRect.fromRectAndRadius(Offset.zero & size, const Radius.circular(16)));
    for (final metric in path.computeMetrics()) {
      for (double d = 0; d < metric.length; d += 10) {
        canvas.drawPath(metric.extractPath(d, d + 6), paint);
      }
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
