import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/conversation.dart';
import '../models/message_source.dart';
import '../viewmodels/chat_viewmodel.dart';
import 'pdf_viewer_page.dart';

class ChatPage extends ConsumerStatefulWidget {
  final Conversation conversation;

  const ChatPage({super.key, required this.conversation});

  @override
  ConsumerState<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends ConsumerState<ChatPage> {
  final _controller = TextEditingController();
  String _mode = 'auto';

  static const _hints = {
    'auto': 'Assistant unifié : posez n’importe quelle question',
    'general': 'Mode généraliste : questions libres',
    'emsi': 'Mode documentaire : recherche dans la brochure EMSI',
    'planning': 'Planning intelligent : vos séances et disponibilités',
  };

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      ref.read(chatViewModelProvider(widget.conversation.id).notifier).loadMessages();
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _send(String text) {
    text = text.trim();
    if (text.isEmpty) return;
    _controller.clear();
    ref
        .read(chatViewModelProvider(widget.conversation.id).notifier)
        .sendMessage(_mode == 'emsi' ? '@emsi $text' : text, mode: _mode);
  }

  // Widget _sources(List<MessageSource> sources) {
  //   return Column(
  //     children: [
  //       for (final source in sources)
  //         Card(
  //           child: ListTile(
  //             leading: const Icon(Icons.picture_as_pdf),
  //             title: Text(source.source),
  //             subtitle: Text('Page ${source.pageNumber}, pertinence '
  //                 '${(source.similarity * 100).toStringAsFixed(1)} %'),
  //             onTap: () => Navigator.push(
  //               context,
  //               MaterialPageRoute(
  //                 builder: (_) => PdfViewerPage(
  //                   pdfPath: 'http://localhost:3000/assets/lib/assets/Brochure-EMSI.pdf',
  //                   pageNumber: source.pageNumber,
  //                 ),
  //               ),
  //             ),
  //           ),
  //         ),
  //     ],
  //   );
  // }


Widget _sources(List<MessageSource> sources) {
  return Column(
    children: [
      for (final source in sources)
        Card(
          child: ListTile(
            leading: const Icon(Icons.picture_as_pdf),
            title: Text(source.source),
            subtitle: Text(
              'Page ${source.pageNumber}, pertinence '
              '${(source.similarity * 100).toStringAsFixed(1)} %',
            ),
            onTap: () {
              Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => PdfViewerPage(
                    pdfPath:
                        'http://localhost:3000/assets/lib/assets/Brochure-EMSI.pdf',
                    pageNumber: source.pageNumber,
                  ),
                ),
              );
            },
          ),
        ),
    ],
  );
}

  @override
  Widget build(BuildContext context) {
    final provider = chatViewModelProvider(widget.conversation.id);
    final chat = ref.watch(provider);
    final colors = Theme.of(context).colorScheme;
    final busy = chat.isLoading || chat.isSending;

    return Scaffold(
      appBar: AppBar(title: Text(widget.conversation.title)),
      body: SafeArea(
        child: Column(
          children: [
            if (busy) const LinearProgressIndicator(),
            Padding(
              padding: const EdgeInsets.all(8),
              child: Wrap(
                spacing: 8,
                children: [
                  for (final m in const {
                    'auto': 'Auto',
                    'general': 'Généraliste',
                    'emsi': 'EMSI',
                    'planning': 'Planning intelligent',
                  }.entries)
                    ChoiceChip(
                      label: Text(m.value),
                      selected: _mode == m.key,
                      onSelected: busy ? null : (_) => setState(() => _mode = m.key),
                    ),
                ],
              ),
            ),
            Text(_hints[_mode]!, style: TextStyle(color: colors.secondary, fontSize: 12)),
            Expanded(
              child: chat.messages.isEmpty
                  ? const Center(child: Text('Posez votre première question'))
                  : ListView.builder(
                      reverse: true, // le dernier message reste visible
                      padding: const EdgeInsets.all(12),
                      itemCount: chat.messages.length,
                      itemBuilder: (context, index) {
                        final message = chat.messages[chat.messages.length - 1 - index];
                        return Align(
                          alignment:
                              message.isUser ? Alignment.centerRight : Alignment.centerLeft,
                          child: Container(
                            constraints: const BoxConstraints(maxWidth: 420),
                            margin: const EdgeInsets.only(bottom: 10),
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: message.isUser
                                  ? colors.primaryContainer
                                  : colors.surfaceContainerHighest,
                              borderRadius: BorderRadius.circular(16),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                SelectableText(message.content),
                                if (!message.isUser) _sources(message.sources),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
            ),
            if (chat.choices.isNotEmpty)
              Wrap(
                spacing: 8,
                children: [
                  for (final c in chat.choices)
                    ActionChip(label: Text(c), onPressed: busy ? null : () => _send(c)),
                ],
              ),
            if (chat.error != null)
              Column(
                children: [
                  Text(chat.error!, style: TextStyle(color: colors.error)),
                  TextButton(
                    onPressed: () => ref.read(provider.notifier).loadMessages(),
                    child: const Text('Actualiser'),
                  ),
                ],
              ),
            Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _controller,
                      enabled: !busy,
                      maxLength: 2000,
                      onSubmitted: _send,
                      decoration: const InputDecoration(
                        hintText: 'Votre question...',
                        counterText: '',
                      ),
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.send),
                    onPressed: busy || chat.error != null ? null : () => _send(_controller.text),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
