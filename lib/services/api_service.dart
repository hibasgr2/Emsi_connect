
import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiService {
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );

  Future<Map<String, dynamic>> sendMessage(
    List<Map<String, String>> messages,
  ) async {
    final response = await http
        .post(
          Uri.parse('$baseUrl/chat'),
          headers: {
            'Content-Type': 'application/json',
          },
          body: jsonEncode({
            'messages': messages,
          }),
        )
        .timeout(const Duration(seconds: 130));

    if (response.statusCode != 200) {
      throw Exception(
        'Erreur API : ${response.statusCode} - ${response.body}',
      );
    }

    final data = jsonDecode(response.body);

    if (data is! Map<String, dynamic>) {
      throw Exception('Format de réponse API invalide.');
    }

    return data;
  }
}


// import 'dart:convert';

// import 'package:http/http.dart' as http;

// class ApiService {
//   static const String baseUrl = String.fromEnvironment(
//     'API_BASE_URL',
//     defaultValue: 'http://127.0.0.1:8000',
//   );
//   Future<Map<String, dynamic>> sendMessage(List<Map<String, String>> messages) async {
//     final response = await http
//         .post(
//           Uri.parse('$baseUrl/chat'),
//           headers: {'Content-Type': 'application/json'},
//           body: jsonEncode({'messages': messages}),
//         )
//         .timeout(const Duration(seconds: 130));
//     if (response.statusCode != 200) {
//       throw Exception('Erreur API : ${response.statusCode}');
//     }
//     final data = jsonDecode(response.body);
//     return data['answer'] as Map<String, dynamic>;
//   }
// }