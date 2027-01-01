
import streamlit as st
from datetime import date, time
from core import database

st.set_page_config(
    page_title="Study Planner | LIFEQUEST AI",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Study Planner")
st.caption("Plan your sessions. Stay consistent.")

st.divider()

subjects = database.get_subjects()

if not subjects:
    st.warning("Add your subjects first in My Subjects.")
    st.stop()

subject_options = {
    subject["name"]: subject["id"]
    for subject in subjects
}

st.subheader("➕ Create Study Session")

with st.form("create_session"):

    subject_name = st.selectbox(
        "Subject",
        list(subject_options.keys())
    )

    title = st.text_input(
        "Session Title",
        placeholder="Example: Evening Accounting Study"
    )

    chapter = st.text_input("Chapter / Topic")

    session_date = st.date_input(
        "Date",
        value=date.today(),
        min_value=date.today()
    )

    start_time = st.time_input(
        "Start Time",
        value=time(17, 0)
    )

    duration = st.number_input(
        "Duration (minutes)",
        min_value=15,
        max_value=480,
        value=60,
        step=15
    )

    notes = st.text_area("Notes")

    submitted = st.form_submit_button(
        "Create Session",
        use_container_width=True
    )

    if submitted:
        if not title.strip():
            st.error("Enter a session title.")
        else:
            try:
                database.add_session(
                    title=title,
                    subject_id=subject_options[subject_name],
                    chapter=chapter,
                    session_date=session_date,
                    start_time=start_time.strftime("%H:%M"),
                    duration=duration,
                    notes=notes
                )

                st.success("Study session created!")
                st.rerun()

            except Exception as e:
                st.error(f"Error: {e}")

st.divider()

st.subheader("🗓️ All Study Sessions")

sessions = database.get_sessions()

if not sessions:
    st.info("No sessions created yet.")

else:
    for session in sessions:

        with st.container(border=True):

            st.markdown(f"### {session['title']}")

            st.write(
                f"**Subject:** {session.get('subject_name') or 'Unassigned'}"
            )

            st.write(f"**Chapter:** {session['chapter']}")
            st.write(f"**Date:** {session['session_date']}")
            st.write(f"**Time:** {session['start_time']}")
            st.write(f"**Duration:** {session['duration']} minutes")
            st.write(f"**Status:** {session['status'].title()}")

            if session["notes"]:
                st.caption(session["notes"])

            if session["status"] == "scheduled":
                if st.button(
                    "Delete Session",
                    key=f"delete_{session['id']}"
                ):
                    database.delete_session(session["id"])
                    st.rerun()
