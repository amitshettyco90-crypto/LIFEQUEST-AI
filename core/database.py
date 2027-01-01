
import sqlite3
from pathlib import Path
from datetime import datetime

# Database location
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "lifequest.db"


def get_connection():
    """Create a database connection."""
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    """Create all application database tables."""

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS chapters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(subject_id)
                    REFERENCES subjects(id) ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER,
                chapter TEXT DEFAULT '',
                title TEXT NOT NULL,
                session_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                duration INTEGER NOT NULL,
                notes TEXT DEFAULT '',
                reminder_type TEXT DEFAULT 'normal_alarm',
                status TEXT DEFAULT 'scheduled',
                created_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY(subject_id)
                    REFERENCES subjects(id) ON DELETE SET NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS revisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER,
                chapter TEXT NOT NULL,
                revision_date TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(subject_id)
                    REFERENCES subjects(id) ON DELETE SET NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS xp_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                action TEXT NOT NULL,
                points INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(session_id)
                    REFERENCES study_sessions(id) ON DELETE SET NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                attachment TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        # Safe migration for databases created before reminder types existed.
        session_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(study_sessions)"
            ).fetchall()
        }

        if "reminder_type" not in session_columns:
            conn.execute(
                "ALTER TABLE study_sessions "
                "ADD COLUMN reminder_type TEXT DEFAULT 'normal_alarm'"
            )

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_date
            ON study_sessions(session_date)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_revisions_date
            ON revisions(revision_date)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_xp_session
            ON xp_history(session_id)
        """)


def add_subject(name, description=""):
    name = name.strip()

    if not name:
        raise ValueError("Subject name cannot be empty.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO subjects (name, description, created_at)
            VALUES (?, ?, ?)
            """,
            (name, description.strip(), datetime.now().isoformat())
        )
        return cursor.lastrowid


def get_subjects():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM subjects ORDER BY name"
        ).fetchall()
        return [dict(row) for row in rows]


def update_subject(subject_id, name, description=""):
    name = name.strip()

    if not name:
        raise ValueError("Subject name cannot be empty.")

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE subjects
            SET name = ?, description = ?
            WHERE id = ?
            """,
            (name, description.strip(), subject_id)
        )


def delete_subject(subject_id):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM subjects WHERE id = ?",
            (subject_id,)
        )


def add_chapter(subject_id, name):
    name = name.strip()

    if not name:
        raise ValueError("Chapter name cannot be empty.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO chapters
            (subject_id, name, created_at)
            VALUES (?, ?, ?)
            """,
            (subject_id, name, datetime.now().isoformat())
        )
        return cursor.lastrowid


def get_chapters(subject_id=None):
    with get_connection() as conn:
        if subject_id is None:
            rows = conn.execute("""
                SELECT chapters.*, subjects.name AS subject_name
                FROM chapters
                JOIN subjects ON subjects.id = chapters.subject_id
                ORDER BY subjects.name, chapters.name
            """).fetchall()
        else:
            rows = conn.execute("""
                SELECT * FROM chapters
                WHERE subject_id = ?
                ORDER BY name
            """, (subject_id,)).fetchall()

        return [dict(row) for row in rows]


def set_chapter_completed(chapter_id, completed=True):
    with get_connection() as conn:
        conn.execute(
            "UPDATE chapters SET completed = ? WHERE id = ?",
            (int(completed), chapter_id)
        )


REMINDER_TYPES = {"study_call", "normal_alarm", "sound"}


def add_session(
    title,
    session_date,
    start_time,
    duration,
    subject_id=None,
    chapter="",
    notes="",
    reminder_type="normal_alarm"
):
    title = title.strip()

    if not title:
        raise ValueError("Session title cannot be empty.")

    if int(duration) <= 0:
        raise ValueError("Duration must be greater than zero.")

    reminder_type = reminder_type or "normal_alarm"

    if reminder_type not in REMINDER_TYPES:
        raise ValueError("Invalid reminder type.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO study_sessions
            (
                subject_id, chapter, title, session_date,
                start_time, duration, notes, reminder_type,
                status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'scheduled', ?)
            """,
            (
                subject_id,
                chapter.strip(),
                title,
                str(session_date),
                str(start_time),
                int(duration),
                notes.strip(),
                reminder_type,
                datetime.now().isoformat()
            )
        )
        return cursor.lastrowid


def get_sessions(session_date=None, status=None):
    query = """
        SELECT study_sessions.*, subjects.name AS subject_name
        FROM study_sessions
        LEFT JOIN subjects
        ON subjects.id = study_sessions.subject_id
        WHERE 1 = 1
    """

    params = []

    if session_date is not None:
        query += " AND session_date = ?"
        params.append(str(session_date))

    if status is not None:
        query += " AND study_sessions.status = ?"
        params.append(status)

    query += " ORDER BY session_date, start_time"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def update_session(session_id, **fields):
    allowed = {
        "subject_id", "chapter", "title",
        "session_date", "start_time",
        "duration", "notes", "status", "reminder_type"
    }

    updates = {
        key: value for key, value in fields.items()
        if key in allowed
    }

    if not updates:
        return

    if "title" in updates:
        updates["title"] = str(updates["title"]).strip()
        if not updates["title"]:
            raise ValueError("Session title cannot be empty.")

    if "duration" in updates and int(updates["duration"]) <= 0:
        raise ValueError("Duration must be greater than zero.")

    if "status" in updates and updates["status"] not in {
        "scheduled", "completed", "missed", "skipped"
    }:
        raise ValueError("Invalid session status.")

    if "reminder_type" in updates and updates["reminder_type"] not in REMINDER_TYPES:
        raise ValueError("Invalid reminder type.")

    assignments = ", ".join(
        f"{key} = ?" for key in updates
    )

    values = list(updates.values()) + [session_id]

    with get_connection() as conn:
        conn.execute(
            f"UPDATE study_sessions SET {assignments} WHERE id = ?",
            values
        )


def delete_session(session_id):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM study_sessions WHERE id = ?",
            (session_id,)
        )


def complete_session(session_id):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE study_sessions
            SET status = 'completed', completed_at = ?
            WHERE id = ? AND status != 'completed'
            """,
            (datetime.now().isoformat(), session_id)
        )


def add_revision(subject_id, chapter, revision_date, notes=""):
    chapter = chapter.strip()

    if not chapter:
        raise ValueError("Chapter name cannot be empty.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO revisions
            (subject_id, chapter, revision_date, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                subject_id,
                chapter,
                str(revision_date),
                notes.strip(),
                datetime.now().isoformat()
            )
        )
        return cursor.lastrowid


def get_revisions():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT revisions.*, subjects.name AS subject_name
            FROM revisions
            LEFT JOIN subjects
            ON subjects.id = revisions.subject_id
            ORDER BY revision_date
        """).fetchall()
        return [dict(row) for row in rows]


def complete_revision(revision_id):
    with get_connection() as conn:
        conn.execute(
            "UPDATE revisions SET completed = 1 WHERE id = ?",
            (revision_id,)
        )


def award_xp(action, points, session_id=None):
    """Record an XP event once per session and action."""

    with get_connection() as conn:
        if session_id is not None:
            existing = conn.execute(
                """
                SELECT id FROM xp_history
                WHERE session_id = ? AND action = ?
                """,
                (session_id, action)
            ).fetchone()

            if existing:
                return False

        conn.execute(
            """
            INSERT INTO xp_history
            (session_id, action, points, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                session_id,
                action,
                int(points),
                datetime.now().isoformat()
            )
        )

        return True


def get_total_xp():
    with get_connection() as conn:
        result = conn.execute(
            "SELECT COALESCE(SUM(points), 0) FROM xp_history"
        ).fetchone()
        return result[0]


def get_setting(key, default=None):
    with get_connection() as conn:
        result = conn.execute(
            "SELECT value FROM settings WHERE key = ?",
            (key,)
        ).fetchone()

        return result["value"] if result else default


def save_setting(key, value):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, str(value))
        )


def get_int_setting(key, default=0):
    try:
        return int(float(get_setting(key, str(default))))
    except (TypeError, ValueError):
        return default


def add_chat_message(role, content, attachment=""):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO chat_messages (role, content, attachment, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (role, content, attachment, datetime.now().isoformat())
        )
        return cursor.lastrowid


def get_chat_messages(limit=200):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM (
                SELECT * FROM chat_messages
                ORDER BY id DESC
                LIMIT ?
            ) ORDER BY id ASC
            """,
            (int(limit),)
        ).fetchall()
        return [dict(row) for row in rows]


def clear_chat_messages():
    with get_connection() as conn:
        conn.execute("DELETE FROM chat_messages")


# Initialise the database when this module is imported.
init_db()

