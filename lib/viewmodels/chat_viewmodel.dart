// import 'package:flutter_riverpod/flutter_riverpod.dart';

// import '../models/message.dart';
// import '../providers/chat_providers.dart';
// import '../models/message_source.dart';


// class ChatState {
//   final List<Message> messages;
//   final bool isLoading;
//   final bool isSending;
//   final String? error;

//   const ChatState({
//     this.messages = const [],
//     this.isLoading = false,
//     this.isSending = false,
//     this.error,
//   });
// }

// class ChatViewModel extends Notifier<ChatState> {
//   final String conversationId;

//   ChatViewModel(this.conversationId);

//   @override
//   ChatState build() {
//     return const ChatState();
//   }


//   // Charger les messages d'une conversation
//   Future<void> loadMessages() async {
//     state = ChatState(
//       messages: state.messages,
//       isLoading: true,
//     );

//     try {
//       final repository = ref.read(chatRepositoryProvider);

//       final messages = await repository.getMessages(
//         conversationId,
//       );

//       if (!ref.mounted) return;

//       state = ChatState(messages: messages);

//     } catch (e) {
//       if (!ref.mounted) return;

//       state = ChatState(
//         messages: state.messages,
//         error: 'Impossible de charger les messages.',
//       );
//     }
//   }


//   // Envoyer un message
//   Future<void> sendMessage(String content) async {
//     content = content.trim();

//     if (content.isEmpty ||
//         state.isSending ||
//         state.isLoading) {
//       return;
//     }

//     final repository = ref.read(chatRepositoryProvider);
//     final api = ref.read(apiServiceProvider);

//     state = ChatState(
//       messages: state.messages,
//       isSending: true,
//     );

//     try {
//       // Enregistrer le message utilisateur
//       final userMessage = await repository.addMessage(
//         conversationId: conversationId,
//         role: 'user',
//         content: content,
//       );

//       if (!ref.mounted) return;

//       state = ChatState(
//         messages: [...state.messages, userMessage],
//         isSending: true,
//       );

//       // Préparer l'historique
//       final history = state.messages;

//       final recentHistory = history.length > 20
//           ? history.sublist(history.length - 20)
//           : history;

//       // Envoyer la requête à l'API IA
//       final answer = await api.sendMessage(
//         recentHistory
//             .map((message) => message.toChatJson())
//             .toList(),
//       );

//       if (!ref.mounted) return;

//       // Enregistrer la réponse de l'assistant
//       final assistantMessage = await repository.addMessage(
//         conversationId: conversationId,
//         role: 'assistant',
//         content: answer,
//       );

//       if (!ref.mounted) return;

//       state = ChatState(
//         messages: [...state.messages, assistantMessage],
//       );

//     } catch (e) {
//       if (!ref.mounted) return;

//       state = ChatState(
//         messages: state.messages,
//         error: 'Impossible de terminer la requête.',
//       );
//     }
//   }
// }


// // Provider du ChatViewModel
// final chatViewModelProvider =
//     NotifierProvider.autoDispose.family<
//         ChatViewModel,
//         ChatState,
//         String>(
//   ChatViewModel.new,
// );



import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/message.dart';
import '../models/message_source.dart';
import '../providers/chat_providers.dart';

class ChatState {
  final List<Message> messages;
  final bool isLoading;
  final bool isSending;
  final String? error;

  const ChatState({
    this.messages = const [],
    this.isLoading = false,
    this.isSending = false,
    this.error,
  });
}

class ChatViewModel extends Notifier<ChatState> {
  final String conversationId;

  ChatViewModel(this.conversationId);

  @override
  ChatState build() {
    return const ChatState();
  }

  // Charger les messages d'une conversation
  Future<void> loadMessages() async {
    state = ChatState(
      messages: state.messages,
      isLoading: true,
    );

    try {
      final repository = ref.read(chatRepositoryProvider);

      final messages = await repository.getMessages(
        conversationId,
      );

      if (!ref.mounted) return;

      state = ChatState(
        messages: messages,
      );
    } catch (e) {
      if (!ref.mounted) return;

      state = ChatState(
        messages: state.messages,
        error: 'Impossible de charger les messages.',
      );
    }
  }

  // Envoyer un message
  Future<void> sendMessage(String content) async {
    content = content.trim();

    if (content.isEmpty ||
        state.isSending ||
        state.isLoading) {
      return;
    }

    final repository = ref.read(chatRepositoryProvider);
    final api = ref.read(apiServiceProvider);

    state = ChatState(
      messages: state.messages,
      isSending: true,
    );

    try {
      // 1. Enregistrer le message utilisateur
      final userMessage = await repository.addMessage(
        conversationId: conversationId,
        role: 'user',
        content: content,
      );

      if (!ref.mounted) return;

      state = ChatState(
        messages: [
          ...state.messages,
          userMessage,
        ],
        isSending: true,
      );

      // 2. Préparer l'historique de la conversation
      final history = state.messages;

      final recentHistory = history.length > 20
          ? history.sublist(history.length - 20)
          : history;

      // 3. Envoyer l'historique à l'API FastAPI
      final response = await api.sendMessage(
        recentHistory
            .map((message) => message.toChatJson())
            .toList(),
      );

      if (!ref.mounted) return;

      // 4. Récupérer la réponse de l'assistant
      final String answer = response['answer']?.toString() ??
          'Aucune réponse reçue du serveur.';

      // 5. Récupérer et convertir les sources documentaires
      final List<MessageSource> sources =
          (response['sources'] as List? ?? [])
              .map(
                (source) => MessageSource.fromJson(
                  Map<String, dynamic>.from(source),
                ),
              )
              .toList();

      // 6. Enregistrer la réponse avec ses sources dans Supabase
      final assistantMessage = await repository.addMessage(
        conversationId: conversationId,
        role: 'assistant',
        content: answer,
        sources: sources.map((source) => source.toJson()).toList(),
      );

      if (!ref.mounted) return;

      // 7. Mettre à jour l'interface
      state = ChatState(
        messages: [
          ...state.messages,
          assistantMessage,
        ],
      );

    } catch (e) {
      if (!ref.mounted) return;

      state = ChatState(
        messages: state.messages,
        error: 'Impossible de terminer la requête.',
      );

      // Afficher l'erreur dans la console pour le débogage
      print('Erreur ChatViewModel : $e');
    }
  }

  // Effacer l'erreur
  void clearError() {
    state = ChatState(
      messages: state.messages,
      isLoading: state.isLoading,
      isSending: state.isSending,
    );
  }
}

// Provider du ChatViewModel
final chatViewModelProvider =
    NotifierProvider.autoDispose.family<
        ChatViewModel,
        ChatState,
        String>(
  ChatViewModel.new,
);
