
from datetime import date, timedelta
from core import database, scheduler


def get_subject_statistics():
    subjects = database.get_subjects()
    sessions = database.get_sessions()

    statistics = []

    for subject in subjects:
        subject_sessions = [
            session for session in sessions
            if session["subject_id"] == subject["id"]
        ]

        completed = [
            session for session in subject_sessions
            if session["status"] == "completed"
        ]

        missed = [
            session for session in subject_sessions
            if session["status"] == "missed"
        ]

        study_minutes = sum(
            int(session["duration"]) for session in completed
        )

        statistics.append({
            "subject": subject["name"],
            "completed": len(completed),
            "missed": len(missed),
            "planned": len(subject_sessions),
            "study_minutes": study_minutes
        })

    return statistics


def get_recommendations():
    recommendations = []
    statistics = get_subject_statistics()

    if not statistics:
        return [
            "Add your first subject to begin your study journey."
        ]

    for subject in statistics:
        name = subject["subject"]

        if subject["planned"] == 0:
            recommendations.append(
                f"Create a study plan for {name}."
            )

        if subject["missed"] >= 2:
            recommendations.append(
                f"Review your schedule for {name}. "
                "You have several missed sessions."
            )

        if (
            subject["planned"] > 0
            and subject["completed"] == 0
        ):
            recommendations.append(
                f"Try completing your first study session in {name}."
            )

    overdue = scheduler.get_overdue_sessions()

    if overdue:
        recommendations.append(
            f"You have {len(overdue)} overdue study session(s). "
            "Review and reschedule them."
        )

    if not recommendations:
        recommendations.append(
            "Great progress! Keep following your study timetable."
        )

    return recommendations


def get_revision_suggestions():
    revisions = database.get_revisions()
    today = date.today()

    suggestions = []

    for revision in revisions:
        if revision["completed"]:
            continue

        revision_date = date.fromisoformat(
            revision["revision_date"]
        )

        if revision_date <= today:
            suggestions.append({
                "subject": revision.get("subject_name") or "General",
                "chapter": revision["chapter"],
                "date": revision["revision_date"],
                "overdue": revision_date < today
            })

    return suggestions


def get_study_consistency():
    sessions = database.get_sessions()
    today = date.today()

    start_date = today - timedelta(days=6)

    completed_days = {
        session["session_date"]
        for session in sessions
        if session["status"] == "completed"
        and start_date.isoformat()
        <= session["session_date"]
        <= today.isoformat()
    }

    return round((len(completed_days) / 7) * 100, 1)


def get_daily_suggestion():
    recommendations = get_recommendations()

    return recommendations[0]

