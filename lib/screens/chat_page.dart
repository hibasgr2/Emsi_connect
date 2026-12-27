import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/conversation.dart';
import '../viewmodels/chat_viewmodel.dart';

import 'pdf_viewer_page.dart';
import '../models/message_source.dart';

class ChatPage extends ConsumerStatefulWidget {
  final Conversation conversation;

  const ChatPage({super.key, required this.conversation});

  @override
  ConsumerState<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends ConsumerState<ChatPage> {
  final _controller = TextEditingController();

  // [AJOUT 1] État du mode sélectionné
  // false = Généraliste
  // true = Assistant EMSI
  bool _isEmsiMode = false;

  @override
  void initState() {
    super.initState();

    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;

      ref
          .read(chatViewModelProvider(widget.conversation.id).notifier)
          .loadMessages();
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }


Widget buildSources(List<MessageSource> sources) {
  if (sources.isEmpty) {
    return const SizedBox.shrink();
  }

  return Padding(
    padding: const EdgeInsets.only(top: 10),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Sources documentaires',
          style: TextStyle(
            fontWeight: FontWeight.bold,
            fontSize: 13,
          ),
        ),
        const SizedBox(height: 6),

        ...sources.map((source) {
          return Card(
            child: ListTile(
              leading: const Icon(
                Icons.picture_as_pdf,
                color: Colors.pinkAccent,
              ),
              title: Text(source.source),
              subtitle: Text(
                'Page ${source.pageNumber} • '
                'Pertinence : ${(source.similarity * 100).toStringAsFixed(1)} %',
              ),
              trailing: const Icon(Icons.open_in_new),
              onTap: () {
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (_) => PdfViewerPage(
                      pdfPath: 'lib/assets/brochure_emsi.pdf',
                      pageNumber: source.pageNumber,
                    ),
                  ),
                );
              },
            ),
          );
        }),
      ],
    ),
  );
}

  @override
  Widget build(BuildContext context) {
    final provider = chatViewModelProvider(widget.conversation.id);
    final chat = ref.watch(provider);
    final colors = Theme.of(context).colorScheme;

    final busy = chat.isLoading || chat.isSending;

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.conversation.title),
      ),

      body: SafeArea(
        child: Column(
          children: [

            if (chat.isLoading)
              const LinearProgressIndicator(),

            // [AJOUT 2] Sélecteur du mode de conversation
            Padding(
              padding: const EdgeInsets.all(12),
              child: SegmentedButton<bool>(
                segments: const [
                  ButtonSegment<bool>(
                    value: false,
                    label: Text('Généraliste'),
                    icon: Icon(Icons.chat),
                  ),
                  ButtonSegment<bool>(
                    value: true,
                    label: Text('Assistant EMSI'),
                    icon: Icon(Icons.school),
                  ),
                ],

                selected: {_isEmsiMode},

                // Désactiver le changement pendant une requête
                onSelectionChanged: busy
                    ? null
                    : (selection) {
                        setState(() {
                          _isEmsiMode = selection.first;
                        });
                      },
              ),
            ),

            // [AJOUT 3] Indication du mode actif
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(
                _isEmsiMode
                    ? 'Mode documentaire : recherche dans la brochure EMSI'
                    : 'Mode généraliste : questions libres',
                style: TextStyle(
                  color: colors.secondary,
                  fontSize: 12,
                ),
              ),
            ),

            // Liste des messages
            Expanded(
              child: chat.messages.isEmpty
                  ? const Center(
                      child: Text('Posez votre première question'),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: chat.messages.length,

                      itemBuilder: (context, index) {
                        final message = chat.messages[index];

                        return Align(
                          alignment: message.isUser
                              ? Alignment.centerRight
                              : Alignment.centerLeft,

                          child: Container(
                            constraints: const BoxConstraints(
                              maxWidth: 320,
                            ),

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
                                Text(message.content),

                                // Afficher les sources uniquement pour les réponses de l'assistant
                                if (!message.isUser)
                                  buildSources(message.sources),
                              ],
                            ),
                            
                          ),
                        );
                      },
                    ),
            ),

            // Indicateur de génération
            if (chat.isSending)
              const Padding(
                padding: EdgeInsets.all(8),
                child: Text(
                  'L’assistant prépare sa réponse...',
                ),
              ),

            // Gestion des erreurs
            if (chat.error != null)
              Padding(
                padding: const EdgeInsets.all(8),
                child: Column(
                  children: [
                    Text(
                      chat.error!,
                      style: TextStyle(color: colors.error),
                    ),

                    TextButton(
                      onPressed: busy
                          ? null
                          : () {
                              ref.read(provider.notifier).loadMessages();
                            },

                      child: const Text('Actualiser'),
                    ),
                  ],
                ),
              ),

            // Zone de saisie
            Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _controller,
                      enabled: !busy,
                      maxLength: 2000,

                      decoration: const InputDecoration(
                        hintText: 'Votre question...',
                        border: OutlineInputBorder(),
                        counterText: '',
                      ),
                    ),
                  ),

                  // [MODIFICATION 4] Envoi selon le mode sélectionné
                  IconButton(
                    icon: const Icon(Icons.send),

                    onPressed: busy || chat.error != null
                        ? null
                        : () {
                            final text = _controller.text.trim();

                            if (text.isEmpty) return;

                            // Ajouter automatiquement @emsi
                            // uniquement en mode Assistant EMSI
                            final message = _isEmsiMode
                                ? '@emsi $text'
                                : text;

                            _controller.clear();

                            ref
                                .read(provider.notifier)
                                .sendMessage(message);
                          },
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
