"""LIFEQUEST AI — application entry point."""

from pathlib import Path

import streamlit as st

from core import database, scheduler
from views import focus

BASE_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="LIFEQUEST AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load theme stylesheet
css_path = BASE_DIR / "assets" / "style.css"
if css_path.exists():
    st.markdown(
        f"<style>{css_path.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )

database.init_db()

# Mark old scheduled sessions as missed (safe, keeps existing data)
try:
    scheduler.mark_overdue_as_missed()
except Exception:
    pass

from views import achievements, assistant, home, planner, settings  # noqa: E402

# (page function, sidebar title, mobile bottom label, icon, url path)
NAV_ITEMS = [
    (home.render, "Home", "Home", "🏠", "home"),
    (planner.render, "Study Planner", "Planner", "📅", "planner"),
    (assistant.render, "AI Assistant", "AI Chat", "🤖", "assistant"),
    (achievements.render, "Achievements", "Awards", "🏆", "achievements"),
    (settings.render, "Settings", "Settings", "⚙️", "settings"),
]
MOBILE_LABELS = ["Home", "Planner", "AI Chat", "Awards", "Settings"]

pages = [
    st.Page(fn, title=title, icon=icon, url_path=url_key, default=(index == 0))
    for index, (fn, title, _, icon, url_key) in enumerate(NAV_ITEMS)
]

# Custom sidebar (desktop): brand + page links
with st.sidebar:
    st.markdown(
        '<div class="lq-brand">'
        '<div class="lq-brand-mark">🎯</div>'
        '<div class="lq-brand-name">LIFEQUEST AI</div>'
        '<div class="lq-brand-sub">Study · Focus · Discipline</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    for index, page in enumerate(pages):
        st.page_link(page, label=NAV_ITEMS[index][1], icon=NAV_ITEMS[index][3])

    st.markdown(
        '<div class="lq-side-foot">🔥 Build discipline, one session at a time. '
        'Your progress stays on this device.</div>',
        unsafe_allow_html=True,
    )

# Active focus timer shows on every page
focus.render_active()

# Bottom navigation (mobile only; hidden on desktop by CSS)
with st.container(key="bottom_nav"):
    nav_cols = st.columns(5)
    for index, col in enumerate(nav_cols):
        with col:
            st.page_link(
                pages[index], label=MOBILE_LABELS[index], icon=NAV_ITEMS[index][3]
            )

# Navigation routing (links are custom rendered above)
navigation = st.navigation(pages, position="hidden")
navigation.run()

# Reminder dialogs (Study Call / Normal Alarm / Sound Reminder)
focus.check_reminders()
