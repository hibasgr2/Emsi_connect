import 'package:emsi_connect/screens/login_page.dart';
import 'package:flutter/material.dart';

// Notifier global accessible depuis n'importe quelle page
final ValueNotifier<ThemeMode> themeNotifier = ValueNotifier(ThemeMode.light);

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Rebuild automatique de MaterialApp quand le thème change
    return ValueListenableBuilder<ThemeMode>(
      valueListenable: themeNotifier,
      builder: (context, currentMode, _) {
        return MaterialApp(
          title: 'EMSI Connect',
          debugShowCheckedModeBanner: false,
          themeMode: currentMode,
          // Thème clair
          theme: _buildTheme(Brightness.light, Colors.pinkAccent),
          // Thème sombre
          darkTheme: _buildTheme(Brightness.dark, Colors.deepPurpleAccent),
          home: const LoginPage(),
        );
      },
    );
  }

  // Méthode utilitaire pour construire les deux thèmes
  ThemeData _buildTheme(Brightness brightness, Color seed) {
    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      colorScheme: ColorScheme.fromSeed(
        seedColor: seed,
        brightness: brightness,
      ),
      inputDecorationTheme: const InputDecorationTheme(
        border: OutlineInputBorder(),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(8),
          ),
        ),
      ),
    );
  }
}