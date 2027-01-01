
from datetime import datetime, date, time, timedelta

from core import database


def get_upcoming_sessions(limit=5):
    """Return scheduled sessions from now onwards."""

    now = datetime.now()
    sessions = database.get_sessions(status="scheduled")

    upcoming = []

    for session in sessions:
        try:
            start = datetime.combine(
                date.fromisoformat(session["session_date"]),
                time.fromisoformat(session["start_time"])
            )

            if start >= now:
                upcoming.append((start, session))

        except (ValueError, TypeError):
            continue

    upcoming.sort(key=lambda item: item[0])

    return [session for _, session in upcoming[:limit]]


def get_next_session():
    sessions = get_upcoming_sessions(limit=1)
    return sessions[0] if sessions else None


def get_today_sessions():
    return database.get_sessions(session_date=date.today().isoformat())


def get_overdue_sessions():
    now = datetime.now()
    sessions = database.get_sessions(status="scheduled")
    overdue = []

    for session in sessions:
        try:
            start = datetime.combine(
                date.fromisoformat(session["session_date"]),
                time.fromisoformat(session["start_time"])
            )

            end = start + timedelta(minutes=int(session["duration"]))

            if end < now:
                overdue.append(session)

        except (ValueError, TypeError):
            continue

    return overdue


def get_total_planned_minutes(session_date=None):
    sessions = database.get_sessions(session_date=session_date)
    return sum(
        int(session["duration"])
        for session in sessions
        if session["status"] == "scheduled"
    )


def get_completed_sessions(session_date=None):
    return database.get_sessions(
        session_date=session_date,
        status="completed"
    )


def get_weekly_summary():
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    sessions = database.get_sessions()
    summary = {}

    for offset in range(7):
        current_day = week_start + timedelta(days=offset)
        summary[current_day.isoformat()] = {
            "planned": 0,
            "completed": 0,
            "minutes": 0
        }

    for session in sessions:
        day = session["session_date"]

        if day not in summary:
            continue

        summary[day]["planned"] += 1

        if session["status"] == "completed":
            summary[day]["completed"] += 1
            summary[day]["minutes"] += int(session["duration"])

    return summary


def mark_overdue_as_missed():
    """Mark sessions missed after their scheduled end time."""

    overdue = get_overdue_sessions()

    for session in overdue:
        database.update_session(
            session["id"],
            status="missed"
        )

    return len(overdue)

