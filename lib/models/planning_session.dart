const activityTypes = ['Cours', 'TD', 'TP', 'Examen', 'Révision', 'Projet', 'Autre'];

class PlanningSession {
  final String? id;
  final String title, activityType;
  final DateTime start, end;
  final String? room, teacher, notes;

  const PlanningSession({
    this.id,
    required this.title,
    required this.activityType,
    required this.start,
    required this.end,
    this.room,
    this.teacher,
    this.notes,
  });

  static String dateKey(DateTime d) =>
      '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
  static String hhmm(DateTime d) =>
      '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';

  bool overlaps(PlanningSession o) =>
      o.id != id && start.isBefore(o.end) && o.start.isBefore(end);

  factory PlanningSession.fromJson(Map<String, dynamic> j) => PlanningSession(
        id: j['id'] as String,
        title: j['title'] as String,
        activityType: j['activity_type'] as String,
        start: DateTime.parse('${j['session_date']}T${j['start_time']}'),
        end: DateTime.parse('${j['session_date']}T${j['end_time']}'),
        room: j['room'] as String?,
        teacher: j['teacher'] as String?,
        notes: j['notes'] as String?,
      );

  Map<String, dynamic> toJson() => {
        'title': title,
        'activity_type': activityType,
        'session_date': dateKey(start),
        'start_time': hhmm(start),
        'end_time': hhmm(end),
        'room': room,
        'teacher': teacher,
        'notes': notes,
      };
}
