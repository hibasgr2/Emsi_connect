import 'package:supabase_flutter/supabase_flutter.dart';

import '../models/planning_session.dart';

class PlanningRepository {
  final SupabaseClient client = Supabase.instance.client;

  Future<List<PlanningSession>> getSessions() async {
    final data = await client
        .from('planning_sessions')
        .select()
        .order('session_date')
        .order('start_time');
    return data.map(PlanningSession.fromJson).toList();
  }

  // user_id est rempli par la base (default auth.uid()) et contrôlé par la RLS.
  Future<void> save(PlanningSession s) async {
    if (s.id == null) {
      await client.from('planning_sessions').insert(s.toJson());
    } else {
      await client.from('planning_sessions').update(s.toJson()).eq('id', s.id!).select().single();
    }
  }

  Future<void> delete(String id) async {
    await client.from('planning_sessions').delete().eq('id', id).select().single();
  }
}
