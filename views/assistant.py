"""AI Assistant chat page.

Replies come from a real configured AI model (core.ai). When no model is
configured, the page says so and does not produce fake answers.
"""

import streamlit as st

from core import ai, database
from views import components as ui

SYSTEM_PROMPT = (
    "You are LIFEQUEST AI, a friendly and concise study coach. "
    "Help the student plan study sessions, revise effectively, stay "
    "disciplined and understand their study material. Keep answers clear, "
    "practical and well structured."
)

SUGGESTIONS = [
    ("7-day revision plan", "Build me a 7-day revision plan for my upcoming exam."),
    ("Stay focused", "How can I stay focused during a 45-minute study session?"),
    ("Active recall", "Explain active recall and how I can use it today."),
    ("Weekly timetable", "Suggest a weekly study timetable for 3 subjects."),
]

MAX_FILE_CHARS = 8000
MAX_FILE_BYTES = 200_000


def _extract_text(uploaded):
    if not uploaded:
        return "", ""
    name = uploaded.name
    try:
        raw = uploaded.getvalue()[:MAX_FILE_BYTES]
        text = raw.decode("utf-8", errors="ignore").strip()
        return name, text[:MAX_FILE_CHARS]
    except Exception:
        return name, ""


def _send(text, attachment_name="", attachment_text=""):
    text = (text or "").strip()

    if not text and not attachment_text:
        return

    display = text or f"Attached file: {attachment_name}"
    database.add_chat_message("user", display, attachment_name)

    st.session_state["lq_uploader_key"] = (
        int(st.session_state.get("lq_uploader_key", 0)) + 1
    )
    st.session_state["lq_ai_error"] = ""

    if not ai.is_configured():
        st.session_state["lq_ai_error"] = (
            "The AI model is not connected. Add OPENAI_API_KEY to "
            "Streamlit secrets to enable chat."
        )
        st.rerun()

    history = database.get_chat_messages(limit=40)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    for index, message in enumerate(history):
        if message.get("role") not in ("user", "assistant"):
            continue
        content = message.get("content", "")
        if (
            index == len(history) - 1
            and message.get("role") == "user"
            and attachment_text
        ):
            content = (
                f"{text}\n\nAttached file ({attachment_name}):\n"
                f"{attachment_text}"
            ).strip()
        messages.append({"role": message["role"], "content": content})

    try:
        with st.spinner("LIFEQUEST AI is thinking…"):
            reply = ai.chat(messages)
    except ai.AIError as error:
        st.session_state["lq_ai_error"] = str(error)
        st.rerun()

    database.add_chat_message("assistant", reply)
    st.rerun()


def render():
    configured = ai.is_configured()
    config = ai.get_config()

    st.markdown(
        '<div class="lq-hero">'
        '<div class="lq-kicker">AI Assistant</div>'
        '<h1>🤖 LIFEQUEST Assistant</h1>'
        '<p>Your study coach. Plans, explanations and focus tips.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    if configured:
        st.markdown(
            f'<div style="margin-bottom:12px;"><span class="lq-chip lq-chip-success">'
            f'● Connected · {ui.esc(config["model"])}</span></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div style="margin-bottom:12px;"><span class="lq-chip lq-chip-warn">'
            '● AI model not connected</span></div>',
            unsafe_allow_html=True,
        )
        st.info(
            "This page uses a real AI model. No model reply is generated until "
            "you connect one — nothing here is faked.\n\n"
            "**How to connect (Streamlit secrets):**\n"
            "1. Get an API key from your AI provider.\n"
            "2. Add `OPENAI_API_KEY` to `.streamlit/secrets.toml` locally, or "
            "in Streamlit Community Cloud under App → Settings → Secrets.\n"
            "3. Optional settings: `AI_MODEL` (default `gpt-4o-mini`) and "
            "`AI_BASE_URL` for any OpenAI-compatible endpoint."
        )

    error = st.session_state.pop("lq_ai_error", "")
    if error:
        st.error(error)

    # Conversation history
    messages = database.get_chat_messages()

    if messages:
        for message in messages:
            role = message.get("role", "assistant")
            avatar = "🧑" if role == "user" else "🎯"
            with st.chat_message(role, avatar=avatar):
                st.markdown(message.get("content", ""))
                if message.get("attachment"):
                    st.caption(f"📎 {message['attachment']}")
    else:
        st.markdown(
            f'<div class="lq-card">{ui.empty_state("💬", "Ask about your studies, plans or focus. Start with a suggestion below.")}</div>',
            unsafe_allow_html=True,
        )

    # Suggested prompts
    st.markdown(ui.section("Suggested prompts"), unsafe_allow_html=True)

    cols = st.columns(2)
    for index, (label, prompt) in enumerate(SUGGESTIONS):
        with cols[index % 2]:
            if st.button(
                label,
                key=f"suggest_{index}",
                use_container_width=True,
                disabled=not configured,
            ):
                _send(prompt)

    # Attachment
    st.markdown(ui.section("Attach a file (optional)"), unsafe_allow_html=True)

    uploader_key = f"lq_upload_{st.session_state.get('lq_uploader_key', 0)}"
    uploaded = st.file_uploader(
        "Attach a text file",
        type=["txt", "md", "csv", "json"],
        key=uploader_key,
        label_visibility="collapsed",
    )
    st.caption(
        "Text files only (.txt, .md, .csv, .json). The file text is sent with "
        "your next message."
    )

    # Message input
    with st.form("ai_chat_form", clear_on_submit=True):
        prompt = st.text_input(
            "Message",
            placeholder="Ask LIFEQUEST AI anything about your studies…",
            label_visibility="collapsed",
            disabled=not configured,
        )
        col1, col2 = st.columns([3, 1])
        with col1:
            send = st.form_submit_button(
                "Send", use_container_width=True, disabled=not configured
            )
        with col2:
            clear = st.form_submit_button("Clear", use_container_width=True)

    if clear:
        database.clear_chat_messages()
        st.session_state["lq_ai_error"] = ""
        st.rerun()

    if send:
        attachment_name, attachment_text = _extract_text(uploaded)
        if not prompt.strip() and not attachment_text:
            st.warning("Type a message or attach a text file first.")
        else:
            _send(prompt, attachment_name, attachment_text)

    st.caption(
        "Replies come from the configured AI model. LIFEQUEST AI does not "
        "generate or fake model answers."
    )
