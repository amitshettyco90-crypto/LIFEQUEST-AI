"""Home dashboard for LIFEQUEST AI."""

from datetime import date, datetime, time as dtime

import streamlit as st

from core import database, intelligence, scheduler, xp_engine
from views import components as ui
from views import focus


def _next_when(session):
    try:
        start = datetime.combine(
            date.fromisoformat(session["session_date"]),
            dtime.fromisoformat(session["start_time"]),
        )
    except (ValueError, TypeError, KeyError):
        return session.get("session_date", "")

    delta = start - datetime.now()
    seconds = int(delta.total_seconds())

    if seconds <= 0:
        return "Starting now"

    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes or not parts:
        parts.append(f"{minutes}m")

    return "in " + " ".join(parts)


def _status_chip(status):
    status = (status or "scheduled").lower()
    css = {
        "completed": "lq-chip-success",
        "missed": "lq-chip-danger",
        "skipped": "lq-chip-danger",
    }.get(status, "")
    return f'<span class="lq-chip {css}">{ui.esc(status.title())}</span>'


def render():
    name = (database.get_setting("user_name", "") or "").strip()
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 18:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    greet = f"{greeting}, {ui.esc(name)}" if name else greeting
    today_text = datetime.now().strftime("%A, %d %B")

    st.markdown(
        '<div class="lq-hero">'
        '<div class="lq-kicker">LIFEQUEST AI</div>'
        f'<h1>{greet} 👋</h1>'
        f'<p>{today_text} · Your studies. Your schedule. Your discipline.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ---------- Daily goal + streak ----------
    goal = max(15, database.get_int_setting("daily_goal_minutes", 120))

    today_sessions = scheduler.get_today_sessions()
    done_today = [
        session for session in today_sessions
        if session.get("status") == "completed"
    ]
    minutes_done = sum(int(session.get("duration") or 0) for session in done_today)
    pct = minutes_done / goal if goal else 0
    remaining = max(0, goal - minutes_done)

    progress = xp_engine.get_progress()
    consistency = intelligence.get_study_consistency()
    total_minutes = xp_engine.get_completed_minutes()
    completed_count = len(database.get_sessions(status="completed"))
    badges = xp_engine.get_badges()
    earned_badges = [badge for badge in badges if badge["earned"]]

    if today_sessions:
        today_frac = len(done_today) / len(today_sessions)
        today_label = f"{len(done_today)} of {len(today_sessions)}"
    else:
        today_frac = 0
        today_label = "No sessions"

    goal_note = (
        "🎉 Daily goal reached!"
        if remaining == 0
        else f"{remaining} min left to reach your goal"
    )

    goal_card = (
        '<div class="lq-card">'
        '<div class="lq-card-head"><span>🎯 Daily Goal</span>'
        f'<span class="lq-chip">Target {goal} min</span></div>'
        '<div class="lq-goal-body">'
        + ui.ring(pct, f"{min(100, int(round(pct * 100)))}%", "of daily goal")
        + '<div class="lq-goal-meta">'
        f'<div class="lq-big">{minutes_done}<span> min studied today</span></div>'
        f'<div class="lq-muted" style="margin:6px 0 12px;">{ui.esc(goal_note)}</div>'
        + ui.bar_row("Today's sessions", today_frac, today_label)
        + '</div></div></div>'
    )

    streak_card = (
        '<div class="lq-card">'
        '<div class="lq-card-head"><span>🔥 Study Streak</span>'
        f'<span class="lq-chip">{progress["current_streak"]} day{'s' if progress["current_streak"] != 1 else ''}</span></div>'
        '<div class="lq-grid-stats" style="margin-bottom:14px;">'
        '<div><div class="lq-stat-label">Current streak</div>'
        f'<div class="lq-big">{progress["current_streak"]}<span> days</span></div></div>'
        '<div><div class="lq-stat-label">Longest streak</div>'
        f'<div class="lq-big">{progress["longest_streak"]}<span> days</span></div></div>'
        '</div>'
        + ui.bar_row(
            "Weekly consistency",
            consistency / 100,
            f"{consistency:.0f}%",
            green=True,
        )
        + '<div class="lq-small" style="margin-top:8px;">Study on at least 1 session a day to grow your streak.</div>'
        '</div>'
    )

    col1, col2 = st.columns([1.05, 0.95])
    with col1:
        st.markdown(goal_card, unsafe_allow_html=True)
    with col2:
        st.markdown(streak_card, unsafe_allow_html=True)

    # ---------- Key statistics ----------
    hours, mins = divmod(total_minutes, 60)
    hours_text = f"{hours}h {mins}m" if hours else f"{mins}m"

    st.markdown(
        '<div class="lq-grid-stats" style="margin-bottom:16px;">'
        + ui.stat_card("⏳", "Total Study Time", hours_text, f"{total_minutes} minutes")
        + ui.stat_card("✅", "Completed Sessions", str(completed_count), "all time")
        + ui.stat_card("📈", "Consistency", f"{consistency:.0f}%", "last 7 days")
        + ui.stat_card("🏅", "Current Rank", progress["rank"], f"{progress['xp']} XP")
        + '</div>',
        unsafe_allow_html=True,
    )

    # ---------- Upcoming study call + today's sessions ----------
    st.markdown(ui.section("Today", "Your next session and today's plan"), unsafe_allow_html=True)

    next_session = scheduler.get_next_session()

    col1, col2 = st.columns([1.05, 0.95])

    with col1:
        with st.container(key="card_upcoming"):
            st.markdown(
                '<div class="lq-card-head"><span>📞 Upcoming Study Call</span>'
                f'<span class="lq-chip">Next up</span></div>',
                unsafe_allow_html=True,
            )

            if next_session:
                subject = next_session.get("subject_name") or "Study Session"
                chapter = next_session.get("chapter") or "General study"
                when = _next_when(next_session)
                reminder = focus.reminder_label(next_session.get("reminder_type"))

                st.markdown(
                    f'<div class="lq-upcoming-title">{ui.esc(subject)}</div>'
                    f'<div class="lq-row-sub">{ui.esc(chapter)}</div>'
                    f'<div class="lq-upcoming-time">{ui.esc(next_session.get("start_time", ""))}</div>'
                    f'<div class="lq-muted" style="margin-bottom:10px;">'
                    f'{ui.esc(next_session.get("session_date", ""))} · '
                    f'{int(next_session.get("duration") or 0)} min · {ui.esc(when)}</div>'
                    f'<div style="margin-bottom:10px;"><span class="lq-chip">🔔 {ui.esc(reminder)}</span></div>',
                    unsafe_allow_html=True,
                )

                if st.button("▶ Start this session now", key="start_next", use_container_width=True):
                    session_id = next_session["id"]
                    database.save_setting(f"answered_{session_id}", "1")
                    focus.start_focus(
                        session_id,
                        next_session.get("title") or subject,
                        next_session.get("duration") or 25,
                    )
                    st.rerun()
            else:
                st.markdown(
                    ui.empty_state("📅", "No upcoming sessions. Plan one in the Study Planner."),
                    unsafe_allow_html=True,
                )

    with col2:
        with st.container(key="card_today"):
            st.markdown(
                '<div class="lq-card-head"><span>📚 Today\'s Sessions</span>'
                f'<span class="lq-chip">{len(today_sessions)} planned</span></div>',
                unsafe_allow_html=True,
            )

            if today_sessions:
                rows = []
                for session in today_sessions:
                    subject = session.get("subject_name") or "General"
                    chapter = session.get("chapter") or session.get("title") or "Study session"
                    rows.append(
                        '<div class="lq-row">'
                        '<div class="lq-row-main">'
                        f'<div class="lq-row-title">{ui.esc(subject)}</div>'
                        f'<div class="lq-row-sub">{ui.esc(chapter)} · {ui.esc(session.get("start_time", ""))} · '
                        f'{int(session.get("duration") or 0)} min</div>'
                        '</div>'
                        f'{_status_chip(session.get("status"))}'
                        '</div>'
                    )
                st.markdown("".join(rows), unsafe_allow_html=True)
            else:
                st.markdown(
                    ui.empty_state("🌙", "Nothing planned for today yet."),
                    unsafe_allow_html=True,
                )

    # ---------- Weekly progress ----------
    st.markdown(
        ui.section("This Week", "Planned vs completed study minutes"),
        unsafe_allow_html=True,
    )

    week = scheduler.get_weekly_summary()
    planned = {day: 0 for day in week}
    completed = {day: 0 for day in week}

    for session in database.get_sessions():
        day = session.get("session_date")
        if day in week:
            duration = int(session.get("duration") or 0)
            planned[day] += duration
            if session.get("status") == "completed":
                completed[day] += duration

    chart_week = {
        day: {
            "planned_minutes": planned[day],
            "completed_minutes": completed[day],
        }
        for day in week
    }

    st.markdown(
        '<div class="lq-card">'
        '<div class="lq-card-head"><span>📊 Weekly Progress</span>'
        f'<span class="lq-chip">{completed and sum(completed.values()) or 0} min completed</span></div>'
        + ui.weekly_chart(chart_week)
        + '</div>',
        unsafe_allow_html=True,
    )

    # ---------- Subject-wise progress ----------
    stats = intelligence.get_subject_statistics()

    st.markdown(
        ui.section("Subjects", "Progress across your subjects"),
        unsafe_allow_html=True,
    )

    if stats:
        rows = []
        for stat in stats:
            planned_count = int(stat.get("planned") or 0)
            completed_sessions = int(stat.get("completed") or 0)
            frac = (completed_sessions / planned_count) if planned_count else 0
            right = (
                f"{completed_sessions}/{planned_count} sessions · "
                f"{int(stat.get('study_minutes') or 0)} min"
            )
            rows.append(ui.bar_row(stat.get("subject", "Subject"), frac, right))
        st.markdown(f'<div class="lq-card">{"".join(rows)}</div>', unsafe_allow_html=True)
    else:
        st.markdown(
            f'<div class="lq-card">{ui.empty_state("📖", "Add your first subject in the Study Planner.")}</div>',
            unsafe_allow_html=True,
        )

    # ---------- Achievements ----------
    st.markdown(
        ui.section("Achievements", "XP, rank and badges"),
        unsafe_allow_html=True,
    )

    next_rank = progress.get("next_rank")
    rank_bar = ""
    if next_rank:
        rank_text = f"{next_rank['remaining_xp']} XP to {next_rank['name']}"
        rank_bar = ui.bar_row(
            f"Rank progress · {progress['rank']}",
            progress.get("rank_progress", 0),
            rank_text,
        )
    else:
        rank_bar = '<div class="lq-small">🏆 You have reached the highest rank.</div>'

    st.markdown(
        '<div class="lq-card">'
        '<div class="lq-card-head"><span>🏆 Achievements</span>'
        f'<span class="lq-chip">{len(earned_badges)}/{len(badges)} badges</span></div>'
        '<div class="lq-grid-stats" style="margin-bottom:14px;">'
        f'<div><div class="lq-stat-label">Total XP</div><div class="lq-big">{progress["xp"]}</div></div>'
        f'<div><div class="lq-stat-label">Rank</div><div class="lq-big">{ui.esc(progress["rank"])}</div></div>'
        '</div>'
        + rank_bar
        + f'<div style="margin-top:14px;">{ui.badge_grid(badges)}</div>'
        + '</div>',
        unsafe_allow_html=True,
    )

    # ---------- Recommendations ----------
    recommendations = intelligence.get_recommendations()

    if recommendations:
        items = "".join(
            '<div class="lq-row"><div class="lq-row-main">'
            f'<div class="lq-row-title" style="font-weight:500;">💡 {ui.esc(item)}</div>'
            '</div></div>'
            for item in recommendations[:4]
        )
        st.markdown(
            ui.section("LIFEQUEST Tips")
            + f'<div class="lq-card">{items}</div>',
            unsafe_allow_html=True,
        )
