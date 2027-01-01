"""AI model client for LIFEQUEST AI.

The assistant only replies when a real model is configured through
Streamlit secrets. No fake or hardcoded model replies are produced here.

Configuration (Streamlit secrets, or environment for local use):

    AI_PROVIDER = "openai"                    # only OpenAI-compatible APIs
    OPENAI_API_KEY = "..."                    # required
    AI_MODEL = "gpt-4o-mini"                  # optional
    AI_BASE_URL = "https://api.openai.com/v1" # optional, OpenAI-compatible
"""

import json
import os
import urllib.error
import urllib.request


class AIError(Exception):
    """Raised when the AI service cannot answer."""


def _secret(key, default=""):
    """Read a value from Streamlit secrets, then environment variables."""

    value = None

    try:
        import streamlit as st

        try:
            value = st.secrets.get(key)
        except Exception:
            value = None
    except Exception:
        value = None

    if value in (None, ""):
        value = os.environ.get(key, default)

    return value if value not in (None, "") else default


def get_config():
    return {
        "provider": str(_secret("AI_PROVIDER", "openai")),
        "api_key": str(_secret("OPENAI_API_KEY", "")),
        "model": str(_secret("AI_MODEL", "gpt-4o-mini")),
        "base_url": str(
            _secret("AI_BASE_URL", "https://api.openai.com/v1")
        ).rstrip("/"),
    }


def is_configured():
    return bool(get_config()["api_key"])


def chat(messages, timeout=60):
    """Send a chat history to the configured model and return the reply.

    ``messages`` is a list of {"role": "user" | "assistant" | "system",
    "content": "..."} items. Raises AIError with a safe message on failure.
    """

    config = get_config()

    if not config["api_key"]:
        raise AIError(
            "The AI model is not connected. Add OPENAI_API_KEY to "
            "Streamlit secrets to enable chat."
        )

    url = f"{config['base_url']}/chat/completions"

    payload = {
        "model": config["model"],
        "messages": messages,
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config['api_key']}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 401:
            raise AIError(
                "The AI service rejected the API key. Check OPENAI_API_KEY."
            ) from error
        if error.code == 429:
            raise AIError(
                "The AI service rate limit or quota was reached. Try again "
                "later or check your plan."
            ) from error
        raise AIError(
            f"The AI service returned error {error.code}. Check AI_MODEL, "
            "AI_BASE_URL and your API account."
        ) from error
    except Exception as error:
        raise AIError(
            "Could not reach the AI service. Check your internet connection "
            "and API settings."
        ) from error

    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise AIError("The AI service returned an unexpected response.") from error
