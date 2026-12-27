"""Dialogue : intention -> calcul -> proposition -> confirmation -> exécution."""
import re
from datetime import date, datetime, timedelta

from planning_engine import (DAY_END, DAY_START, alternatives, conflicts, day_window, describe,
                             free_slots, hhmm, length, minutes, of_day, plan_blocks)
from planning_nlp import InvalidDate, intent, norm, parse, words_of

YES = r"(oui|confirmer|confirme|je confirme|ok|d'accord|valider|valide)"
NO = r"(non|annuler|annule|abandonne|laisse tomber)"
PERIODS = {"matin": (480, 720), "apres-midi": (720, 1080), "soir": (1020, 1320)}
CONFIRM = ["Confirmer", "Annuler"]


def window(p):
    start, end = PERIODS.get(p["period"], (DAY_START, DAY_END))
    return p["win_start"] or start, p["win_end"] or end


def span(start_day, end_day):
    return [start_day + timedelta(i) for i in range((end_day - start_day).days + 1)]


def match(sessions, words):
    scored = [(sum(norm(w) in norm(s["title"]) for w in words), s) for s in sessions]
    best = max((n for n, _ in scored), default=0)
    return [s for n, s in scored if n == best and n > 0]


def handle(text, store, state, now=None):
    """Retourne (réponse, choix proposés)."""
    now = now or datetime.now()
    t = norm(text).strip(" .!")

    pending = state.get("pending")
    if pending:
        if re.fullmatch(YES, t):
            state.pop("pending")
            return execute(pending, store), []
        if re.fullmatch(NO, t):
            state.pop("pending")
            return "Action annulée. Aucune donnée n'a été modifiée.", []
    choose = state.get("choose")
    if choose and t.isdigit() and 1 <= int(t) <= len(choose):
        state.pop("choose")
        return choose[int(t) - 1](), state.pop("buttons", CONFIRM)
    if choose and re.fullmatch(YES, t):
        return "Choisissez d'abord un numéro, ou Annuler.", [
            str(i) for i in range(1, len(choose) + 1)] + ["Annuler"]
    if re.fullmatch(NO, t):
        state.clear()
        return "D'accord, je ne modifie rien.", []
    state.pop("pending", None)  # une nouvelle demande abandonne l'ancienne proposition
    state.pop("choose", None)

    try:
        p = parse(text, now.date())
    except InvalidDate:
        return "Cette date ou cette heure n'est pas valide. Pouvez-vous en donner une autre ?", []

    kind = intent(text)
    draft = state.get("draft")
    if draft and kind is None:
        return fill_draft(draft, p, store, state, now)
    state.pop("draft", None)
    reco = state.pop("reco", None)  # réponse à « quelle matière ? »
    if reco and kind is None:
        p, kind = parse(f"{reco} {text}", now.date()), "recommend"
    last = state.get("last")
    if t.startswith("et ") and last:  # « Et vendredi ? »
        kind = last["intent"]
        p["type"] = p["type"] or last["type"]
        if not p["dates"] and last["date"]:
            p["dates"] = [last["date"]]
    if kind is None:
        return ("Je n'ai pas compris. Précisez : consulter, chercher un créneau libre, "
                "ajouter, modifier, déplacer ou supprimer une séance ?"), []
    state["last"] = {"intent": kind, "type": p["type"],
                     "date": p["dates"][0] if p["dates"] else None}

    sessions = store.list_sessions()
    if kind == "add":
        return fill_draft({}, p, store, state, now)
    if kind == "recommend":
        return recommend(p, sessions, state, now)
    if not sessions:
        return "Aucune séance n'est enregistrée dans votre planning.", []
    if kind in ("delete", "move", "modify"):
        return change(kind, p, sessions, state, now)
    return consult(kind, p, sessions, state, now), []


# ---------- Consultation et disponibilités ----------
def consult(kind, p, sessions, state, now):
    today = now.date()
    if p["dates"]:
        days = [p["dates"][0]]
    elif p["range"]:
        days = span(*p["range"])
    else:
        days = None
    week = span(today - timedelta(today.weekday()), today - timedelta(today.weekday()) + timedelta(6))
    start, end = window(p)
    upcoming = [s for s in sessions if datetime.fromisoformat(
        f"{s['session_date']}T{s['end_time']}") > now]

    if kind == "next":
        rows = [s for s in upcoming if p["type"] in (None, "Cours") or s["activity_type"] == p["type"]]
        rows = match(rows, p["words"]) or ([] if p["words"] else rows)
        return describe(rows[0]) if rows else "Aucune séance à venir de ce type."
    if kind == "room":
        pool = [s for d in days for s in of_day(sessions, d)] if days else upcoming
        rows = match(pool, p["words"]) if p["words"] else pool
        if not rows:
            return "Aucune séance correspondante dans votre planning."
        s = rows[0]
        return f"{describe(s)}" if s.get("room") else f"Aucune salle renseignée pour : {describe(s)}"
    if kind == "least":
        load = {d: sum(minutes(s["end_time"]) - minutes(s["start_time"]) for s in of_day(sessions, d))
                for d in (days or week) if d.weekday() < 6 and (p["range"] or d >= today)}
        if not load:
            load = {today: 0}
        best = min(load.values())
        names = ", ".join(f"{d:%d/%m}" for d, v in load.items() if v == best)
        return f"Journée(s) la moins chargée(s) : {names} ({length(best)} programmé)."
    if kind == "hours":
        rows = [s for d in (days or week) for s in of_day(sessions, d)]
        if p["type"] == "Cours":
            rows = [s for s in rows if s["activity_type"] in ("Cours", "TD", "TP")]
        elif p["type"]:
            rows = [s for s in rows if s["activity_type"] == p["type"]]
        totals = {}
        for s in rows:
            key = s["activity_type"]
            totals[key] = totals.get(key, 0) + minutes(s["end_time"]) - minutes(s["start_time"])
        detail = "\n".join(f"- {k} : {length(v)}" for k, v in totals.items())
        return f"Volume horaire : {length(sum(totals.values()))}\n{detail}".strip()
    if kind == "lunch":
        d = days[0] if days else today
        slots = free_slots(sessions, d, 11 * 60, 15 * 60)
        if slots == [(660, 900)]:
            return "Aucune séance entre 11:00 et 15:00 : votre pause n'est pas limitée."
        if not slots:
            return "Aucune pause entre 11:00 et 15:00."
        a, b = max(slots, key=lambda x: x[1] - x[0])
        return f"Pause déjeuner du {d:%d/%m} : {hhmm(a)}-{hhmm(b)} ({length(b - a)})."
    if kind == "free":
        if p["start"] is not None and p["end"] is not None:
            d = days[0] if days else today
            busy = conflicts(sessions, d, p["start"], p["end"])
            if not busy:
                return f"Oui, vous êtes libre le {d:%d/%m} de {hhmm(p['start'])} à {hhmm(p['end'])}."
            return "Non, ce créneau est occupé :\n" + "\n".join(describe(s) for s in busy)
        lines = []
        for d in days or [today]:
            if len(days or []) > 1 and d.weekday() == 6:
                continue
            slots = [(a, b) for a, b in free_slots(sessions, d, *day_window(d, now, start, end))
                     if b - a >= (p["duration"] or 1)]
            if slots:
                lines.append(f"{d:%d/%m} : " + ", ".join(
                    f"{hhmm(a)}-{hhmm(b)} ({length(b - a)})" for a, b in slots))
        return "Créneaux libres :\n" + "\n".join(lines) if lines else "Aucun créneau disponible sur cette période."

    if kind == "list" and not days:
        rows = upcoming
    else:
        rows = [s for d in (days or week) for s in of_day(sessions, d)]
    if p["type"] not in (None, "Cours"):
        rows = [s for s in rows if s["activity_type"] == p["type"]]
    if p["words"]:
        rows = match(rows, p["words"])
    if p["period"] or p["win_start"]:
        rows = [s for s in rows if minutes(s["start_time"]) < end and minutes(s["end_time"]) > start]
    if not rows:
        return "Aucune séance enregistrée pour cette demande."
    if kind == "count":
        return f"Vous avez {len(rows)} séance(s) sur cette période."
    if kind == "first":
        return "Votre première séance : " + describe(rows[0])
    state["last_id"] = rows[0]["id"] if len(rows) == 1 else None
    return "\n".join(f"- {describe(s)}" for s in rows)


# ---------- Ajout ----------
def fill_draft(draft, p, store, state, now):
    for key in ("start", "end", "duration", "room", "teacher", "type"):
        if p[key] is not None:
            draft[key] = p[key]
    if p["dates"]:
        draft["date"] = p["dates"][-1]
    if p["words"]:
        draft["subject"] = " ".join(p["words"])
    state["draft"] = draft
    if "subject" not in draft:
        return "Quelle est la matière ou l'activité ?", []
    if "type" not in draft:
        return "Quel type : Cours, TD, TP, Examen, Révision, Projet ou Autre ?", []
    if "date" not in draft:
        return "Pour quelle date ?", []
    if "start" not in draft:
        return "À quelle heure commence la séance ?", []
    end = draft.get("end") or (draft["start"] + draft["duration"] if draft.get("duration") else None)
    if end is None:
        return "Quelle est l'heure de fin (ou la durée) ?", []
    if not draft["start"] < end <= 24 * 60 - 1:
        draft.pop("end", None)
        return "L'heure de fin doit suivre l'heure de début. Quelle heure de fin ?", []
    state.pop("draft")
    subject, kind = draft["subject"], draft["type"]
    title = subject if kind in ("Cours", "Autre") or norm(kind) in norm(subject) else f"{kind} {subject}"
    row = {"title": title[0].upper() + title[1:], "activity_type": kind, "room": draft.get("room"),
           "teacher": draft.get("teacher")}
    return propose("add", row, None, draft["date"], draft["start"], end, store.list_sessions(), state, now)


def propose(op, row, sid, day, start, end, sessions, state, now):
    """Vérifie les conflits, puis demande confirmation (ou propose des alternatives)."""
    def recap(d, a, b):
        full = {**row, "session_date": d.isoformat(), "start_time": hhmm(a), "end_time": hhmm(b)}
        state["pending"] = {"op": op, "id": sid, "rows": [full]}
        verb = {"add": "Ajout", "update": "Modification"}[op]
        return f"{verb} à confirmer :\n{describe(full)}"

    if datetime.combine(day, datetime.min.time()) + timedelta(minutes=end) <= now:
        return "Ce créneau est déjà passé. Pouvez-vous indiquer une autre date ?", []
    busy = conflicts(sessions, day, start, end, sid)
    if not busy:
        return recap(day, start, end), CONFIRM
    options = alternatives(sessions, day, start, end - start, now, sid)
    message = "Conflit horaire avec :\n" + "\n".join(f"- {describe(s)}" for s in busy)
    if not options:
        return message + "\nAucun créneau équivalent dans les 14 prochains jours.", []
    message += "\nAlternatives :\n" + "\n".join(
        f"{i}. {d:%d/%m} {hhmm(a)}-{hhmm(b)}" for i, (d, a, b) in enumerate(options, 1))
    state["choose"] = [lambda o=o: recap(*o) for o in options]
    return message, [str(i) for i in range(1, len(options) + 1)] + ["Annuler"]


# ---------- Modification, déplacement, suppression ----------
def change(kind, p, sessions, state, now):
    today = now.date().isoformat()
    pool = [s for s in sessions if s["session_date"] >= today]
    # Pour un déplacement, une seule date désigne la destination
    source = p["dates"][0] if p["dates"] and (kind != "move" or len(p["dates"]) > 1) else None
    if source:
        pool = [s for s in pool if s["session_date"] == source.isoformat()]
    if p["period"] == "soir":
        pool = [s for s in pool if minutes(s["start_time"]) >= 17 * 60]
    if p["type"] not in (None, "Cours"):
        pool = [s for s in pool if s["activity_type"] == p["type"]]
    words = [w for w in p["words"] if norm(w) not in ("enseignant", "salle")]
    if words:
        pool = match(pool, words)
    elif not (source or p["type"]):
        pool = [s for s in pool if s["id"] == state.get("last_id")]
    if not pool:
        return "Je ne trouve aucune séance correspondante. Précisez la matière et la date.", []

    def act(s):
        state["last_id"] = s["id"]
        if kind == "delete":
            state["pending"] = {"op": "delete", "id": s["id"], "rows": [s]}
            return f"Suppression à confirmer :\n{describe(s)}", CONFIRM
        old_start, old_end = minutes(s["start_time"]), minutes(s["end_time"])
        day = date.fromisoformat(s["session_date"])
        start, end = old_start, old_end
        if kind == "move" and p["dates"]:
            day = p["dates"][-1]
        if p["start"] is not None:
            start = p["start"]
            end = p["end"] or start + old_end - old_start
        if p["duration"]:
            if re.search("prolonge", p["text"]):
                end += p["duration"]
            elif re.search("raccourci", p["text"]):
                end -= p["duration"]
            else:
                end = start + p["duration"]
        row = {k: s.get(k) for k in ("title", "activity_type", "room", "teacher", "notes")}
        row["room"] = p["room"] or row["room"]
        row["teacher"] = p["teacher"] or row["teacher"]
        unchanged = (day.isoformat(), start, end, row["room"], row["teacher"]) == (
            s["session_date"], old_start, old_end, s.get("room"), s.get("teacher"))
        if unchanged:
            return "Que voulez-vous changer : la date, l'heure, la durée, la salle ou l'enseignant ?", []
        if not 0 <= start < end < 24 * 60:
            return "Ces horaires ne sont pas cohérents.", []
        return propose("update", row, s["id"], day, start, end, sessions, state, now)

    if len(pool) == 1:
        return act(pool[0])
    pool = pool[:6]

    def pick(s):
        reply, state["buttons"] = act(s)
        return reply

    state["choose"] = [lambda s=s: pick(s) for s in pool]
    listing = "\n".join(f"{i}. {describe(s)}" for i, s in enumerate(pool, 1))
    return f"Plusieurs séances correspondent. Laquelle ?\n{listing}", [
        str(i) for i in range(1, len(pool) + 1)] + ["Annuler"]


# ---------- Recommandations ----------
def recommend(p, sessions, state, now):
    today = now.date()
    start, end = window(p)
    parts = re.split(r"\bet\b|,", p["rest"])
    original_words = p["words"]
    subjects = []
    for part in parts:
        keys = re.findall(r"[a-z0-9+#]+", part)
        found = [w for w in original_words if norm(w) in keys]
        if found:
            subjects.append(" ".join(found))
    total = p["duration"]
    if re.search("examen", p["text"]):
        exams = [s for s in sessions if s["activity_type"] == "Examen" and s["session_date"] > today.isoformat()]
        if not exams:
            return "Aucun examen à venir n'est enregistré dans votre planning.", []
        exam_day = date.fromisoformat(exams[0]["session_date"])
        days = span(today, exam_day - timedelta(1))[-7:]
        subjects = subjects or [exams[0]["title"].replace("Examen ", "")]
        total = total or 360
    elif p["dates"]:
        days = [p["dates"][0]]
        total = total or 180
    else:
        days = span(*p["range"]) if p["range"] else span(today, today + timedelta(6))
        total = total or 120 * max(1, len(subjects))
    days = [d for d in days if d >= today and (d.weekday() < 6 or len(days) <= 3)]
    if re.search("deux matieres", p["text"]) and len(subjects) < 2:
        state["reco"] = p["original"]
        return "Quelles sont les deux matières à réviser ?", []
    if not subjects:
        if not re.search("journee|organis|programme|planning", p["text"]):
            state["reco"] = p["original"]
            return "Quelle matière ou quel projet voulez-vous travailler ?", []
        subjects = ["personnelle"]
    rows, missing = plan_blocks(sessions, days, total, subjects, now, start, end)
    rows.sort(key=lambda r: (r["session_date"], r["start_time"]))
    for r in rows:
        if "pfa" in norm(r["title"]):
            r.update(title="Travail PFA", activity_type="Projet")
    if not rows:
        return "Impossible : aucun créneau libre ne respecte ces contraintes.", []
    state["pending"] = {"op": "add", "id": None, "rows": rows}
    existing = [describe(s) for d in days for s in of_day(sessions, d)] if len(days) == 1 else []
    message = "".join(f"Déjà prévu : {x}\n" for x in existing)
    message += "Proposition (rien n'est encore enregistré) :\n" + "\n".join(f"- {describe(r)}" for r in rows)
    if missing:
        message += f"\nIl manque {length(missing)} : pas assez de temps libre."
    return message, CONFIRM


# ---------- Exécution après confirmation ----------
def execute(pending, store):
    op, rows = pending["op"], pending["rows"]
    try:
        if op == "delete":
            store.delete(pending["id"])
            return "Séance supprimée."
        sessions = store.list_sessions()  # le planning a pu changer entre-temps
        for r in rows:
            if conflicts(sessions, date.fromisoformat(r["session_date"]),
                         minutes(r["start_time"]), minutes(r["end_time"]), pending["id"]):
                return "Le planning a changé : ce créneau est maintenant occupé. Rien n'a été modifié."
        if op == "add":
            store.add_many(rows)
            return f"{len(rows)} séance(s) ajoutée(s)."
        store.update(pending["id"], rows[0])
        return "Séance mise à jour."
    except Exception as error:
        print("Erreur planning :", type(error).__name__)
        return "Échec de l'enregistrement : l'opération n'a pas été effectuée. Réessayez."
