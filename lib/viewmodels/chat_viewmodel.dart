import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/message.dart';
import '../models/message_source.dart';
import '../providers/chat_providers.dart';

class ChatState {
  final List<Message> messages;
  final List<String> choices; // boutons Confirmer / Annuler / alternatives
  final bool isLoading;
  final bool isSending;
  final String? error;

  const ChatState({
    this.messages = const [],
    this.choices = const [],
    this.isLoading = false,
    this.isSending = false,
    this.error,
  });
}

class ChatViewModel extends Notifier<ChatState> {
  final String conversationId;

  ChatViewModel(this.conversationId);

  @override
  ChatState build() => const ChatState();

  Future<void> loadMessages() async {
    state = ChatState(messages: state.messages, isLoading: true);
    try {
      final messages = await ref.read(chatRepositoryProvider).getMessages(conversationId);
      if (!ref.mounted) return;
      state = ChatState(messages: messages);
    } catch (_) {
      if (!ref.mounted) return;
      state = ChatState(messages: state.messages, error: 'Impossible de charger les messages.');
    }
  }

  Future<void> sendMessage(String content, {String mode = 'auto'}) async {
    content = content.trim();
    if (content.isEmpty || state.isSending || state.isLoading) return;

    final repository = ref.read(chatRepositoryProvider);
    final api = ref.read(apiServiceProvider);
    state = ChatState(messages: state.messages, isSending: true);

    try {
      final userMessage = await repository.addMessage(
          conversationId: conversationId, role: 'user', content: content);
      if (!ref.mounted) return;
      state = ChatState(messages: [...state.messages, userMessage], isSending: true);

      final history = state.messages;
      final recent = history.length > 20 ? history.sublist(history.length - 20) : history;
      final response = await api.sendMessage(
        recent.map((m) => m.toChatJson()).toList(),
        mode: mode,
        conversationId: conversationId,
      );
      if (!ref.mounted) return;

      final sources = (response['sources'] as List? ?? [])
          .map((s) => MessageSource.fromJson(Map<String, dynamic>.from(s)))
          .toList();
      final assistant = await repository.addMessage(
        conversationId: conversationId,
        role: 'assistant',
        content: response['answer']?.toString() ?? 'Aucune réponse reçue du serveur.',
        sources: sources.map((s) => s.toJson()).toList(),
      );
      if (!ref.mounted) return;
      state = ChatState(
        messages: [...state.messages, assistant],
        choices: List<String>.from(response['choices'] as List? ?? []),
      );
    } catch (e) {
      debugPrint('Erreur ChatViewModel : $e');
      if (!ref.mounted) return;
      state = ChatState(messages: state.messages, error: 'Impossible de terminer la requête.');
    }
  }

  void clearError() => state = ChatState(messages: state.messages);
}

final chatViewModelProvider =
    NotifierProvider.autoDispose.family<ChatViewModel, ChatState, String>(ChatViewModel.new);
