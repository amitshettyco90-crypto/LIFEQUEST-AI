
import streamlit as st
from core import database

st.set_page_config(
    page_title="Settings | LIFEQUEST AI",
    page_icon="⚙️",
    layout="wide"
)

st.title("⚙️ Settings")
st.caption("Configure your LIFEQUEST AI experience.")

st.divider()

# Profile
st.subheader("👤 Your Profile")

name = st.text_input(
    "Your Name",
    value=database.get_setting("user_name", "")
)

if st.button("Save Profile"):
    database.save_setting("user_name", name.strip())
    st.success("Profile saved!")

st.divider()

# Study preferences
st.subheader("📚 Study Preferences")

focus_duration = st.selectbox(
    "Default Focus Duration",
    [15, 25, 30, 45, 60],
    index=1
)

break_duration = st.selectbox(
    "Default Break Duration",
    [5, 10, 15, 20],
    index=0
)

if st.button("Save Study Preferences"):
    database.save_setting("focus_duration", focus_duration)
    database.save_setting("break_duration", break_duration)
    st.success("Preferences saved!")

st.divider()

# Notifications
st.subheader("🔔 Reminder Preferences")

reminders = st.toggle(
    "Enable Study Reminders",
    value=database.get_setting("reminders_enabled", "True") == "True"
)

if st.button("Save Reminder Settings"):
    database.save_setting("reminders_enabled", reminders)
    st.success("Reminder preferences saved!")

st.caption(
    "Note: Browser reminders require the app to be open. "
    "Background Android notifications will be added in a future native app."
)

st.divider()

# App information
st.subheader("ℹ️ About LIFEQUEST AI")

st.write("**Version:** 1.0.0")
st.write("**Platform:** Streamlit Web App")
st.write("**Intelligence:** Offline rule-based engine")
st.write("**Purpose:** Study planning, focus and discipline.")

st.divider()

st.caption("LIFEQUEST AI • Your journey, your progress.")

