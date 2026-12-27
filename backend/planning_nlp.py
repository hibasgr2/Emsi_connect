"""Compréhension du français par règles : déterministe, testable, sans hallucination."""
import re
import unicodedata
from datetime import date, timedelta

DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MONTHS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
          "aout", "septembre", "octobre", "novembre", "decembre"]
NUM = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7}
N = r"(\d+|une?|deux|trois|quatre|cinq|six|sept)"
STOP = set("""je j ai tu il y t mon ma mes le la les l un une des de d du au aux en et ou a
quel quels quelle quelles est sont dans salle quand heure heures commence premier prochain prochaine
prochains combien seance seances cours td tp examen exam controle revision revisions reviser activite
activites planning resume moi cette ce cet semaine jour jours journee journees matin soir apres midi
aujourd hui demain libre libres disponible disponibilite creneau creneaux pause dejeuner duree ajoute
ajouter planifie programme mets cree deplace reporte decale annule supprime retire efface change
modifie prolonge raccourcis renomme peux veux voudrais souhaite vous pour avec sur entre vers pendant
qu que qui suis sept trois cinq deux quatre six projet min minutes pas plus trouve trouver organise
organisation propose repartis prepare travailler travail sans avant adapte matiere matieres plait
merci seulement chaque nouvelle nouveau mettre faire horaire volume total enseignant prof""".split())


class InvalidDate(ValueError):
    pass


def norm(text):
    """Minuscules sans accents, en conservant la longueur (les positions restent valables)."""
    text = text.replace("’", "'").lower()
    return "".join(unicodedata.normalize("NFD", c)[0] for c in text)


def to_int(word):
    return NUM.get(word) or int(word)


def blank(text, match):
    a, b = match.span()
    return text[:a] + " " * (b - a) + text[b:]


def parse(original, today):
    original = original.replace("’", "'")
    t = norm(original)
    p = {"original": original, "text": t, "dates": [], "start": None, "end": None, "duration": None,
         "win_start": None, "win_end": None, "period": None, "range": None,
         "room": None, "teacher": None, "type": None}
    rest = t

    # Salle et enseignant
    m = re.search(r"\b(?:en|salle)\s+(?:salle\s+)?(amphi\s*\w+|[a-z]{1,3}[- ]?\d{1,3})\b", rest)
    if m:
        p["room"] = original[m.start(1):m.end(1)].upper()
        rest = blank(rest, m)
    m = re.search(r"\b(?:avec|par)\s+((?:m\.|mme|mr|monsieur|madame|prof)\s+[\w-]+)", rest)
    if m:
        p["teacher"] = original[m.start(1):m.end(1)]
        rest = blank(rest, m)

    # Périodes
    monday = today - timedelta(days=today.weekday())
    m = re.search(r"semaine prochaine", rest)
    if m:
        p["range"] = (monday + timedelta(7), monday + timedelta(13))
        rest = blank(rest, m)
    m = re.search(r"(?:cette|la|de la|ma) semaine|semaine", rest)
    if m:
        p["range"] = (monday, monday + timedelta(6))
        rest = blank(rest, m)
    m = re.search(N + r"\s+prochains jours", rest)
    if m:
        p["range"] = (today, today + timedelta(to_int(m[1]) - 1))
        rest = blank(rest, m)

    # Dates
    pattern = (r"\b(apres[- ]demain|demain|aujourd'hui|ce soir|ce matin|cet apres-midi|"
               r"(?:" + "|".join(DAYS) + r")(?:\s+prochain)?|\d{1,2}/\d{1,2}(?:/\d{4})?|"
               r"(?:1er|\d{1,2})\s+(?:" + "|".join(MONTHS) + r")(?:\s+\d{4})?)\b")
    for m in list(re.finditer(pattern, rest)):
        word = m[1]
        if word.startswith("apres"):
            d = today + timedelta(2)
        elif word == "demain":
            d = today + timedelta(1)
        elif word.startswith(("aujourd", "ce ", "cet ")):
            d = today
            if word != "aujourd'hui":
                p["period"] = word.split()[1]
        elif word.split()[0] in DAYS:
            delta = (DAYS.index(word.split()[0]) - today.weekday()) % 7
            if "prochain" in word and delta == 0:
                delta = 7
            d = today + timedelta(delta)
        else:
            parts = re.split(r"[/\s]+", word.replace("1er", "1"))
            month = MONTHS.index(parts[1]) + 1 if parts[1] in MONTHS else int(parts[1])
            try:
                d = date(int(parts[2]) if len(parts) > 2 else today.year, month, int(parts[0]))
                if len(parts) == 2 and d < today:
                    d = d.replace(year=today.year + 1)
            except ValueError:
                raise InvalidDate(word)
        p["dates"].append(d)
        rest = blank(rest, m)

    m = re.search(r"\b(matin|apres-midi|soir)\b", rest)
    if m:
        p["period"] = m[1]
        rest = blank(rest, m)

    def clock(h, mn):
        value = int(h) * 60 + int(mn or 0)
        if int(h) > 23 or int(mn or 0) > 59:
            raise InvalidDate("heure")
        return value

    H = r"\s*(?:h|heures?|:)"
    m = (re.search(r"\b(?:de|entre)\s+(\d{1,2})(?:" + H + r")?\s*(\d{2})?\s*(?:a|et|-|jusqu'a)\s*(\d{1,2})" + H + r"\s*(\d{2})?", rest)
         or re.search(r"\b(\d{1,2})" + H + r"\s*(\d{2})?\s*(?:a|-)\s*(\d{1,2})" + H + r"\s*(\d{2})?", rest))
    if m:
        p["start"], p["end"] = clock(m[1], m[2]), clock(m[3], m[4])
        rest = blank(rest, m)

    # Durées
    m = re.search(r"\b" + N + r"\s*heures?(\s+et\s+demie)?", rest)
    if m:
        p["duration"] = to_int(m[1]) * 60 + (30 if m[2] else 0)
        rest = blank(rest, m)
    m = m or re.search(r"(?:pendant|duree de)\s+(\d)\s*h\s*(\d{2})?|\b(\d)h(\d{2})?(?=\s+de\s)", rest)
    if m and p["duration"] is None:
        p["duration"] = int(m[1] or m[3]) * 60 + int(m[2] or m[4] or 0)
        rest = blank(rest, m)
    m = re.search(r"\b(\d+)\s*(?:minutes?|min)\b", rest)
    if m:
        p["duration"] = (p["duration"] or 0) + int(m[1])
        rest = blank(rest, m)

    # Contraintes horaires puis heure isolée
    for key, words in (("win_end", r"sans [\w ]*?apres|pas apres|avant|jusqu'a"),
                       ("win_start", r"apres|a partir de")):
        m = re.search(r"(?:" + words + r")\s+(\d{1,2})\s*h\s*(\d{2})?", rest)
        if m:
            p[key] = clock(m[1], m[2])
            rest = blank(rest, m)
    m = re.search(r"\b(\d{1,2})\s*(?:h|:)\s*(\d{2})?", rest)
    if m and p["start"] is None:
        p["start"] = clock(m[1], m[2])
        rest = blank(rest, m)

    for name, words in (("Examen", r"examen|exam\b|controle"), ("Révision", r"revis"),
                        ("TP", r"\btp\b"), ("TD", r"\btd\b"),
                        ("Projet", r"\bprojet\b|\bpfa\b"), ("Cours", r"\bcours\b")):
        if re.search(words, t):
            p["type"] = name
            break
    p["rest"] = rest
    p["words"] = words_of(rest, original)
    return p


def words_of(rest, original):
    """Mots porteurs de sens (le sujet), avec leur écriture d'origine."""
    return [original[m.start():m.end()] for m in re.finditer(r"[a-z0-9+#]+", rest)
            if m[0] not in STOP and (len(m[0]) > 1 or m[0] == "c")]


VERB = r"^\s*(?:peux[- ]tu\s+|je (?:veux|voudrais)\s+)?"
SESSION = r"cours|seance|examen|\btd\b|\btp\b|revision|planning|emploi du temps"


def intent(text):
    t = norm(text)
    rules = [
        ("delete", VERB + r"(annule|supprime|retire|efface)"),
        ("move", VERB + r"(deplace|reporte|decale)"),
        ("modify", VERB + r"(change|modifie|prolonge|raccourci|renomme)"),
        ("add", VERB + r"(ajoute|ajouter|planifie|mets\b|cree\b)"),
        ("recommend", r"organise|organisation|propose[- ]moi|repartis|programme de revision|planning de revision|prepare[- ]moi un (?:programme|planning)|(?:souhaite|veux) reviser|creneau.*(?:travailler|reviser)"),
        ("least", r"moins charge"),
        ("lunch", r"pause"),
        ("hours", r"volume horaire|combien d'heures"),
        ("free", r"\blibre|disponib|creneau"),
        ("next", r"prochaine? (?:cours|seance|examen|td|tp|revision)"),
        ("room", r"quelle salle"),
        ("first", r"a quelle heure"),
        ("count", r"combien de (?:seances|cours|examens|td|tp)"),
        ("list", SESSION + r"|ai-je"),
    ]
    return next((name for name, rx in rules if re.search(rx, t)), None)
