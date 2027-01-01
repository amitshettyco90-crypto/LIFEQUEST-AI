# LIFEQUEST AI

Your personal study companion — plan, focus, learn and build discipline.

Mobile-first Streamlit web app with a purple-black dashboard, study planner,
study reminders (Study Call, Normal Alarm, Sound Reminder), focus timer,
XP/ranks/badges and an AI Assistant page.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## AI Assistant (optional)

The AI Assistant page only answers when a real model is configured through
Streamlit secrets. No fake replies are generated.

Create `.streamlit/secrets.toml` (or use Streamlit Community Cloud →
App → Settings → Secrets):

```toml
OPENAI_API_KEY = "your-key-here"
AI_MODEL = "gpt-4o-mini"
# AI_BASE_URL = "https://api.openai.com/v1"   # any OpenAI-compatible endpoint
```

## Notes

- Data is stored locally in `data/lifequest.db` (SQLite).
- Reminders work while the app is open in the browser. They do not fire when
  the app or browser is closed.
- The Sound Reminder plays a short beep. Some browsers block audio until you
  interact with the page once.
