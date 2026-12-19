import 'dart:math';

import 'package:material_ui/material_ui.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/common.dart';

/// Figma screen 07 · Флэшкарт. «Мэдэж байна» moves a card up a Leitner box,
/// «Дахин» sends it back to box 1 (the server decides when it comes back).
class FlashcardsTab extends StatefulWidget {
  const FlashcardsTab({super.key, required this.course});

  final Course course;

  @override
  State<FlashcardsTab> createState() => _FlashcardsTabState();
}

class _FlashcardsTabState extends State<FlashcardsTab> with AutomaticKeepAliveClientMixin {
  Key _reloadKey = UniqueKey();

  @override
  bool get wantKeepAlive => true;

  Future<List<Flashcard>> _load() async {
    final json = await context.api.get('/courses/${widget.course.id}/flashcards') as Map<String, dynamic>;
    return (json['cards'] as List).map((j) => Flashcard.fromJson(j as Map<String, dynamic>)).toList();
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    return AsyncView<List<Flashcard>>(
      key: _reloadKey,
      load: _load,
      builder: (context, cards, _) => _Deck(
        courseId: widget.course.id,
        cards: cards,
        onRestart: () => setState(() => _reloadKey = UniqueKey()),
      ),
    );
  }
}

class _Deck extends StatefulWidget {
  const _Deck({required this.courseId, required this.cards, required this.onRestart});

  final int courseId;
  final List<Flashcard> cards;
  final VoidCallback onRestart;

  @override
  State<_Deck> createState() => _DeckState();
}

class _DeckState extends State<_Deck> {
  int _index = 0;
  int _known = 0;
  bool _flipped = false;
  bool _busy = false;

  Future<void> _answer(bool known) async {
    final card = widget.cards[_index];
    setState(() => _busy = true);
    try {
      await context.api.post('/courses/${widget.courseId}/flashcards/${card.termId}/review', {'known': known});
      setState(() {
        if (known) _known++;
        _index++;
        _flipped = false;
      });
    } catch (e) {
      if (mounted) showMessage(context, errorMessage(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final cards = widget.cards;
    if (cards.isEmpty) {
      return const EmptyState(
        icon: LucideIcons.layers,
        title: 'Өнөөдөр давтах карт алга',
        text: 'Багш нэр томьёо баталгаажуулахад эсвэл давтах өдөр болоход энд гарна.',
      );
    }
    if (_index >= cards.length) {
      return EmptyState(
        icon: LucideIcons.circleCheck,
        title: 'Өнөөдрийн давталт дууслаа!',
        text: '${cards.length} картаас $_known-ыг мэдэж байна. Дараагийн давтах өдөр карт дахин гарна.',
      );
    }
    final card = cards[_index];
    final progress = (_index) / cards.length;
    return ListView(padding: const EdgeInsets.all(16), children: [
      Row(children: [
        const Expanded(child: Text('Өнөөдөр давтах карт', style: TextStyle(fontWeight: FontWeight.w600))),
        Text('${_index + 1} / ${cards.length}', style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.primarySoftFg)),
      ]),
      const SizedBox(height: 8),
      ClipRRect(
        borderRadius: BorderRadius.circular(999),
        child: LinearProgressIndicator(value: progress, minHeight: 8, backgroundColor: AppColors.surface2, color: AppColors.primary),
      ),
      const SizedBox(height: 16),
      Semantics(
        button: true,
        label: _flipped ? 'Тодорхойлолт. Дарж нэр томьёог харах' : 'Нэр томьёо. Дарж тайлбарыг харах',
        child: GestureDetector(
          onTap: () => setState(() => _flipped = !_flipped),
          child: TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: _flipped ? 1 : 0),
            duration: const Duration(milliseconds: 300),
            builder: (context, t, _) {
              final angle = t * pi;
              final showBack = t > 0.5;
              return Transform(
                alignment: Alignment.center,
                transform: Matrix4.identity()
                  ..setEntry(3, 2, 0.001)
                  ..rotateY(angle),
                child: Transform(
                  alignment: Alignment.center,
                  transform: Matrix4.identity()..rotateY(showBack ? pi : 0),
                  child: _CardFace(card: card, back: showBack),
                ),
              );
            },
          ),
        ),
      ),
      const SizedBox(height: 12),
      Center(
        child: Muted(
          '${card.box == null ? 'Шинэ карт' : 'Хайрцаг ${card.box} / 5'} · ${card.filename.replaceFirst(RegExp(r'\.(pdf|docx)$'), '')}'
          '${card.page == null ? '' : ' · х.${card.page}'}',
        ),
      ),
      const SizedBox(height: 16),
      Row(children: [
        Expanded(child: OutlinedButton(onPressed: _busy ? null : () => _answer(false), child: const Text('Дахин'))),
        const SizedBox(width: 10),
        Expanded(child: FilledButton(onPressed: _busy ? null : () => _answer(true), child: const Text('Мэдэж байна'))),
      ]),
    ]);
  }
}

class _CardFace extends StatelessWidget {
  const _CardFace({required this.card, required this.back});

  final Flashcard card;
  final bool back;

  @override
  Widget build(BuildContext context) => Container(
        height: 340,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 28),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(24),
          border: Border.all(color: AppColors.border),
          boxShadow: const [BoxShadow(color: Color(0x1F1F4599), blurRadius: 24, offset: Offset(0, 8))],
        ),
        child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
          Pill(back ? 'Тайлбар' : 'Нэр томьёо', bg: AppColors.primarySoft, fg: AppColors.primarySoftFg, icon: LucideIcons.layers),
          const SizedBox(height: 16),
          Flexible(
            child: SingleChildScrollView(
              child: Text(
                back ? card.definition : card.term,
                textAlign: TextAlign.center,
                style: back ? const TextStyle(fontSize: 16, height: 1.5) : display(26),
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Pill('Дарж эргүүлэх', icon: LucideIcons.rotateCcw),
        ]),
      );
}
