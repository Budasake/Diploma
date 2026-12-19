import 'package:material_ui/material_ui.dart';
import 'package:gpt_markdown/gpt_markdown.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../core/api.dart';
import '../core/repo.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../widgets/common.dart';
import 'materials_tab.dart';

/// One chat bubble.
class ChatMessage {
  ChatMessage.user(this.text) : fromUser = true;
  ChatMessage.assistant() : fromUser = false, text = '';

  final bool fromUser;
  String text;
  List<Citation> citations = [];
  bool streaming = false;
  bool failed = false;
}

/// Figma screen 04 · AI чат. The answer streams in piece by piece (SSE) and carries
/// citation chips that open the PDF at the cited page.
class ChatTab extends StatefulWidget {
  const ChatTab({super.key, required this.course});

  final Course course;

  @override
  State<ChatTab> createState() => _ChatTabState();
}

class _ChatTabState extends State<ChatTab> with AutomaticKeepAliveClientMixin {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  final _messages = <ChatMessage>[];
  List<String> _suggestions = [];
  int? _conversationId;
  bool _busy = false;

  @override
  bool get wantKeepAlive => true;

  @override
  void dispose() {
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _toBottom() => WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) {
          _scroll.animateTo(_scroll.position.maxScrollExtent, duration: const Duration(milliseconds: 200), curve: Curves.easeOut);
        }
      });

  Future<void> _ask(String question) async {
    question = question.trim();
    if (question.isEmpty || _busy) return;
    final answer = ChatMessage.assistant()..streaming = true;
    setState(() {
      _busy = true;
      _suggestions = [];
      _messages
        ..add(ChatMessage.user(question))
        ..add(answer);
      _input.clear();
    });
    _toBottom();
    try {
      final events = context.api.stream('/courses/${widget.course.id}/chat', {
        'message': question,
        if (_conversationId != null) 'conversation_id': _conversationId,
      });
      await for (final e in events) {
        // The course screen was closed: leaving the loop cancels the stream.
        if (!mounted) return;
        switch (e.event) {
          case 'meta':
            _conversationId = e.data['conversation_id'] as int?;
          case 'delta':
            setState(() => answer.text += e.data['text'] as String);
            _toBottom();
          case 'done':
            final message = e.data['message'] as Map<String, dynamic>;
            setState(() {
              answer.text = message['content'] as String;
              answer.citations = ((message['citations'] as List?) ?? [])
                  .map((c) => Citation.fromJson(c as Map<String, dynamic>))
                  .toList();
              _suggestions = ((e.data['suggestions'] as List?) ?? []).cast<String>();
            });
          case 'error':
            throw ApiException(500, (e.data['detail'] as String?) ?? 'error');
        }
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        answer.failed = true;
        if (answer.text.isEmpty) answer.text = errorMessage(e);
      });
    } finally {
      if (mounted) {
        setState(() {
          answer.streaming = false;
          _busy = false;
        });
        _toBottom();
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    return Column(children: [
      Expanded(
        child: _messages.isEmpty
            ? _Welcome(onAsk: _ask)
            : ListView(controller: _scroll, padding: const EdgeInsets.all(16), children: [
                for (final m in _messages) m.fromUser ? _UserBubble(m.text) : _AnswerBubble(course: widget.course, message: m),
                if (_suggestions.isNotEmpty) ...[
                  const SizedBox(height: 4),
                  const SectionLabel('Дараа нь асуух'),
                  for (final s in _suggestions) _SuggestionButton(text: s, onTap: () => _ask(s)),
                ],
              ]),
      ),
      _InputBar(controller: _input, busy: _busy, onSend: () => _ask(_input.text)),
    ]);
  }
}

class _Welcome extends StatelessWidget {
  const _Welcome({required this.onAsk});

  final ValueChanged<String> onAsk;

  @override
  Widget build(BuildContext context) => ListView(padding: const EdgeInsets.all(24), children: [
        const SizedBox(height: 24),
        const Center(child: IconBox(LucideIcons.sparkles, size: 56, radius: 16)),
        const SizedBox(height: 14),
        Center(child: Text('Хичээлээсээ асуугаарай', style: display(20, weight: FontWeight.w700))),
        const SizedBox(height: 6),
        const Center(
          child: Text('Хариулт багшийн материалаас, хуудасны эх сурвалжтай ирнэ.',
              textAlign: TextAlign.center, style: TextStyle(color: AppColors.muted)),
        ),
        const SizedBox(height: 20),
        for (final q in const ['Энэ 7 хоногийн лекцийн хураангуй', 'Сорил өгөөч'])
          _SuggestionButton(text: q, onTap: () => onAsk(q)),
      ]);
}

class _UserBubble extends StatelessWidget {
  const _UserBubble(this.text);

  final String text;

  @override
  Widget build(BuildContext context) => Align(
        alignment: Alignment.centerRight,
        child: Container(
          margin: const EdgeInsets.only(bottom: 14, left: 48),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: const BoxDecoration(
            color: AppColors.primary,
            borderRadius: BorderRadius.only(
              topLeft: Radius.circular(18),
              topRight: Radius.circular(18),
              bottomLeft: Radius.circular(18),
              bottomRight: Radius.circular(4),
            ),
          ),
          child: Text(text, style: const TextStyle(color: Colors.white, fontSize: 15, height: 1.4)),
        ),
      );
}

class _AnswerBubble extends StatelessWidget {
  const _AnswerBubble({required this.course, required this.message});

  final Course course;
  final ChatMessage message;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const IconBox(LucideIcons.sparkles, size: 30, radius: 10),
          const SizedBox(width: 8),
          Expanded(
            child: Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppColors.surface,
                border: Border.all(color: message.failed ? AppColors.red : AppColors.border),
                borderRadius: const BorderRadius.only(
                  topLeft: Radius.circular(4),
                  topRight: Radius.circular(18),
                  bottomLeft: Radius.circular(18),
                  bottomRight: Radius.circular(18),
                ),
              ),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                if (message.text.isEmpty && message.streaming)
                  const Row(children: [
                    SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
                    SizedBox(width: 8),
                    Muted('Материалаас хайж байна…', size: 14),
                  ])
                else
                  GptMarkdown(message.text, style: const TextStyle(fontSize: 15, height: 1.45, color: AppColors.foreground)),
                if (message.citations.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Wrap(spacing: 6, runSpacing: 6, children: [
                    for (final c in message.citations) _CitationChip(course: course, citation: c),
                  ]),
                ],
                if (!message.streaming && !message.failed && message.citations.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  const Muted('Хичээлийн материалаас хариулав', size: 11),
                ],
              ]),
            ),
          ),
        ]),
      );
}

/// Figma «CitationChip»: tap → the PDF opens at the cited page.
class _CitationChip extends StatelessWidget {
  const _CitationChip({required this.course, required this.citation});

  final Course course;
  final Citation citation;

  @override
  Widget build(BuildContext context) => Material(
        color: AppColors.primarySoft,
        borderRadius: BorderRadius.circular(999),
        child: InkWell(
          borderRadius: BorderRadius.circular(999),
          onTap: () => openMaterial(context, course.id, citation.materialId, citation.filename.replaceFirst(RegExp(r'\.(pdf|docx)$', caseSensitive: false), ''),
              isPdf: citation.filename.toLowerCase().endsWith('.pdf'), page: citation.page),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              const Icon(LucideIcons.fileText, size: 13, color: AppColors.primarySoftFg),
              const SizedBox(width: 4),
              ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 220),
                child: Text(citation.label,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AppColors.primarySoftFg)),
              ),
            ]),
          ),
        ),
      );
}

class _SuggestionButton extends StatelessWidget {
  const _SuggestionButton({required this.text, required this.onTap});

  final String text;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Align(
        alignment: Alignment.centerLeft,
        child: Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: OutlinedButton.icon(
            onPressed: onTap,
            style: OutlinedButton.styleFrom(
              minimumSize: const Size(0, 40),
              foregroundColor: AppColors.primarySoftFg,
              side: const BorderSide(color: AppColors.primary),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
            ),
            icon: const Icon(LucideIcons.sparkles, size: 15),
            label: Text(text, style: const TextStyle(fontSize: 14)),
          ),
        ),
      );
}

class _InputBar extends StatelessWidget {
  const _InputBar({required this.controller, required this.busy, required this.onSend});

  final TextEditingController controller;
  final bool busy;
  final VoidCallback onSend;

  @override
  Widget build(BuildContext context) => Container(
        decoration: const BoxDecoration(
          color: AppColors.surface,
          border: Border(top: BorderSide(color: AppColors.border)),
        ),
        child: SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 10, 16, 10),
            child: Row(children: [
              Expanded(
                child: TextField(
                  controller: controller,
                  minLines: 1,
                  maxLines: 4,
                  textInputAction: TextInputAction.send,
                  onSubmitted: (_) => onSend(),
                  decoration: InputDecoration(
                    hintText: 'Хичээлээс асуулт асуух…',
                    fillColor: AppColors.surface2,
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(999), borderSide: BorderSide.none),
                    enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(999), borderSide: BorderSide.none),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(999),
                      borderSide: const BorderSide(color: AppColors.primary),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              IconButton.filled(
                tooltip: 'Илгээх',
                onPressed: busy ? null : onSend,
                style: IconButton.styleFrom(backgroundColor: AppColors.primary, minimumSize: const Size(48, 48)),
                icon: busy
                    ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                    : const Icon(LucideIcons.send, size: 20, color: Colors.white),
              ),
            ]),
          ),
        ),
      );
}
