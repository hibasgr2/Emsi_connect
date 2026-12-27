import 'package:flutter/material.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../models/planning_session.dart';
import '../repositories/planning_repository.dart';

class SessionFormPage extends StatefulWidget {
  final PlanningSession? session;
  final List<PlanningSession> existing;
  final DateTime initialDay;

  const SessionFormPage({super.key, this.session, required this.existing, required this.initialDay});

  @override
  State<SessionFormPage> createState() => _SessionFormPageState();
}

class _SessionFormPageState extends State<SessionFormPage> {
  final _form = GlobalKey<FormState>();
  late final _title = TextEditingController(text: widget.session?.title);
  late final _room = TextEditingController(text: widget.session?.room);
  late final _teacher = TextEditingController(text: widget.session?.teacher);
  late final _notes = TextEditingController(text: widget.session?.notes);
  late String _type = widget.session?.activityType ?? 'Cours';
  late DateTime _day = DateUtils.dateOnly(widget.session?.start ?? widget.initialDay);
  late TimeOfDay _start = TimeOfDay.fromDateTime(widget.session?.start ?? DateTime(2000, 1, 1, 8));
  late TimeOfDay _end = TimeOfDay.fromDateTime(widget.session?.end ?? DateTime(2000, 1, 1, 10));
  bool _saving = false;

  @override
  void dispose() {
    for (final c in [_title, _room, _teacher, _notes]) {
      c.dispose();
    }
    super.dispose();
  }

  DateTime _at(TimeOfDay t) => DateTime(_day.year, _day.month, _day.day, t.hour, t.minute);
  String? _text(TextEditingController c) => c.text.trim().isEmpty ? null : c.text.trim();
  void _message(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  // Premiers créneaux libres de même durée (8h-18h) sur 7 jours.
  List<DateTime> _alternatives(Duration length) {
    final result = <DateTime>[];
    for (var i = 0; i < 7 && result.length < 3; i++) {
      final d = DateTime(_day.year, _day.month, _day.day + i);
      var cursor = DateTime(d.year, d.month, d.day, 8);
      final limit = DateTime(d.year, d.month, d.day, 18);
      final taken = widget.existing
          .where((s) => s.id != widget.session?.id && DateUtils.isSameDay(s.start, d))
          .toList()
        ..sort((a, b) => a.start.compareTo(b.start));
      for (final s in taken) {
        if (s.start.difference(cursor) >= length) break;
        if (s.end.isAfter(cursor)) cursor = s.end;
      }
      if (!cursor.add(length).isAfter(limit) && cursor.isAfter(DateTime.now())) {
        result.add(cursor);
      }
    }
    return result;
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    final session = PlanningSession(
      id: widget.session?.id,
      title: _title.text.trim(),
      activityType: _type,
      start: _at(_start),
      end: _at(_end),
      room: _text(_room),
      teacher: _text(_teacher),
      notes: _text(_notes),
    );
    if (!session.end.isAfter(session.start)) {
      _message('L’heure de fin doit suivre l’heure de début.');
      return;
    }
    final clashes = widget.existing.where(session.overlaps).toList();
    if (clashes.isNotEmpty) {
      final length = session.end.difference(session.start);
      final chosen = await showDialog<DateTime>(
        context: context,
        builder: (ctx) => SimpleDialog(
          title: Text('Conflit avec ${clashes.map((s) => s.title).join(', ')}'),
          children: [
            for (final d in _alternatives(length))
              SimpleDialogOption(
                onPressed: () => Navigator.pop(ctx, d),
                child: Text('${d.day}/${d.month} à ${PlanningSession.hhmm(d)}'),
              ),
            SimpleDialogOption(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Modifier moi-même'),
            ),
          ],
        ),
      );
      if (chosen != null && mounted) {
        setState(() {
          _day = DateUtils.dateOnly(chosen);
          _start = TimeOfDay.fromDateTime(chosen);
          _end = TimeOfDay.fromDateTime(chosen.add(length));
        });
        _message('Créneau appliqué. Vérifiez puis enregistrez.');
      }
      return;
    }
    setState(() => _saving = true);
    try {
      await PlanningRepository().save(session);
      if (mounted) Navigator.pop(context, true);
    } on PostgrestException catch (e) {
      if (mounted) {
        _message(e.code == '23P01' ? 'Ce créneau vient d’être occupé.' : 'Enregistrement refusé.');
      }
    } catch (_) {
      if (mounted) _message('Erreur de communication. Rien n’a été enregistré.');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Widget _pick(String label, String value, Future<void> Function() onTap) => ListTile(
        title: Text(label),
        trailing: Text(value),
        onTap: onTap,
      );

  Widget _field(TextEditingController c, String label) => Padding(
        padding: const EdgeInsets.only(top: 12),
        child: TextFormField(controller: c, decoration: InputDecoration(labelText: label)),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.session == null ? 'Nouvelle séance' : 'Modifier la séance')),
      body: Form(
        key: _form,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _title,
              decoration: const InputDecoration(labelText: 'Matière ou activité *'),
              validator: (v) => (v ?? '').trim().isEmpty ? 'Champ obligatoire' : null,
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _type,
              decoration: const InputDecoration(labelText: 'Type *'),
              items: [for (final t in activityTypes) DropdownMenuItem(value: t, child: Text(t))],
              onChanged: (v) => _type = v!,
            ),
            _pick('Date *', '${_day.day}/${_day.month}/${_day.year}', () async {
              final d = await showDatePicker(
                  context: context, initialDate: _day, firstDate: DateTime(2025), lastDate: DateTime(2035));
              if (d != null) setState(() => _day = d);
            }),
            _pick('Heure de début *', _start.format(context), () async {
              final t = await showTimePicker(context: context, initialTime: _start);
              if (t != null) setState(() => _start = t);
            }),
            _pick('Heure de fin *', _end.format(context), () async {
              final t = await showTimePicker(context: context, initialTime: _end);
              if (t != null) setState(() => _end = t);
            }),
            _field(_room, 'Salle'),
            _field(_teacher, 'Enseignant'),
            _field(_notes, 'Notes'),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: _saving ? null : _save,
              child: Text(_saving ? 'Enregistrement...' : 'Enregistrer'),
            ),
          ],
        ),
      ),
    );
  }
}
