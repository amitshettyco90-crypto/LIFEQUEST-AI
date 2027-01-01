"""Achievements page: XP, ranks, badges and milestones."""

import streamlit as st

from core import database, intelligence, xp_engine
from views import components as ui


def render():
    st.markdown(
        '<div class="lq-hero">'
        '<div class="lq-kicker">Achievements</div>'
        '<h1>🏆 Your progress</h1>'
        '<p>Every session adds XP. Every streak unlocks a badge.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    progress = xp_engine.get_progress()
    badges = xp_engine.get_badges()
    earned = [badge for badge in badges if badge["earned"]]
    consistency = intelligence.get_study_consistency()
    total_minutes = xp_engine.get_completed_minutes()
    completed_count = len(database.get_sessions(status="completed"))

    hours, mins = divmod(total_minutes, 60)
    hours_text = f"{hours}h {mins}m" if hours else f"{mins}m"

    next_rank = progress.get("next_rank")

    # XP hero card
    if next_rank:
        rank_note = f"{next_rank['remaining_xp']} XP to {next_rank['name']}"
    else:
        rank_note = "Highest rank reached"

    st.markdown(
        '<div class="lq-card">'
        '<div class="lq-goal-body">'
        + ui.ring(progress.get("rank_progress", 0), str(progress["xp"]), "XP total", size=180)
        + '<div class="lq-goal-meta">'
        '<div class="lq-stat-label">Current rank</div>'
        f'<div class="lq-big" style="font-size:32px;">{ui.esc(progress["rank"])}</div>'
        f'<div class="lq-muted" style="margin:6px 0 12px;">{ui.esc(rank_note)}</div>'
        + ui.bar_row(
            "Level progress",
            progress.get("rank_progress", 0),
            f"{progress['xp']} XP",
        )
        + '</div></div></div>',
        unsafe_allow_html=True,
    )

    # Milestones
    st.markdown(
        ui.section("Milestones", "Your study numbers so far"),
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="lq-grid-stats" style="margin-bottom:16px;">'
        + ui.stat_card("⏳", "Total Study Time", hours_text, f"{total_minutes} minutes")
        + ui.stat_card("✅", "Completed Sessions", str(completed_count), "all time")
        + ui.stat_card("🔥", "Current Streak", f"{progress['current_streak']}d", f"Longest: {progress['longest_streak']}d")
        + ui.stat_card("📈", "Consistency", f"{consistency:.0f}%", "last 7 days")
        + '</div>',
        unsafe_allow_html=True,
    )

    # Badges
    st.markdown(
        ui.section("Badges", f"{len(earned)} of {len(badges)} unlocked"),
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="lq-card">{ui.badge_grid(badges)}</div>',
        unsafe_allow_html=True,
    )

    # Rank ladder
    st.markdown(
        ui.section("Rank Ladder", "Keep studying to climb"),
        unsafe_allow_html=True,
    )

    current_rank = progress["rank"]
    rows = []
    for rank_name, threshold in xp_engine.RANKS:
        if rank_name == current_rank:
            cls = "lq-current"
            note = "Current rank"
        elif progress["xp"] >= threshold:
            cls = "lq-reached"
            note = "Reached"
        else:
            cls = "lq-locked"
            note = f"{threshold - progress['xp']} XP away"
        icon = "◆" if cls == "lq-current" else ("✓" if cls == "lq-reached" else "🔒")
        rows.append(
            f'<div class="lq-ladder-row {cls}">'
            f'<span>{icon} <strong>{ui.esc(rank_name)}</strong></span>'
            f'<span class="lq-muted">{threshold} XP · {note}</span>'
            '</div>'
        )

    st.markdown(
        f'<div class="lq-card"><div class="lq-ladder">{"".join(rows)}</div></div>',
        unsafe_allow_html=True,
    )

    # XP rules
    st.markdown(
        f'<div class="lq-card">'
        '<div class="lq-card-head"><span>⚡ How XP works</span></div>'
        '<div class="lq-row"><div class="lq-row-main"><div class="lq-row-title">Complete a focus session</div></div><span class="lq-chip lq-chip-success">+100 XP</span></div>'
        '<div class="lq-row"><div class="lq-row-main"><div class="lq-row-title">Answer a Study Call</div></div><span class="lq-chip lq-chip-success">+50 XP</span></div>'
        '<div class="lq-row"><div class="lq-row-main"><div class="lq-row-title">Snooze a call</div></div><span class="lq-chip lq-chip-danger">−5 XP</span></div>'
        '<div class="lq-row"><div class="lq-row-main"><div class="lq-row-title">Skip a session</div></div><span class="lq-chip lq-chip-danger">−20 XP</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )

