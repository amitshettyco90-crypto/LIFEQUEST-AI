
import streamlit as st
import pandas as pd
from core import database, xp_engine, intelligence, scheduler

st.set_page_config(
    page_title="Progress | LIFEQUEST AI",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Progress & Analytics")
st.caption("Measure your consistency. Track your achievements.")

st.divider()

# XP and rank
progress = xp_engine.get_progress()

st.subheader("🏆 Your Achievements")

col1, col2, col3 = st.columns(3)

col1.metric("Total XP", progress["xp"])
col2.metric("Current Rank", progress["rank"])
col3.metric("Current Streak", f'{progress["current_streak"]} days')

# Rank progress
if progress.get("next_rank"):
    st.write(f"Progress towards {progress['next_rank']}")
    st.progress(progress["rank_progress"])
else:
    st.success("You have reached the highest rank!")

st.metric("Longest Streak", f'{progress["longest_streak"]} days')

st.divider()

# Session statistics
st.subheader("📚 Study Statistics")

sessions = database.get_sessions()

total_sessions = len(sessions)
completed_sessions = [
    session for session in sessions
    if session["status"] == "completed"
]

missed_sessions = [
    session for session in sessions
    if session["status"] in ["missed", "skipped"]
]

total_minutes = sum(
    session["duration"] for session in completed_sessions
)

col1, col2, col3 = st.columns(3)

col1.metric("Total Sessions", total_sessions)
col2.metric("Completed", len(completed_sessions))
col3.metric("Missed / Skipped", len(missed_sessions))

st.metric(
    "Total Study Time",
    f"{total_minutes // 60} hours {total_minutes % 60} minutes"
)

st.divider()

# Consistency
st.subheader("🔥 Study Consistency")

consistency = intelligence.get_study_consistency()

st.progress(max(0, min(1, consistency / 100)))
st.write(f"**{consistency:.1f}%** consistency over the last 7 days")

st.divider()

# Weekly chart
st.subheader("📈 Weekly Study Activity")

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
            chart_data.set_index("Date")
        )

else:
    st.info("Your weekly activity will appear here after studying.")

st.divider()

# Subject statistics
st.subheader("📖 Subject-wise Progress")

subject_stats = intelligence.get_subject_statistics()

if subject_stats:

    for subject in subject_stats:

        with st.container(border=True):

            st.markdown(f"### {subject['name']}")

            planned = subject.get("planned", 0)
            completed = subject.get("completed", 0)

            st.write(f"Planned sessions: {planned}")
            st.write(f"Completed sessions: {completed}")
            st.write(
                f"Study time: {subject.get('study_minutes', 0)} minutes"
            )

            if planned:
                st.progress(
                    min(1, completed / planned)
                )
            else:
                st.caption("No sessions planned yet.")

else:
    st.info("Add subjects and complete sessions to see subject statistics.")

st.divider()

# Recommendations
st.subheader("🧠 Improvement Suggestions")

recommendations = intelligence.get_recommendations()

if recommendations:
    for recommendation in recommendations:
        st.info(recommendation)
else:
    st.success("Keep going! Your study journey is underway.")

st.divider()

st.caption("LIFEQUEST AI • Progress is built one session at a time.")

