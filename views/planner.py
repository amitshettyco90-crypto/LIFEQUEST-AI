"""Study Planner: sessions, reminders and subjects."""

from datetime import date, time

import streamlit as st

from core import database
from views import components as ui
from views import focus

REMINDER_OPTIONS = [
    ("study_call", "📞 Study Call", "Incoming-call screen with Answer, Snooze and Skip."),
    ("normal_alarm", "🔔 Normal Alarm", "Notification-style reminder to start or dismiss."),
    ("sound", "🔊 Sound Reminder", "Audible beep with a reminder card."),
]

REMINDER_LABELS = {key: label for key, label, _ in REMINDER_OPTIONS}
REMINDER_DESCRIPTIONS = {key: text for key, _, text in REMINDER_OPTIONS}


def _status_chip(status):
    status = (status or "scheduled").lower()
    css = {
        "completed": "lq-chip-success",
        "missed": "lq-chip-danger",
        "skipped": "lq-chip-danger",
    }.get(status, "")
    return f'<span class="lq-chip {css}">{ui.esc(status.title())}</span>'


def render():
    st.markdown(
        '<div class="lq-hero">'
        '<div class="lq-kicker">Study Planner</div>'
        '<h1>📅 Plan your sessions</h1>'
        '<p>One clear plan. One reminder. Zero confusion.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    tab_schedule, tab_subjects = st.tabs(["📅 Schedule", "📖 Subjects"])

    with tab_schedule:
        _render_schedule()

    with tab_subjects:
        _render_subjects()


# --------------------------------------------------------------------------
# Schedule tab
# --------------------------------------------------------------------------

def _render_schedule():
    subjects = database.get_subjects()
    subject_options = {subject["name"]: subject["id"] for subject in subjects}

    with st.container(key="card_new_session"):
        st.markdown(
            '<div class="lq-card-head"><span>➕ Create Study Session</span></div>',
            unsafe_allow_html=True,
        )

        if not subjects:
            st.warning("Add your subjects first in the Subjects tab.")
        else:
            default_duration = database.get_int_setting("focus_duration", 45)
            default_duration = max(15, min(480, default_duration))

            with st.form("create_session_form", clear_on_submit=False):
                subject_name = st.selectbox("Subject", list(subject_options.keys()))

                chapter = st.text_input(
                    "Chapter or topic",
                    placeholder="Example: Chapter 4 — Cash Flow Statements",
                )

                title = st.text_input(
                    "Session title (optional)",
                    placeholder="Leave empty to use the subject and chapter",
                )

                col1, col2 = st.columns(2)
                with col1:
                    session_date = st.date_input(
                        "Date", value=date.today(), min_value=date.today()
                    )
                with col2:
                    start_time = st.time_input("Start time", value=time(17, 0))

                col1, col2 = st.columns(2)
                with col1:
                    duration = st.number_input(
                        "Duration (minutes)",
                        min_value=15,
                        max_value=480,
                        value=int(default_duration),
                        step=15,
                    )
                with col2:
                    reminder_type = st.radio(
                        "Reminder type",
                        [key for key, _, _ in REMINDER_OPTIONS],
                        format_func=lambda key: REMINDER_LABELS.get(key, key),
                    )

                notes = st.text_area("Notes (optional)")

                submitted = st.form_submit_button(
                    "Schedule Session", use_container_width=True
                )

            if reminder_type:
                st.caption(
                    "📞 Study Call: incoming-call screen · 🔔 Normal Alarm: "
                    "notification card · 🔊 Sound Reminder: beep + card. "
                    f"{REMINDER_DESCRIPTIONS.get(reminder_type, '')}"
                )

            if submitted:
                final_title = title.strip()
                if not final_title:
                    final_title = (
                        f"{subject_name} · {chapter.strip()}"
                        if chapter.strip()
                        else subject_name
                    )
                try:
                    database.add_session(
                        title=final_title,
                        session_date=session_date,
                        start_time=start_time.strftime("%H:%M"),
                        duration=int(duration),
                        subject_id=subject_options[subject_name],
                        chapter=chapter,
                        notes=notes,
                        reminder_type=reminder_type,
                    )
                    st.success("Study session scheduled!")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not create session: {error}")

            st.caption(
                "ℹ️ Reminders work while LIFEQUEST AI is open in your browser. "
                "They do not fire when the app or browser is closed."
            )

    # List sessions
    sessions = database.get_sessions()
    scheduled = [s for s in sessions if s.get("status") == "scheduled"]
    history = [s for s in sessions if s.get("status") != "scheduled"]

    st.markdown(
        ui.section("Scheduled Sessions", f"{len(scheduled)} waiting"),
        unsafe_allow_html=True,
    )

    if not scheduled:
        st.markdown(
            f'<div class="lq-card">{ui.empty_state("🗓️", "No scheduled sessions yet.")}</div>',
            unsafe_allow_html=True,
        )
    else:
        for session in scheduled:
            session_id = session["id"]
            subject = session.get("subject_name") or "Unassigned"
            chapter = session.get("chapter") or "General study"
            reminder = focus.reminder_label(session.get("reminder_type"))

            with st.container(key=f"card_session_{session_id}"):
                st.markdown(
                    '<div class="lq-card-head">'
                    f'<span>{ui.esc(session.get("title") or subject)}</span>'
                    f'{_status_chip(session.get("status"))}</div>'
                    f'<div class="lq-row-title">{ui.esc(subject)} · {ui.esc(chapter)}</div>'
                    f'<div class="lq-row-sub">{ui.esc(session.get("session_date", ""))} · '
                    f'{ui.esc(session.get("start_time", ""))} · '
                    f'{int(session.get("duration") or 0)} min · 🔔 {ui.esc(reminder)}</div>',
                    unsafe_allow_html=True,
                )

                if session.get("notes"):
                    st.caption(session["notes"])

                col1, col2 = st.columns(2)
                with col1:
                    if st.button(
                        "▶ Start now",
                        key=f"start_{session_id}",
                        use_container_width=True,
                    ):
                        database.save_setting(f"answered_{session_id}", "1")
                        focus.start_focus(
                            session_id,
                            session.get("title") or subject,
                            session.get("duration") or 25,
                        )
                        st.rerun()
                with col2:
                    if st.button(
                        "🗑 Delete",
                        key=f"delete_{session_id}",
                        use_container_width=True,
                    ):
                        database.delete_session(session_id)
                        st.rerun()

    # History
    st.markdown(ui.section("History", "Completed, missed and skipped"), unsafe_allow_html=True)

    if not history:
        st.markdown(
            f'<div class="lq-card">{ui.empty_state("📜", "Your finished sessions will appear here.")}</div>',
            unsafe_allow_html=True,
        )
    else:
        rows = []
        for session in reversed(history[-15:]):
            subject = session.get("subject_name") or "Unassigned"
            chapter = session.get("chapter") or "General study"
            rows.append(
                '<div class="lq-row">'
                '<div class="lq-row-main">'
                f'<div class="lq-row-title">{ui.esc(subject)}</div>'
                f'<div class="lq-row-sub">{ui.esc(chapter)} · {ui.esc(session.get("session_date", ""))} · '
                f'{ui.esc(session.get("start_time", ""))} · '
                f'{int(session.get("duration") or 0)} min</div>'
                '</div>'
                f'{_status_chip(session.get("status"))}'
                '</div>'
            )
        st.markdown(f'<div class="lq-card">{"".join(rows)}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Subjects tab
# --------------------------------------------------------------------------

def _render_subjects():
    with st.container(key="card_add_subject"):
        st.markdown(
            '<div class="lq-card-head"><span>➕ Add New Subject</span></div>',
            unsafe_allow_html=True,
        )
        with st.form("add_subject_form", clear_on_submit=True):
            name = st.text_input(
                "Subject name", placeholder="Example: Financial Accounting"
            )
            description = st.text_area(
                "Description (optional)", placeholder="Short subject details"
            )
            submitted = st.form_submit_button("Add Subject", use_container_width=True)

        if submitted:
            if not name.strip():
                st.error("Please enter a subject name.")
            else:
                try:
                    database.add_subject(name, description)
                    st.success("Subject added!")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not add subject: {error}")

    subjects = database.get_subjects()

    if not subjects:
        st.markdown(
            f'<div class="lq-card">{ui.empty_state("📖", "No subjects yet. Add your first subject above.")}</div>',
            unsafe_allow_html=True,
        )
        return

    for subject in subjects:
        subject_id = subject["id"]
        chapters = database.get_chapters(subject_id)
        completed = sum(1 for chapter in chapters if chapter["completed"])
        total = len(chapters)

        with st.container(key=f"card_subject_{subject_id}"):
            st.markdown(
                '<div class="lq-card-head">'
                f'<span>📖 {ui.esc(subject["name"])}</span>'
                f'<span class="lq-chip">{completed}/{total} chapters</span></div>'
                + (f'<div class="lq-row-sub">{ui.esc(subject["description"])}</div>' if subject.get("description") else "")
                + (ui.bar_row("Chapter progress", completed / total, f"{completed} of {total}", green=True) if total else '<div class="lq-small">No chapters added yet.</div>'),
                unsafe_allow_html=True,
            )

            with st.expander("➕ Add Chapter"):
                with st.form(f"chapter_form_{subject_id}", clear_on_submit=True):
                    chapter_name = st.text_input(
                        "Chapter name", key=f"chapter_name_{subject_id}"
                    )
                    add_chapter = st.form_submit_button("Add Chapter")
                if add_chapter:
                    if chapter_name.strip():
                        database.add_chapter(subject_id, chapter_name)
                        st.rerun()
                    else:
                        st.error("Enter a chapter name.")

            if chapters:
                st.markdown("**Chapters**")
                for chapter in chapters:
                    is_completed = bool(chapter["completed"])
                    new_status = st.checkbox(
                        chapter["name"],
                        value=is_completed,
                        key=f"chapter_{chapter['id']}",
                    )
                    if new_status != is_completed:
                        database.set_chapter_completed(chapter["id"], new_status)
                        st.rerun()

            with st.expander("✏️ Edit Subject"):
                with st.form(f"edit_subject_{subject_id}"):
                    new_name = st.text_input(
                        "Subject name",
                        value=subject["name"],
                        key=f"edit_name_{subject_id}",
                    )
                    new_description = st.text_area(
                        "Description",
                        value=subject.get("description", ""),
                        key=f"edit_desc_{subject_id}",
                    )
                    save = st.form_submit_button("Save Changes")
                if save:
                    try:
                        database.update_subject(subject_id, new_name, new_description)
                        st.rerun()
                    except Exception as error:
                        st.error(f"Error: {error}")

            with st.expander("⚠️ Delete Subject"):
                st.warning("Deleting a subject also deletes its chapters.")
                confirm = st.checkbox(
                    "I understand", key=f"confirm_{subject_id}"
                )
                if st.button(
                    "Delete Subject",
                    key=f"delete_subject_{subject_id}",
                    disabled=not confirm,
                ):
                    database.delete_subject(subject_id)
                    st.rerun()
