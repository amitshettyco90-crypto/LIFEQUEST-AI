
import streamlit as st
from datetime import date, time
from core import database

st.set_page_config(
    page_title="Study Planner | LIFEQUEST AI",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Study Planner")
st.caption("Plan your sessions. Stay consistent. Make progress.")

st.divider()

# Load subjects
subjects = database.get_subjects()

if not subjects:
    st.warning("You haven't added any subjects yet.")
    st.info("Open My Subjects first and add your subjects.")
    st.stop()

subject_options = {
    subject["name"]: subject["id"]
    for subject in subjects
}

# Create session
st.subheader("➕ Create a Study Session")

with st.form("create_session_form"):

    subject_name = st.selectbox(
        "Choose Subject",
        list(subject_options.keys())
    )

    chapter = st.text_input(
        "Chapter / Topic",
        placeholder="Example: Accounting Principles"
    )

    session_date = st.date_input(
        "Study Date",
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

    notes = st.text_area(
        "Notes (optional)",
        placeholder="What do you want to complete?"
    )

    submitted = st.form_submit_button(
        "Create Study Session",
        use_container_width=True
    )

    if submitted:

        if not chapter.strip():
            st.error("Please enter a chapter or topic.")

        else:
            try:
                database.add_session(
                    subject_id=subject_options[subject_name],
                    chapter=chapter.strip(),
                    session_date=str(session_date),
                    start_time=start_time.strftime("%H:%M"),
                    duration=int(duration),
                    notes=notes.strip()
                )

                st.success("Study session created successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not create session: {e}")

st.divider()

# Display sessions
st.subheader("🗓️ Your Study Sessions")

try:
    sessions = database.get_sessions()

    if not sessions:
        st.info("No study sessions yet. Create your first session above.")

    else:
        for session in sessions:

            with st.container(border=True):

                st.markdown(
                    f"### {session.get('subject', 'Study Session')}"
                )

                st.write(
                    f"**Chapter:** {session.get('chapter', 'General study')}"
                )

                st.write(
                    f"**Date:** {session.get('session_date', 'Not specified')}"
                )

                st.write(
                    f"**Time:** {session.get('start_time', 'Not specified')}"
                )

                st.write(
                    f"**Duration:** {session.get('duration', 0)} minutes"
                )

                status = session.get("status", "scheduled")

                st.write(f"**Status:** {status.title()}")

                if session.get("notes"):
                    st.caption(session["notes"])

                session_id = session.get("id")

                if session_id and status != "completed":
                    if st.button(
                        "Delete Session",
                        key=f"delete_{session_id}"
                    ):
                        database.delete_session(session_id)
                        st.success("Session deleted.")
                        st.rerun()

except Exception as e:
    st.error(f"Unable to load sessions: {e}")

