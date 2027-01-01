"""Focus timer and study reminder system.

Reminders run inside the open app (browser tab). They do NOT fire when the
app is closed. A native/background notification system is not implemented.
"""

import time
from datetime import date, datetime, time as dtime, timedelta

import streamlit as st
from streamlit.components.v1 import html as components_html

from core import database, xp_engine

FOCUS_KEY = "lq_focus"

REMINDER_LABELS = {
    "study_call": "Study Call",
    "normal_alarm": "Normal Alarm",
    "sound": "Sound Reminder",
    "normal": "Normal Alarm",
}


def reminder_label(value):
    return REMINDER_LABELS.get(value or "normal_alarm", "Normal Alarm")


def focus_state():
    return st.session_state.get(FOCUS_KEY)


def start_focus(session_id, title, duration_minutes):
    seconds = max(60, int(duration_minutes) * 60)
    st.session_state[FOCUS_KEY] = {
        "session_id": session_id,
        "title": title or "Focus Session",
        "total": seconds,
        "remaining": seconds,
        "end_at": time.time() + seconds,
        "running": True,
        "completed": False,
        "xp_awarded": False,
    }


def stop_focus():
    st.session_state[FOCUS_KEY] = None


def _complete(state):
    state["completed"] = True
    state["running"] = False
    state["remaining"] = 0

    session_id = state.get("session_id")

    if session_id and not state.get("xp_awarded"):
        database.complete_session(session_id)
        xp_engine.award("complete_session", session_id)
        state["xp_awarded"] = True


def render_active():
    """Show the live focus timer on every page while a focus session runs."""

    if not st.session_state.get(FOCUS_KEY):
        return

    _timer_fragment()


@st.fragment(run_every=1.0)
def _timer_fragment():
    state = st.session_state.get(FOCUS_KEY)

    if not state:
        return

    if state["running"] and not state.get("completed"):
        remaining = max(0, int(round(state["end_at"] - time.time())))
        state["remaining"] = remaining
        if remaining <= 0:
            _complete(state)

    remaining = max(0, int(state.get("remaining", 0)))
    minutes, seconds = divmod(remaining, 60)
    total = max(1, int(state["total"]))
    pct = min(1.0, max(0.0, (total - remaining) / total))

    with st.container(key="focus_panel"):
        if state.get("completed"):
            st.markdown(
                '<div class="lq-focus-label">Session complete</div>'
                '<div class="lq-focus-title">🎉 Great work! XP has been added. '
                'Take a short break.</div>',
                unsafe_allow_html=True,
            )
            if st.button("Close", key="focus_close", use_container_width=True):
                stop_focus()
                st.rerun()
            return

        status = "Focusing" if state["running"] else "Paused"
        st.markdown(
            f'<div class="lq-focus">'
            f'<div><div class="lq-focus-label">⏱ {status} · Focus Room</div>'
            f'<div class="lq-focus-title">{state["title"]}</div></div>'
            f'<div class="lq-focus-time">{minutes:02d}:{seconds:02d}</div>'
            '</div>'
            f'<div class="lq-bar"><div class="lq-bar-fill" '
            f'style="width:{pct * 100:.1f}%"></div></div>',
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns(2)

        if state["running"]:
            if col1.button("⏸ Pause", key="focus_pause", use_container_width=True):
                state["remaining"] = max(0, int(round(state["end_at"] - time.time())))
                state["running"] = False
                st.rerun(scope="fragment")
        else:
            if col1.button("▶ Resume", key="focus_resume", use_container_width=True):
                state["end_at"] = time.time() + max(1, state["remaining"])
                state["running"] = True
                st.rerun(scope="fragment")

        if col2.button("■ End session", key="focus_end", use_container_width=True):
            session_id = state.get("session_id")
            if session_id:
                database.update_session(session_id, status="skipped")
            stop_focus()
            st.rerun()


# --------------------------------------------------------------------------
# Reminders
# --------------------------------------------------------------------------

def _due_sessions():
    if database.get_setting("reminders_enabled", "True") != "True":
        return []

    now = datetime.now()
    today = date.today().isoformat()
    due = []

    for session in database.get_sessions(status="scheduled"):
        session_id = session["id"]

        if session.get("session_date") != today:
            continue

        if database.get_setting(f"answered_{session_id}") == "1":
            continue

        if database.get_setting(f"dismissed_{session_id}") == today:
            continue

        try:
            trigger = datetime.combine(
                date.fromisoformat(session["session_date"]),
                dtime.fromisoformat(session["start_time"]),
            )
        except (ValueError, TypeError):
            continue

        snooze = database.get_setting(f"snooze_{session_id}")
        if snooze:
            try:
                trigger = datetime.fromisoformat(snooze)
            except ValueError:
                pass

        if trigger <= now <= trigger + timedelta(minutes=20):
            due.append(session)

    due.sort(key=lambda item: item.get("start_time", ""))
    return due


def _play_beep_once(session):
    beeped = st.session_state.setdefault("lq_beeped", set())
    marker = f"{session['id']}-{datetime.now().strftime('%Y%m%d%H%M')}"

    if marker in beeped:
        return

    beeped.add(marker)

    components_html(
        """<script>
        (function () {
          try {
            var Ctx = window.AudioContext || window.webkitAudioContext;
            if (!Ctx) return;
            var ctx = new Ctx();
            var play = function (t, freq) {
              var o = ctx.createOscillator();
              var g = ctx.createGain();
              o.type = 'sine';
              o.frequency.value = freq;
              g.gain.setValueAtTime(0.0001, ctx.currentTime + t);
              g.gain.exponentialRampToValueAtTime(0.35, ctx.currentTime + t + 0.02);
              g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + t + 0.35);
              o.connect(g); g.connect(ctx.destination);
              o.start(ctx.currentTime + t);
              o.stop(ctx.currentTime + t + 0.4);
            };
            play(0, 880); play(0.45, 880); play(0.9, 1175);
          } catch (e) {}
        })();
        </script>""",
        height=0,
    )


def _answer(session):
    session_id = session["id"]
    database.save_setting(f"answered_{session_id}", "1")
    xp_engine.award("answer_call", session_id)
    start_focus(
        session_id,
        session.get("title") or session.get("subject_name") or "Study Session",
        session.get("duration") or 25,
    )
    st.rerun()


def _snooze(session):
    database.save_setting(
        f"snooze_{session['id']}",
        (datetime.now() + timedelta(minutes=10)).isoformat(timespec="seconds"),
    )
    st.rerun()


def _skip(session):
    database.update_session(session["id"], status="skipped")
    xp_engine.award("skip", session["id"])
    st.rerun()


@st.dialog("Incoming Study Call")
def _call_dialog(session):
    subject = session.get("subject_name") or "Study Session"
    chapter = session.get("chapter") or "General study"
    initial = subject.strip()[:1].upper() or "S"

    st.markdown(
        '<div class="lq-call">'
        f'<div class="lq-call-avatar">{initial}</div>'
        '<div class="lq-call-label">📞 LIFEQUEST Study Call</div>'
        f'<div class="lq-call-title">{subject}</div>'
        f'<div class="lq-call-sub">{chapter}<br>'
        f'⏰ {session.get("start_time", "")} · {session.get("duration", 0)} min</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.write("")
    if st.button("✅ Answer", key="call_answer", use_container_width=True):
        _answer(session)
    if st.button("😴 Snooze 10 min", key="call_snooze", use_container_width=True):
        _snooze(session)
    if st.button("⏭ Skip", key="call_skip", use_container_width=True):
        _skip(session)


@st.dialog("Study Reminder")
def _alarm_dialog(session):
    subject = session.get("subject_name") or "Study Session"
    chapter = session.get("chapter") or "General study"

    st.markdown(
        '<div class="lq-call">'
        '<div class="lq-call-avatar">🔔</div>'
        '<div class="lq-call-label">Normal Alarm</div>'
        f'<div class="lq-call-title">{subject}</div>'
        f'<div class="lq-call-sub">{chapter}<br>'
        f'⏰ {session.get("start_time", "")} · {session.get("duration", 0)} min</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.write("")
    if st.button("▶ Start session", key="alarm_start", use_container_width=True):
        _answer(session)
    if st.button("Dismiss", key="alarm_dismiss", use_container_width=True):
        database.save_setting(
            f"dismissed_{session['id']}", date.today().isoformat()
        )
        st.rerun()


@st.dialog("Sound Reminder")
def _sound_dialog(session):
    subject = session.get("subject_name") or "Study Session"
    chapter = session.get("chapter") or "General study"

    st.markdown(
        '<div class="lq-call">'
        '<div class="lq-call-avatar">🔊</div>'
        '<div class="lq-call-label">Sound Reminder</div>'
        f'<div class="lq-call-title">{subject}</div>'
        f'<div class="lq-call-sub">{chapter}<br>'
        f'⏰ {session.get("start_time", "")} · {session.get("duration", 0)} min</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.write("")
    if st.button("▶ Start session", key="sound_start", use_container_width=True):
        _answer(session)
    if st.button("Dismiss", key="sound_dismiss", use_container_width=True):
        database.save_setting(
            f"dismissed_{session['id']}", date.today().isoformat()
        )
        st.rerun()


def check_reminders():
    """Show the reminder for the first due session (call alarm or sound)."""

    due = _due_sessions()

    if not due:
        return

    session = due[0]
    reminder_type = session.get("reminder_type") or "normal_alarm"

    if reminder_type == "study_call":
        _call_dialog(session)
    elif reminder_type == "sound":
        _play_beep_once(session)
        _sound_dialog(session)
    else:
        _alarm_dialog(session)
