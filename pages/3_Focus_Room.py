
import streamlit as st
import time
from datetime import date
from core import database, xp_engine

st.set_page_config(
    page_title="Focus Room | LIFEQUEST AI",
    page_icon="⏱️",
    layout="wide"
)

st.title("⏱️ Focus Room")
st.caption("One task. One session. Complete focus.")

# Session state
if "focus_running" not in st.session_state:
    st.session_state.focus_running = False

if "focus_started" not in st.session_state:
    st.session_state.focus_started = None

if "focus_remaining" not in st.session_state:
    st.session_state.focus_remaining = 25 * 60

if "focus_duration" not in st.session_state:
    st.session_state.focus_duration = 25

if "focus_session_id" not in st.session_state:
    st.session_state.focus_session_id = None

if "focus_subject" not in st.session_state:
    st.session_state.focus_subject = None

if "focus_title" not in st.session_state:
    st.session_state.focus_title = "Focused Study"

if "focus_mode" not in st.session_state:
    st.session_state.focus_mode = "Focus"

def reset_timer():
    st.session_state.focus_running = False
    st.session_state.focus_started = None
    st.session_state.focus_remaining = (
        st.session_state.focus_duration * 60
    )
    st.session_state.focus_session_id = None

subjects = database.get_subjects()

st.divider()

# Setup
if not st.session_state.focus_running and st.session_state.focus_started is None:

    st.subheader("Configure your focus session")

    if subjects:
        subject_names = {
            subject["name"]: subject["id"]
            for subject in subjects
        }

        selected_subject = st.selectbox(
            "Choose subject",
            list(subject_names.keys())
        )

        st.session_state.focus_subject = subject_names[selected_subject]
    else:
        st.info("You can study without adding a subject first.")
        st.session_state.focus_subject = None

    st.session_state.focus_title = st.text_input(
        "What will you study?",
        value=st.session_state.focus_title
    )

    mode = st.radio(
        "Choose mode",
        ["Focus", "Break"],
        horizontal=True
    )

    duration = st.selectbox(
        "Duration",
        [5, 15, 25, 30, 45, 60],
        index=2 if mode == "Focus" else 0
    )

    st.session_state.focus_mode = mode
    st.session_state.focus_duration = duration
    st.session_state.focus_remaining = duration * 60

    if st.button("▶ Start Timer", use_container_width=True):

        if mode == "Focus":
            try:
                session_id = database.add_session(
                    title=st.session_state.focus_title.strip() or "Focused Study",
                    subject_id=st.session_state.focus_subject,
                    chapter="Focus Room",
                    session_date=str(date.today()),
                    start_time=time.strftime("%H:%M"),
                    duration=duration,
                    notes="Started from Focus Room"
                )

                st.session_state.focus_session_id = session_id

            except Exception as e:
                st.error(f"Could not create session: {e}")
                st.stop()

        st.session_state.focus_started = time.monotonic()
        st.session_state.focus_running = True
        st.rerun()

# Timer
if st.session_state.focus_started is not None:

    if st.session_state.focus_running:

        elapsed = time.monotonic() - st.session_state.focus_started

        remaining = max(
            0,
            st.session_state.focus_remaining - int(elapsed)
        )

    else:
        remaining = st.session_state.focus_remaining

    minutes = remaining // 60
    seconds = remaining % 60

    st.divider()

    st.subheader(f"{st.session_state.focus_mode} Session")

    st.markdown(
        f"<h1 style='text-align:center;font-size:70px;'>"
        f"{minutes:02d}:{seconds:02d}</h1>",
        unsafe_allow_html=True
    )

    total = st.session_state.focus_duration * 60

    st.progress(
        max(0, min(1, (total - remaining) / total))
    )

    if remaining == 0:

        st.session_state.focus_running = False

        if st.session_state.focus_mode == "Focus":
            session_id = st.session_state.focus_session_id

            if session_id:
                database.complete_session(session_id)
                xp_engine.award("complete_session", session_id)

            st.success("🎉 Focus session completed! XP awarded.")

        else:
            st.success("Break completed. Ready for another session?")

        if st.button("Finish and Reset", use_container_width=True):
            reset_timer()
            st.rerun()

    else:

        col1, col2, col3 = st.columns(3)

        if st.session_state.focus_running:

            if col1.button("⏸ Pause", use_container_width=True):
                st.session_state.focus_remaining = remaining
                st.session_state.focus_running = False
                st.session_state.focus_started = None
                st.rerun()

        else:

            if col1.button("▶ Resume", use_container_width=True):
                st.session_state.focus_started = time.monotonic()
                st.session_state.focus_running = True
                st.rerun()

        if col2.button("↻ Reset", use_container_width=True):
            if st.session_state.focus_session_id:
                database.update_session(
                    st.session_state.focus_session_id,
                    status="skipped"
                )
            reset_timer()
            st.rerun()

        if col3.button("End Session", use_container_width=True):
            if st.session_state.focus_session_id:
                database.update_session(
                    st.session_state.focus_session_id,
                    status="skipped"
                )
            reset_timer()
            st.rerun()

    if st.session_state.focus_running:
        time.sleep(1)
        st.rerun()

st.divider()

st.caption(
    "LIFEQUEST AI • Focus on progress, not distractions."
)

