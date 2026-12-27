import 'message_source.dart';

class Message {
  final String id;
  final String conversationId;
  final String role;
  final String content;
  final DateTime createdAt;
  final List<MessageSource> sources;

  const Message({
    required this.id,
    required this.conversationId,
    required this.role,
    required this.content,
    required this.createdAt,
    this.sources = const [],
  });
  factory Message.fromJson(Map<String, dynamic> json) {
    final rawSources = json['sources']; 

    return Message(
      id: json['id'] as String,
      conversationId: json['conversation_id'] as String,
      role: json['role'] as String,
      content: json['content'] as String,
      createdAt: DateTime.parse(json['created_at']),
       sources: rawSources == null
          ? []
          : (rawSources as List)
              .map(
                (source) => MessageSource.fromJson(
                  Map<String, dynamic>.from(source),
                ),
              )
              .toList(),
    );
    
  }
  bool get isUser => role == 'user';
  Map<String, String> toChatJson() {
    return {'role': role, 'content': content};
  }
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'conversation_id': conversationId,
      'role': role,
      'content': content,
      'created_at': createdAt.toIso8601String(),
      'sources': sources.map((source) => source.toJson()).toList(),
    };
  }
}
