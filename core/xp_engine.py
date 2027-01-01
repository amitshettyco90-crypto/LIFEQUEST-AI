
from datetime import date, timedelta
from core import database


RANKS = [
    ("Bronze", 0),
    ("Silver", 500),
    ("Gold", 1500),
    ("Platinum", 3500),
    ("Diamond", 7000),
    ("Grandmaster", 12000),
]


XP_REWARDS = {
    "answer_call": 50,
    "complete_session": 100,
    "daily_streak": 25,
    "snooze": -5,
    "skip": -20,
}


def award(action, session_id=None):
    """Award XP for a recognised action."""

    if action not in XP_REWARDS:
        raise ValueError("Unknown XP action.")

    points = XP_REWARDS[action]

    return database.award_xp(
        action=action,
        points=points,
        session_id=session_id
    )


def get_total_xp():
    return database.get_total_xp()


def get_rank(xp=None):
    if xp is None:
        xp = get_total_xp()

    current_rank = RANKS[0][0]

    for rank, threshold in RANKS:
        if xp >= threshold:
            current_rank = rank
        else:
            break

    return current_rank


def get_next_rank(xp=None):
    if xp is None:
        xp = get_total_xp()

    for rank, threshold in RANKS:
        if xp < threshold:
            return {
                "name": rank,
                "required_xp": threshold,
                "remaining_xp": threshold - xp
            }

    return None


def get_rank_progress(xp=None):
    if xp is None:
        xp = get_total_xp()

    current_threshold = 0
    next_threshold = None

    for index, (rank, threshold) in enumerate(RANKS):
        if xp >= threshold:
            current_threshold = threshold

            if index + 1 < len(RANKS):
                next_threshold = RANKS[index + 1][1]
            else:
                next_threshold = None

    if next_threshold is None:
        return 1.0

    return min(
        1.0,
        max(
            0.0,
            (xp - current_threshold) /
            (next_threshold - current_threshold)
        )
    )


def get_study_days():
    """Return dates on which completed sessions exist."""

    sessions = database.get_sessions(status="completed")

    return sorted({
        session["session_date"]
        for session in sessions
    })


def get_current_streak():
    study_days = set(get_study_days())

    if not study_days:
        return 0

    today = date.today()
    yesterday = today - timedelta(days=1)

    if today.isoformat() in study_days:
        current = today
    elif yesterday.isoformat() in study_days:
        current = yesterday
    else:
        return 0

    streak = 0

    while current.isoformat() in study_days:
        streak += 1
        current -= timedelta(days=1)

    return streak


def get_longest_streak():
    days = get_study_days()

    if not days:
        return 0

    longest = 1
    current_streak = 1

    for previous, current in zip(days, days[1:]):
        previous_date = date.fromisoformat(previous)
        current_date = date.fromisoformat(current)

        if current_date == previous_date + timedelta(days=1):
            current_streak += 1
        else:
            current_streak = 1

        longest = max(longest, current_streak)

    return longest


def get_progress():
    xp = get_total_xp()
    next_rank = get_next_rank(xp)

    return {
        "xp": xp,
        "rank": get_rank(xp),
        "next_rank": next_rank,
        "rank_progress": get_rank_progress(xp),
        "current_streak": get_current_streak(),
        "longest_streak": get_longest_streak()
    }

