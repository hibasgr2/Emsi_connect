import 'package:emsi_connect/screens/about_page.dart';
import 'package:emsi_connect/screens/courses_page.dart';
// import 'package:emsi_connect/screens/login_page.dart';
import 'package:emsi_connect/screens/multimedia_page.dart';
import 'package:emsi_connect/screens/profile_page.dart';
import 'package:emsi_connect/screens/settings_page.dart';
import 'package:emsi_connect/screens/tasks_page.dart';
import 'package:flutter/material.dart';
import 'package:emsi_connect/main.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'conversations_page.dart'; 
import 'planning_page.dart';


class HomePage extends StatelessWidget {
  const HomePage({super.key});
  User? get user => Supabase.instance.client.auth.currentUser;

  String get _studentName =>
      (user?.userMetadata?['full_name'] as String?)?.trim().isNotEmpty == true
          ? (user!.userMetadata!['full_name'] as String)
          : 'Étudiant';

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;

    final rubriques = [
      {'titre': 'Mes cours', 'icon': Icons.menu_book},
      {'titre': 'Planning', 'icon': Icons.calendar_month},
      {'titre': 'Mon profil', 'icon': Icons.person},
      {'titre': 'Mes tâches', 'icon': Icons.task_alt},
    ];

   
 

    return Scaffold(
      appBar: AppBar(
        //  AppBar colorée avec le thème principal (s'adapte au mode sombre)
        backgroundColor: colors.primary,
        foregroundColor: colors.onPrimary,
        centerTitle: true,
        title: const Text(
          'EMSI Connect',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.notifications),
            onPressed: () => debugPrint('Notification consultees'),
          ),
          IconButton(
            icon: const Icon(Icons.person),
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (context) => const ProfilePage()),
              );
            },
          ),
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () {
              // Accès rapide aux paramètres (et donc à la bascule)
              Navigator.push(
                context,
                MaterialPageRoute(builder: (context) => const SettingsPage()),
              );
            },
          ),
          ValueListenableBuilder<ThemeMode>(
            valueListenable: themeNotifier,
            builder: (context, mode, _) {
              final isDark = mode == ThemeMode.dark;
              return IconButton(
                tooltip: isDark ? 'Mode clair' : 'Mode sombre',
                icon: Icon(isDark ? Icons.light_mode : Icons.dark_mode),
                onPressed: () {
                  themeNotifier.value = isDark ? ThemeMode.light : ThemeMode.dark;
                },
              );
            },
          ),


        ],
      ),
     
      drawer: Drawer(
        child: ListView(
          padding: EdgeInsets.zero,
          children: [
            UserAccountsDrawerHeader(
              decoration: BoxDecoration(color: colors.primary),
              accountName:  Text(_studentName),
              accountEmail:  Text(user?.email ?? ''),
              currentAccountPicture: CircleAvatar(
                backgroundColor: colors.onPrimary,
                child: Icon(Icons.person, color: colors.primary),
              ),
            ),
            ListTile(
              leading: const Icon(Icons.home_outlined),
              title: const Text('Accueil'),
              selected: true,
              onTap: () => Navigator.pop(context),
            ),
            ListTile(
              leading: const Icon(Icons.menu_book_outlined),
              title: const Text('Mes cours'),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const CoursesPage()),
                );
              },
            ),
            ListTile(
              leading: const Icon(Icons.task),
              title: const Text('Mes taches'),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const TasksPage()),
                );
              },
            ),
            
            ListTile(
              leading: const Icon(Icons.person_outline),
              title: const Text('Mon profil'),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const ProfilePage()),
                );
              },
            ),
            ListTile(
              leading: const Icon(Icons.settings_outlined),
              title: const Text('Paramètres'),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const SettingsPage()),
                );
              },
            ),
            ListTile(
              leading: const Icon(Icons.perm_media),
              title: const Text('Espace multimédia'),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => const MultimediaPage()),
                );
              },
            ),
            ListTile(
               leading: const Icon(Icons.smart_toy_outlined),
               title: const Text('Assistant IA'), 
               onTap: () { 
                Navigator.pop(context); 
                Navigator.push( 
                  context, 
                  MaterialPageRoute(
                     builder: (context) => const ConversationsPage(), 
                     ), 
                     ); 
                     }, 
                     ),
            
            const Divider(),

            ListTile(
              leading: const Icon(Icons.logout),
              title: const Text('Déconnexion'),
              // onTap: () {
              //   Navigator.pop(context);
              //   Navigator.pushAndRemoveUntil(
              //     context,
              //     MaterialPageRoute(builder: (context) => const LoginPage()),
              //     (route) => false,
              //   );
              // },
              onTap: () async {
                Navigator.of(context).popUntil((route) => route.isFirst);
                await Supabase.instance.client.auth.signOut();
              },
            ),
            const Divider(),
            ListTile(
              leading: const Icon(Icons.info_outline),
              title: const Text('A propos'),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (context) => const AboutPage()),
                );
              },
            ),
          ],
        ),
      ),
      body: SingleChildScrollView(
        child: Padding(
          padding: const EdgeInsets.all(20.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Image.asset(
                'lib/assets/images/emsi.png',
                height: 200,
                width: double.infinity,
                fit: BoxFit.contain,
              ),
              const SizedBox(height: 24),
              Text(
                'Bienvenue sur EMSI Connect',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                  // ✅ Couleur du texte issue du thème
                  color: colors.onSurface,
                ),
              ),
              const SizedBox(height: 20),
              Text(
                'Votre espace universitaire pour accéder à vos cours, '
                'votre planning et vos informations personnelles.',
                textAlign: TextAlign.center,
                style: TextStyle(color: colors.onSurfaceVariant),
              ),
              const SizedBox(height: 30),

              LayoutBuilder(
                builder: (context, constraints) {
                  final columns = constraints.maxWidth < 600 ? 2 : 3;
                  return GridView.count(
                    crossAxisCount: columns,
                    crossAxisSpacing: 12,
                    mainAxisSpacing: 12,
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    children: rubriques.map((rubrique) {
                      return Card(
                        elevation: 2,
                        // ✅ Couleur de surface issue du thème
                        color: colors.surfaceContainerHighest,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                          side: BorderSide(color: colors.outlineVariant),
                        ),
                        child: InkWell(
                          onTap: () {
                              if (rubrique['titre'] == 'Planning') {
                                Navigator.push(context, MaterialPageRoute(builder: (_) => const PlanningPage()));
                                return;
                              }
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(
                                content: Text(
                                  '${rubrique['titre']} sélectionné',
                                ),
                              ),
                            );
                          },
                          borderRadius: BorderRadius.circular(12),
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              Icon(
                                rubrique['icon'] as IconData,
                                size: 40,
                                // ✅ Couleur du thème
                                color: colors.primary,
                              ),
                              const SizedBox(height: 8),
                              Text(
                                rubrique['titre'] as String,
                                textAlign: TextAlign.center,
                                style: TextStyle(color: colors.onSurface),
                              ),
                            ],
                          ),
                        ),
                      );
                    }).toList(),
                  );
                },
              ),
            ],
          ),
        ),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () => debugPrint('Fonctionnalité bientôt disponible'),
        //  Couleurs du thème
        backgroundColor: colors.primaryContainer,
        foregroundColor: colors.onPrimaryContainer,
        tooltip: 'Ajouter',
        child: const Icon(Icons.add),
      ),
    );
  }
}