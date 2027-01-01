
import streamlit as st
import pandas as pd
from pathlib import Path

from core import database, scheduler, xp_engine, intelligence

st.set_page_config(
    page_title="LIFEQUEST AI",
    page_icon="🎯",
    layout="wide"
)

# Load custom styling
css_path = Path("assets/style.css")
if css_path.exists():
    st.markdown(
        f"<style>{css_path.read_text()}</style>",
        unsafe_allow_html=True
    )

database.init_db()

# Header
st.title("🎯 LIFEQUEST AI")
st.caption("Your studies. Your schedule. Your discipline.")

st.divider()

# XP and rank information
progress = xp_engine.get_progress()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Current Rank", progress["rank"])
col2.metric("Total XP", progress["xp"])
col3.metric("Current Streak", f'{progress["current_streak"]} days')
col4.metric("Longest Streak", f'{progress["longest_streak"]} days')

st.divider()

# Today's overview
st.subheader("📅 Today's Overview")

today_sessions = scheduler.get_today_sessions()

completed = sum(
    1 for session in today_sessions
    if session.get("status") == "completed"
)

total = len(today_sessions)

col1, col2, col3 = st.columns(3)

col1.metric("Planned Sessions", total)
col2.metric("Completed Sessions", completed)
col3.metric("Remaining Sessions", max(0, total - completed))

if total:
    st.progress(completed / total)
    st.caption(f"{completed} of {total} sessions completed")
else:
    st.info("No study sessions planned for today. Open Study Planner to create one.")

# Today's sessions
st.subheader("📚 Today's Study Sessions")

if today_sessions:
    for session in today_sessions:
        with st.container(border=True):
            st.markdown(f"**{session.get('subject', 'Study Session')}**")
            st.write(session.get("chapter", "General study"))
            st.caption(
                f"Time: {session.get('start_time', 'Not specified')} · "
                f"Duration: {session.get('duration', 0)} minutes"
            )
            st.write(f"Status: {session.get('status', 'scheduled').title()}")
else:
    st.caption("Your daily study list will appear here.")

st.divider()

# Next session
st.subheader("⏰ Next Study Session")

next_session = scheduler.get_next_session()

if next_session:
    st.info(
        f"**{next_session.get('subject', 'Study')}** — "
        f"{next_session.get('start_time', 'Time not specified')}"
    )
else:
    st.info("No upcoming sessions. Plan your next study session.")

# Recommendations
st.divider()
st.subheader("🧠 LIFEQUEST Recommendations")

recommendations = intelligence.get_recommendations()

if recommendations:
    for recommendation in recommendations[:4]:
        st.write(f"💡 {recommendation}")
else:
    st.info("Your recommendations will appear here.")

# Weekly progress
st.divider()
st.subheader("📊 Weekly Progress")

weekly_data = scheduler.get_weekly_summary()

if weekly_data:
    chart_data = pd.DataFrame([
        {
            "Date": str(day),
            "Planned Minutes": values.get("planned_minutes", 0),
            "Completed Minutes": values.get("completed_minutes", 0)
        }
        for day, values in weekly_data.items()
    ])

    if not chart_data.empty:
        st.bar_chart(
            chart_data.set_index("Date")[
                ["Planned Minutes", "Completed Minutes"]
            ]
        )
else:
    st.info("Your weekly study chart will appear once you start studying.")

st.divider()

st.caption("LIFEQUEST AI • Build discipline, one session at a time.")

