import 'package:material_ui/material_ui.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../core/api.dart';
import '../core/theme.dart';

// Small building blocks that match the Figma components.

/// Rounded square with an icon (Figma «IconBox»).
class IconBox extends StatelessWidget {
  const IconBox(this.icon, {super.key, this.size = 40, this.bg = AppColors.primarySoft, this.fg = AppColors.primarySoftFg, this.radius = 12});

  final IconData icon;
  final double size;
  final Color bg;
  final Color fg;
  final double radius;

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(radius)),
        child: Icon(icon, size: size / 2, color: fg),
      );
}

/// Small rounded label, e.g. "Илгээсэн" (Figma «Pill»).
class Pill extends StatelessWidget {
  const Pill(this.text, {super.key, this.bg = AppColors.surface2, this.fg = AppColors.muted, this.icon});

  final String text;
  final Color bg;
  final Color fg;
  final IconData? icon;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(999)),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          if (icon != null) ...[Icon(icon, size: 12, color: fg), const SizedBox(width: 4)],
          Flexible(
            child: Text(text,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: fg)),
          ),
        ]),
      );
}

/// White card with a light border.
class AppCard extends StatelessWidget {
  const AppCard({super.key, required this.child, this.padding = const EdgeInsets.all(14), this.onTap, this.borderColor, this.color, this.radius = 16});

  final Widget child;
  final EdgeInsets padding;
  final VoidCallback? onTap;
  final Color? borderColor;
  final Color? color;
  final double radius;

  @override
  Widget build(BuildContext context) => Material(
        color: color ?? AppColors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radius),
          side: BorderSide(color: borderColor ?? AppColors.border),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(onTap: onTap, child: Padding(padding: padding, child: child)),
      );
}

class SectionLabel extends StatelessWidget {
  const SectionLabel(this.text, {super.key, this.color = AppColors.muted});

  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 4, bottom: 8),
        child: Text(text, style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: color)),
      );
}

class Muted extends StatelessWidget {
  const Muted(this.text, {super.key, this.size = 12, this.maxLines});

  final String text;
  final double size;
  final int? maxLines;

  @override
  Widget build(BuildContext context) => Text(text,
      maxLines: maxLines,
      overflow: maxLines == null ? null : TextOverflow.ellipsis,
      style: TextStyle(fontSize: size, color: AppColors.muted));
}

/// Loads data once and shows a spinner, an error with «Дахин оролдох», or the result.
class AsyncView<T> extends StatefulWidget {
  const AsyncView({super.key, required this.load, required this.builder});

  final Future<T> Function() load;
  final Widget Function(BuildContext context, T data, Future<void> Function() reload) builder;

  @override
  State<AsyncView<T>> createState() => _AsyncViewState<T>();
}

class _AsyncViewState<T> extends State<AsyncView<T>> {
  late Future<T> _future = widget.load();

  Future<void> _reload() async {
    final next = widget.load();
    setState(() => _future = next);
    try {
      await next;
    } catch (_) {
      // FutureBuilder shows the error; the refresh spinner just stops.
    }
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<T>(
        future: _future,
        builder: (context, snap) {
          if (snap.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snap.hasError) {
            return ErrorRetry(error: snap.error!, onRetry: _reload);
          }
          return widget.builder(context, snap.data as T, _reload);
        },
      );
}

class ErrorRetry extends StatelessWidget {
  const ErrorRetry({super.key, required this.error, required this.onRetry});

  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const IconBox(LucideIcons.cloudOff, size: 52, bg: AppColors.surface2, fg: AppColors.muted),
            const SizedBox(height: 12),
            Text(errorMessage(error), textAlign: TextAlign.center),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(LucideIcons.rotateCcw, size: 16),
              label: const Text('Дахин оролдох'),
            ),
          ]),
        ),
      );
}

/// Shown when a list is empty.
class EmptyState extends StatelessWidget {
  const EmptyState({super.key, required this.icon, required this.title, this.text});

  final IconData icon;
  final String title;
  final String? text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 40, horizontal: 24),
        child: Column(children: [
          IconBox(icon, size: 52, bg: AppColors.surface2, fg: AppColors.muted),
          const SizedBox(height: 12),
          Text(title, textAlign: TextAlign.center, style: const TextStyle(fontWeight: FontWeight.w600)),
          if (text != null) ...[
            const SizedBox(height: 4),
            Text(text!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 13, color: AppColors.muted)),
          ],
        ]),
      );
}

String errorMessage(Object error) => error is ApiException ? error.message : 'Алдаа гарлаа. Дахин оролдоно уу.';

void showMessage(BuildContext context, String text) =>
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));

/// Icon + colours per material / work kind (same as the website).
class KindStyle {
  const KindStyle(this.label, this.icon, this.bg, this.fg);

  final String label;
  final IconData icon;
  final Color bg;
  final Color fg;

  static const lecture = KindStyle('Лекц', LucideIcons.presentation, AppColors.primarySoft, AppColors.primarySoftFg);
  static const lab = KindStyle('Лаборатори', LucideIcons.flaskConical, AppColors.tealSoft, AppColors.teal);
  static const assignment = KindStyle('Бие даалт', LucideIcons.clipboardList, AppColors.orangeSoft, AppColors.orange);
  static const book = KindStyle('Ном', LucideIcons.bookOpen, AppColors.violetSoft, AppColors.violet);

  static KindStyle of(String kind) => switch (kind) {
        'lab' => lab,
        'assignment' => assignment,
        'book' => book,
        _ => lecture,
      };
}
