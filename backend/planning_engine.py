"""Calculs purs sur le planning (les heures sont en minutes depuis minuit)."""
from datetime import date, timedelta

DAY_START, DAY_END = 8 * 60, 18 * 60


def minutes(value):
    h, m = str(value).split(":")[:2]
    return int(h) * 60 + int(m)


def hhmm(value):
    return f"{value // 60:02d}:{value % 60:02d}"


def length(total):
    h, m = divmod(total, 60)
    return f"{h} h {m:02d}" if h else f"{m} min"


def of_day(sessions, day):
    rows = [s for s in sessions if s["session_date"] == day.isoformat()]
    return sorted(rows, key=lambda s: s["start_time"])


def conflicts(sessions, day, start, end, exclude=None):
    return [s for s in of_day(sessions, day) if s.get("id") != exclude
            and start < minutes(s["end_time"]) and minutes(s["start_time"]) < end]


def free_slots(sessions, day, start=DAY_START, end=DAY_END, busy=()):
    taken = sorted([(minutes(s["start_time"]), minutes(s["end_time"]))
                    for s in of_day(sessions, day)] + list(busy))
    slots, cursor = [], start
    for a, b in taken:
        if a > cursor and cursor < end:
            slots.append((cursor, min(a, end)))
        cursor = max(cursor, b)
    if cursor < end:
        slots.append((cursor, end))
    return slots


def day_window(day, now, start=DAY_START, end=DAY_END):
    """Ne jamais proposer un créneau déjà passé."""
    if day < now.date():
        return end, end
    if day == now.date():
        rounded = (now.hour * 60 + now.minute + 14) // 15 * 15
        start = max(start, rounded)
    return start, end


def alternatives(sessions, day, start, duration, now, exclude=None, count=3):
    others = [s for s in sessions if s.get("id") != exclude]
    found = []
    for offset in range(14):
        d = day + timedelta(offset)
        options = [min(max(start, a), b - duration)
                   for a, b in free_slots(others, d, *day_window(d, now))
                   if b - a >= duration]
        for s in sorted(options, key=lambda x: abs(x - start)):
            found.append((d, s, s + duration))
            if len(found) == count:
                return found
    return found


def plan_blocks(sessions, days, total, subjects, now, start=DAY_START, end=DAY_END):
    """Répartit `total` minutes en blocs de 2 h max, un bloc par jour et par tour."""
    planned, fake, remaining, turn = [], list(sessions), total, 0
    progress = True
    while remaining > 0 and progress:
        progress = False
        for day in days:
            if remaining <= 0:
                break
            size = min(120, remaining)
            slots = free_slots(fake, day, *day_window(day, now, start, end),
                               busy=[(12 * 60, 13 * 60)])
            slot = next(((a, b) for a, b in slots if b - a >= size), None)
            if not slot:
                continue
            block = {"title": f"Révision {subjects[turn % len(subjects)]}",
                     "session_date": day.isoformat(), "start_time": hhmm(slot[0]),
                     "end_time": hhmm(slot[0] + size), "activity_type": "Révision"}
            planned.append(block)
            fake.append(block)
            remaining -= size
            turn += 1
            progress = True
    return planned, remaining


def describe(s, with_date=True):
    day = date.fromisoformat(s["session_date"])
    names = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    text = f"{names[day.weekday()]} {day:%d/%m} " if with_date else ""
    text += f"{str(s['start_time'])[:5]}-{str(s['end_time'])[:5]} : {s['title']} ({s['activity_type']})"
    if s.get("room"):
        text += f", salle {s['room']}"
    if s.get("teacher"):
        text += f", {s['teacher']}"
    return text
