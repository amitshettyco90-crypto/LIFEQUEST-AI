"""Settings page for LIFEQUEST AI."""

import streamlit as st

from core import ai, database
from views import components as ui


def render():
    st.markdown(
        '<div class="lq-hero">'
        '<div class="lq-kicker">Settings</div>'
        '<h1>⚙️ Make it yours</h1>'
        '<p>Your profile, daily goal, focus defaults and reminders.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Profile + daily goal
    with st.container(key="card_profile"):
        st.markdown(
            '<div class="lq-card-head"><span>👤 Profile & Daily Goal</span></div>',
            unsafe_allow_html=True,
        )

        name = st.text_input(
            "Your name",
            value=database.get_setting("user_name", ""),
            placeholder="How should LIFEQUEST greet you?",
            key="setting_name",
        )

        daily_goal = st.number_input(
            "Daily study goal (minutes)",
            min_value=15,
            max_value=720,
            value=max(15, database.get_int_setting("daily_goal_minutes", 120)),
            step=15,
            key="setting_goal",
        )

        if st.button("Save Profile", key="save_profile", use_container_width=True):
            database.save_setting("user_name", name.strip())
            database.save_setting("daily_goal_minutes", int(daily_goal))
            st.toast("Profile saved ✅")

    # Study preferences
    focus_options = [15, 25, 30, 45, 60]
    break_options = [5, 10, 15, 20]

    current_focus = database.get_int_setting("focus_duration", 25)
    if current_focus not in focus_options:
        current_focus = 25
    current_break = database.get_int_setting("break_duration", 5)
    if current_break not in break_options:
        current_break = 5

    with st.container(key="card_preferences"):
        st.markdown(
            '<div class="lq-card-head"><span>🎯 Study Preferences</span></div>',
            unsafe_allow_html=True,
        )

        focus_duration = st.selectbox(
            "Default focus duration (minutes)",
            focus_options,
            index=focus_options.index(current_focus),
            key="setting_focus",
        )
        break_duration = st.selectbox(
            "Default break duration (minutes)",
            break_options,
            index=break_options.index(current_break),
            key="setting_break",
        )

        if st.button(
            "Save Study Preferences", key="save_prefs", use_container_width=True
        ):
            database.save_setting("focus_duration", int(focus_duration))
            database.save_setting("break_duration", int(break_duration))
            st.toast("Preferences saved ✅")

    # Reminders
    reminders_enabled = (
        database.get_setting("reminders_enabled", "True") == "True"
    )

    with st.container(key="card_reminders"):
        st.markdown(
            '<div class="lq-card-head"><span>🔔 Reminder Preferences</span></div>',
            unsafe_allow_html=True,
        )

        reminders = st.toggle("Enable study reminders", value=reminders_enabled)

        if st.button(
            "Save Reminder Setting", key="save_reminders", use_container_width=True
        ):
            database.save_setting("reminders_enabled", reminders)
            st.toast("Reminder setting saved ✅")

        st.caption(
            "Reminders appear while LIFEQUEST AI is open in your browser. "
            "Study Call, Normal Alarm and Sound Reminder all need the app to "
            "be open. Background notifications when the app is closed are not "
            "implemented."
        )

    # AI status
    configured = ai.is_configured()
    config = ai.get_config()

    with st.container(key="card_ai_status"):
        st.markdown(
            '<div class="lq-card-head"><span>🤖 AI Assistant</span>'
            + (
                f'<span class="lq-chip lq-chip-success">Connected · {ui.esc(config["model"])}</span>'
                if configured
                else '<span class="lq-chip lq-chip-warn">Not connected</span>'
            )
            + '</div>',
            unsafe_allow_html=True,
        )

        if configured:
            st.caption(
                f"Using model `{config['model']}` through `{config['base_url']}`."
            )
        else:
            st.caption(
                "No AI model is connected yet. Add OPENAI_API_KEY to Streamlit "
                "secrets to enable the AI Assistant. Optional: AI_MODEL and "
                "AI_BASE_URL."
            )

    # About
    with st.container(key="card_about"):
        st.markdown(
            '<div class="lq-card-head"><span>ℹ️ About LIFEQUEST AI</span></div>'
            '<div class="lq-row"><span class="lq-muted">Version</span><strong>2.0.0</strong></div>'
            '<div class="lq-row"><span class="lq-muted">Platform</span><strong>Streamlit Web App</strong></div>'
            '<div class="lq-row"><span class="lq-muted">Data storage</span><strong>Local SQLite</strong></div>'
            '<div class="lq-row"><span class="lq-muted">Purpose</span><strong>Study planning, focus and discipline</strong></div>',
            unsafe_allow_html=True,
        )
