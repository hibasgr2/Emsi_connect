import 'package:emsi_connect/screens/home_page.dart';
import 'package:emsi_connect/screens/student_details_page.dart';
import 'package:flutter/material.dart';
import 'package:supabase_flutter/supabase_flutter.dart';


class ProfilePage extends StatefulWidget {
  const ProfilePage({super.key});

  @override
  State<ProfilePage> createState() => _ProfilePageState();
}

class _ProfilePageState extends State<ProfilePage> {
  

 User? get user => Supabase.instance.client.auth.currentUser;

  String get _studentName =>
      (user?.userMetadata?['full_name'] as String?)?.trim().isNotEmpty == true
          ? (user!.userMetadata!['full_name'] as String)
          : 'Étudiant';
 

  // Future<void> _editName() async {
  //   String _studentName = user?.userMetadata?['full_name'];
  //   final TextEditingController controller =
  //       TextEditingController(text: _studentName);

  //   final String? newName = await showDialog<String>(
  //     context: context,
  //     builder: (dialogContext) {
  //       return AlertDialog(
  //         title: const Text('Modifier le nom'),
  //         content: TextField(
  //           controller: controller,
  //           autofocus: true,
  //           textCapitalization: TextCapitalization.words,
  //           decoration: const InputDecoration(
  //             labelText: 'Nom complet',
  //             hintText: 'Entrez le nouveau nom',
  //           ),
  //           onSubmitted: (value) =>
  //               Navigator.pop(dialogContext, value.trim()),
  //         ),
  //         actions: [
  //           TextButton(
  //             onPressed: () => Navigator.pop(dialogContext),
  //             child: const Text('Annuler'),
  //           ),
  //           ElevatedButton(
  //             onPressed: () =>
  //                 Navigator.pop(dialogContext, controller.text.trim()),
  //             child: const Text('Valider'),
  //           ),
  //         ],
  //       );
  //     },
  //   );

  //   controller.dispose();

  //   if (!mounted) return;

  //   if (newName == null || newName.isEmpty) {
  //     if (newName != null && newName.isEmpty) {
  //       ScaffoldMessenger.of(context).showSnackBar(
  //         const SnackBar(content: Text('Le nom ne peut pas être vide.')),
  //       );
  //     }
  //     return;
  //   }

  //   setState(() => _studentName = newName);

  //   ScaffoldMessenger.of(context).showSnackBar(
  //     SnackBar(content: Text('Nom mis à jour : $newName')),
  //   );
  // }

  

  Future<void> _editName() async {
  final currentName = user?.userMetadata?['full_name'] as String? ?? '';
  final TextEditingController controller =
      TextEditingController(text: currentName);

  final String? newName = await showDialog<String>(
    context: context,
    builder: (dialogContext) {
      return AlertDialog(
        title: const Text('Modifier le nom'),
        content: TextField(
          controller: controller,
          autofocus: true,
          textCapitalization: TextCapitalization.words,
          decoration: const InputDecoration(
            labelText: 'Nom complet',
            hintText: 'Entrez le nouveau nom',
          ),
          onSubmitted: (value) =>
              Navigator.pop(dialogContext, value.trim()),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Annuler'),
          ),
          ElevatedButton(
            onPressed: () =>
                Navigator.pop(dialogContext, controller.text.trim()),
            child: const Text('Valider'),
          ),
        ],
      );
    },
  );

  controller.dispose();

  if (!mounted) return;

  if (newName == null || newName.isEmpty) {
    if (newName != null && newName.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Le nom ne peut pas être vide.')),
      );
    }
    return;
  }

  // ⚠️ Rien à faire si le nom n'a pas changé
  if (newName == currentName) return;

  try {
    // Mise à jour RÉELLE dans Supabase
    await Supabase.instance.client.auth.updateUser(
      UserAttributes(data: {'full_name': newName}),
    );

    if (!mounted) return;

    // Force le rebuild : `user` est un getter, il ne change pas de référence,
    // donc setState() ne suffit pas à rafraîchir visuellement les métadonnées.
    // On utilise la clé du StreamBuilder global / ou on recrée l'état.
    
    setState(() {});

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Nom mis à jour avec succès.')),
    );
  } on AuthException catch (e) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Erreur : ${e.message}')),
    );
  } catch (e) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Une erreur est survenue.')),
    );
  }
}

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    
   
    return Scaffold(
      appBar: AppBar(
        backgroundColor: colors.primary,
        foregroundColor: colors.onPrimary,
        centerTitle: true,
        title: const Text(
          'Mon profil',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.home),
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (context) => const HomePage()),
              );
            },
          ),
        ],
      ),

      body: SingleChildScrollView(
        child: Padding(
          padding: const EdgeInsets.all(20.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
            
              SizedBox(
                height: 150,
                child: Stack(
                  children: [
                    Container(
                      height: 110,
                      decoration: BoxDecoration(
                        color: colors.primaryContainer,
                        
                        borderRadius: BorderRadius.circular(16),
                      ),
                    ),
                    Align(
                      alignment: Alignment.bottomCenter,
                      child: CircleAvatar(
                        radius: 45,
                        backgroundColor: colors.surface,
                        
                        backgroundImage: const AssetImage(
                          'lib/assets/images/habhouba.png',
                        ),
                        
                        child: const Icon(
                          Icons.person,
                          size: 48,
                          color: Colors.transparent,
                        ),
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 30),

             
              _buildStudentCard(colors),

              const SizedBox(height: 24),

             
              Text(
                'Informations personnelles',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                  color: colors.onSurface,
                ),
              ),

              const SizedBox(height: 12),

              
              _buildInfoTile(
                colors: colors,
                icon: Icons.person_outline,
                label: 'Nom',
                value: _studentName,
                onEdit: _editName,
              ),

              const SizedBox(height: 12),

              _buildInfoTile(
                colors: colors,
                icon: Icons.school_outlined,
                label: 'Filière',
                value: 'DDSI',
              ),

              const SizedBox(height: 12),

              _buildInfoTile(
                colors: colors,
                icon: Icons.grade_outlined,
                label: 'Niveau',
                value: 'S5',
              ),

              const SizedBox(height: 12),

              _buildInfoTile(
                colors: colors,
                icon: Icons.email_outlined,
                label: 'Email',
                value: user?.email ?? '',
              ),

              const SizedBox(height: 12),

              
              _buildInfoTile(
                colors: colors,
                icon: Icons.calendar_today_outlined,
                label: 'Année universitaire',
                value: '2026 - 2027',
              ),

              const SizedBox(height: 24),

              
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () {
                        debugPrint('Modifier le profil demandé');
                      },
                      icon: const Icon(Icons.edit),
                      label: const Text('Modifier'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: ElevatedButton.icon(
                      onPressed: () {
                        debugPrint('Contacter demandé');
                      },
                      icon: const Icon(Icons.contact_mail),
                      label: const Text('Contacter'),
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 16),

            
              ElevatedButton(
                onPressed: () {
                  Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (context) => StudentDetailsPage(
                        studentName: _studentName,
                        program: 'Intelligence Artificielle',
                      ),
                    ),
                  );
                },
                child: const Text('Voir les détails'),
              ),
            ],
          ),
        ),
      ),
    );
  }

  
  Widget _buildInfoTile({
    required ColorScheme colors,
    required IconData icon,
    required String label,
    required String value,
    VoidCallback? onEdit,
  }) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colors.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.outlineVariant),
      ),
      child: Row(
        children: [
          
          Icon(icon, color: colors.primary),
          const SizedBox(width: 12),
          // Texte
          Expanded(
            child: RichText(
              text: TextSpan(
                style: TextStyle(
                  fontSize: 15,
                  color: colors.onSurface,
                ),
                children: [
                  TextSpan(
                    text: '$label : ',
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                  TextSpan(text: value),
                ],
              ),
            ),
          ),
         
          if (onEdit != null)
            IconButton(
              tooltip: 'Modifier le nom',
              icon: Icon(Icons.edit_outlined, color: colors.primary),
              onPressed: onEdit,
            ),
        ],
      ),
    );
  }

 
  Widget _buildStudentCard(ColorScheme colors) {
    
    return Container(
      decoration: BoxDecoration(
        // Dégradé pour un effet "carte"
        gradient: LinearGradient(
          colors: [
            colors.primary,
            colors.primaryContainer,
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: colors.shadow.withValues(alpha: 0.2),
            blurRadius: 8,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      padding: const EdgeInsets.all(16),
      child: Row(
        children: [
          
          SizedBox(
            width: 80,
            height: 80,
            child: Stack(
              children: [
                CircleAvatar(
                  radius: 38,
                  backgroundColor: colors.surface,
                  backgroundImage: const AssetImage(
                    'lib/assets/images/habhouba.png',
                  ),
                ),
                Positioned(
                  bottom: 0,
                  right: 0,
                  child: Container(
                    padding: const EdgeInsets.all(4),
                    decoration: BoxDecoration(
                      color: colors.surface,
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      Icons.school,
                      size: 16,
                      color: colors.primary,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 16),
          
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _studentName,
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: colors.onPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'DDSI — S5',
                  style: TextStyle(
                    fontSize: 14,
                    color: colors.onPrimary.withValues(alpha: 0.85),
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Icon(
                      Icons.badge_outlined,
                      size: 16,
                      color: colors.onPrimary,
                    ),
                    const SizedBox(width: 4),
                    Text(
                      'N° 2026-0451',
                      style: TextStyle(
                        fontSize: 13,
                        color: colors.onPrimary,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}