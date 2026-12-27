"""Scénarios de validation sans Supabase ni Ollama :  python test_planning.py"""
from datetime import datetime

from planning_agent import handle

NOW = datetime(2027, 1, 11, 7, 0)  # un lundi


class FakeStore:
    def __init__(self):
        self.rows, self.n = [], 0

    def list_sessions(self):
        return sorted((dict(r) for r in self.rows), key=lambda r: (r["session_date"], r["start_time"]))

    def add_many(self, rows):
        for r in rows:
            self.n += 1
            self.rows.append({**r, "id": str(self.n)})

    def update(self, sid, values):
        next(r for r in self.rows if r["id"] == sid).update(values)

    def delete(self, sid):
        self.rows = [r for r in self.rows if r["id"] != sid]


def seed(store):
    data = [("Flutter", "11", "09:00", "11:00", "Cours", "A1"), ("Réseaux", "11", "14:00", "16:00", "TD", "C3"),
            ("Flutter", "12", "08:30", "10:30", "TP", "Lab2"), ("Java", "12", "14:00", "16:00", "Cours", None),
            ("Bases de données", "13", "09:00", "12:00", "Cours", None),
            ("Développement mobile", "13", "14:00", "16:00", "Cours", "B7"),
            ("Cloud", "14", "10:00", "12:00", "TD", None), ("Révision SQL", "15", "10:00", "11:00", "Révision", None),
            ("Anglais", "15", "14:00", "15:30", "Cours", None), ("Examen Java", "18", "09:00", "11:00", "Examen", "A2")]
    store.add_many([{"title": t, "session_date": f"2027-01-{d}", "start_time": a, "end_time": b,
                     "activity_type": k, "room": r} for t, d, a, b, k, r in data])


store, state = FakeStore(), {}
assert "Aucune séance" in handle("Quels sont mes cours aujourd'hui ?", store, state, NOW)[0]
seed(store)


def say(text):
    answer, _ = handle(text, store, state, NOW)
    print(f"\n> {text}\n{answer}")
    return answer


def count():
    return len(store.rows)


assert "Flutter" in say("Quels sont mes cours aujourd'hui ?")
assert "Java" in say("Quels sont mes cours demain ?")
assert "Anglais" in say("Ai-je cours vendredi après-midi ?")
assert "B7" in say("Dans quelle salle ai-je cours de développement mobile ?")
assert "08:30" in say("À quelle heure commence mon premier cours demain ?")
assert "Examen Java" in say("Quand est mon prochain examen ?")
assert "9 séance" in say("Combien de séances ai-je cette semaine ?")
assert "08:00-08:30" in say("Quand suis-je libre demain ?")
assert "vendredi" not in say("Ai-je deux heures de libre vendredi ?").lower()
assert "occupé" in say("Suis-je disponible demain entre 14h et 16h ?")
assert "11:00-14:00" in say("Quelle est la durée de ma pause déjeuner aujourd'hui ?")
assert "16 h 30" in say("Combien d'heures de cours ai-je cette semaine ?")
say("Trouve-moi un créneau de 90 minutes cette semaine.")
say("Quelle est ma journée la moins chargée ?")

say("Ajoute une séance de révision Java demain de 16h à 18h.")
say("Annuler"); assert count() == 10
say("Ajoute une séance de révision Java.")
say("demain"); assert "Conflit" in say("de 14h à 16h")
say("1"); say("Confirmer"); assert count() == 11
say("Change la salle de mon cours Flutter de demain en B12."); say("oui")
assert any(r["room"] == "B12" for r in store.rows)
say("Prolonge ma séance de révision Java de 30 minutes."); say("oui")
assert "Plusieurs" in say("Supprime mon cours Flutter"); say("1"); say("Annuler"); assert count() == 11
say("Déplace ma séance de révision de vendredi à samedi."); say("oui")
assert any(r["title"] == "Révision SQL" and r["session_date"] == "2027-01-16" for r in store.rows)
say("Annule ma séance de révision de samedi."); assert count() == 11; say("oui"); assert count() == 10
assert "valide" in say("Ajoute un cours de chimie le 31/02 de 8h à 10h")
say("Organise-moi trois heures de révision Java cette semaine."); assert count() == 10
say("oui"); assert count() > 10
say("Je souhaite réviser Java et Réseaux cette semaine sans travailler après 17h."); say("non")
say("Propose-moi un planning de révision avant mon prochain examen."); say("non")
say("Quels sont mes cours demain ?"); say("Et mercredi ?")
assert "Quelle matière" in say("Répartis cinq heures de révision sur les trois prochains jours.")
assert "Proposition" in say("Java"); say("non")
assert "Travail PFA" in say("Trouve-moi un créneau pour travailler sur mon PFA."); say("non")
print("\nTOUS LES SCÉNARIOS SONT PASSÉS")
