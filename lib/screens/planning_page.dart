import 'package:flutter/material.dart';

import '../models/planning_session.dart';
import '../repositories/planning_repository.dart';
import 'session_form_page.dart';

class PlanningPage extends StatefulWidget {
  const PlanningPage({super.key});

  @override
  State<PlanningPage> createState() => _PlanningPageState();
}

class _PlanningPageState extends State<PlanningPage> {
  final _repo = PlanningRepository();
  List<PlanningSession> _all = [];
  DateTime _day = DateUtils.dateOnly(DateTime.now());
  bool _week = false, _loading = true;
  String? _error;

  static const _days = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];
  String _label(DateTime d) => '${_days[d.weekday - 1]} ${d.day}/${d.month}/${d.year}';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await _repo.getSessions();
      if (!mounted) return;
      setState(() {
        _all = data;
        _error = null;
      });
    } catch (_) {
      if (mounted) setState(() => _error = 'Impossible de charger le planning.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openForm([PlanningSession? session]) async {
    final saved = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => SessionFormPage(session: session, existing: _all, initialDay: _day),
      ),
    );
    if (saved == true) _load();
  }

  Future<void> _delete(PlanningSession s) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Supprimer la séance ?'),
        content: Text('${s.title}, ${_label(s.start)} à ${PlanningSession.hhmm(s.start)}'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Annuler')),
          TextButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Supprimer')),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await _repo.delete(s.id!);
      await _load();
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('La suppression a échoué.')));
    }
  }

  Widget _card(PlanningSession s, PlanningSession? next) {
    final colors = Theme.of(context).colorScheme;
    final details = [s.activityType, if (s.room != null) 'Salle ${s.room}', ?s.teacher, ?s.notes];
    final now = DateTime.now();
    final status = s.id == next?.id
        ? 'Prochaine séance'
        : s.end.isBefore(now)
            ? 'Terminée'
            : s.start.isAfter(now)
                ? 'À venir'
                : 'En cours';
    return Card(
      color: s.id == next?.id ? colors.primaryContainer : null,
      child: ListTile(
        onTap: () => _openForm(s),
        leading: Text('${PlanningSession.hhmm(s.start)}\n${PlanningSession.hhmm(s.end)}'),
        title: Text(s.title),
        subtitle: Text('${details.join(', ')}\n$status'),
        isThreeLine: true,
        trailing: IconButton(
          tooltip: 'Supprimer',
          icon: const Icon(Icons.delete_outline),
          onPressed: () => _delete(s),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final monday = DateTime(_day.year, _day.month, _day.day - _day.weekday + 1);
    final days = _week
        ? List.generate(7, (i) => DateTime(monday.year, monday.month, monday.day + i))
        : [_day];
    final next = _all.where((s) => s.start.isAfter(DateTime.now())).firstOrNull;
    final step = _week ? 7 : 1;
    void move(int n) => setState(() => _day = DateTime(_day.year, _day.month, _day.day + n));

    return Scaffold(
      appBar: AppBar(
        title: const Text('Mon planning'),
        actions: [IconButton(onPressed: _load, icon: const Icon(Icons.refresh))],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _loading || _error != null ? null : () => _openForm(),
        child: const Icon(Icons.add),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(8),
            child: SegmentedButton<bool>(
              segments: const [
                ButtonSegment(value: false, label: Text('Jour')),
                ButtonSegment(value: true, label: Text('Semaine')),
              ],
              selected: {_week},
              onSelectionChanged: (v) => setState(() => _week = v.first),
            ),
          ),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              IconButton(onPressed: () => move(-step), icon: const Icon(Icons.chevron_left)),
              TextButton(
                onPressed: () async {
                  final picked = await showDatePicker(
                    context: context,
                    initialDate: _day,
                    firstDate: DateTime(2025),
                    lastDate: DateTime(2035),
                  );
                  if (picked != null) setState(() => _day = picked);
                },
                child: Text(_week ? 'Semaine du ${monday.day}/${monday.month}' : _label(_day)),
              ),
              IconButton(onPressed: () => move(step), icon: const Icon(Icons.chevron_right)),
            ],
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(child: TextButton(onPressed: _load, child: Text('$_error Réessayer')))
                    : _all.isEmpty
                        ? const Center(child: Text('Aucune séance enregistrée. Ajoutez la première avec +.'))
                        : ListView(
                            padding: const EdgeInsets.fromLTRB(12, 0, 12, 88),
                            children: [
                              for (final d in days) ...[
                                if (_week)
                                  Padding(
                                    padding: const EdgeInsets.only(top: 12),
                                    child: Text(_label(d), style: Theme.of(context).textTheme.titleMedium),
                                  ),
                                ..._all
                                    .where((s) => DateUtils.isSameDay(s.start, d))
                                    .map((s) => _card(s, next)),
                                if (!_all.any((s) => DateUtils.isSameDay(s.start, d)))
                                  const ListTile(title: Text('Aucune séance ce jour.')),
                              ],
                            ],
                          ),
          ),
        ],
      ),
    );
  }
}
