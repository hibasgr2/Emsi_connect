import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:supabase_flutter/supabase_flutter.dart';

class ApiService {
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );

  Future<Map<String, dynamic>> sendMessage(
    List<Map<String, String>> messages, {
    String mode = 'auto',
    String conversationId = '',
  }) async {
    final token = Supabase.instance.client.auth.currentSession?.accessToken;
    final response = await http
        .post(
          Uri.parse('$baseUrl/chat'),
          headers: {
            'Content-Type': 'application/json',
            if (token != null) 'Authorization': 'Bearer $token',
          },
          body: jsonEncode({
            'messages': messages,
            'mode': mode,
            'conversation_id': conversationId,
          }),
        )
        .timeout(const Duration(seconds: 260));

    if (response.statusCode != 200) {
      throw Exception('Erreur API : ${response.statusCode}');
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes));
    if (data is! Map<String, dynamic>) {
      throw Exception('Format de réponse API invalide.');
    }
    return data;
  }
}
