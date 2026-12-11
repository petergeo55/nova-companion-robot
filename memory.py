"""
memory.py — Nova Therapy Memory System
========================================
Two layers of memory:
  1. SQLite  → conversation messages (short/long term)
  2. JSON    → user emotional profile (persists across sessions)
"""

import sqlite3
import json
import os
import logging
from datetime import datetime
from config import DB_PATH, PROFILE_PATH

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────
#  SQLite — conversation messages & facts
# ─────────────────────────────────────────────────────────────────────

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS facts (
            key   TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            role      TEXT,
            content   TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    logger.info("Database ready.")


def save_fact(key: str, value: str):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO facts (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()


def get_fact(key: str):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT value FROM facts WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row[0] if row else None


def get_all_facts() -> dict:
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT key, value FROM facts").fetchall()
    conn.close()
    return dict(rows)


def save_message(role: str, content: str):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO messages (role, content) VALUES (?, ?)", (role, content))
    conn.commit()
    conn.close()


def get_recent_history(limit: int = 10) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [{"role": r, "content": c} for r, c in reversed(rows)]


def build_memory_context() -> str:
    """Build a context string from stored facts + emotional profile."""
    lines = []

    # Facts about the user
    facts = get_all_facts()
    if facts:
        lines.append("معلومات معروفة عن المستخدم:")
        for k, v in facts.items():
            lines.append(f"  - {k}: {v}")

    # Emotional profile
    profile_ctx = get_emotion_profile_context()
    if profile_ctx:
        lines.append(profile_ctx)

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────
#  JSON — user emotional profile (persistent across sessions)
# ─────────────────────────────────────────────────────────────────────

def _load_profile() -> dict:
    os.makedirs(os.path.dirname(PROFILE_PATH), exist_ok=True)
    if os.path.exists(PROFILE_PATH):
        try:
            with open(PROFILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info("Emotional profile loaded.")
                return data
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Could not load profile: {e}")
    return {
        "emotion_counts":  {},
        "total_sessions":  0,
        "last_session":    None,
    }


def _save_profile(profile: dict):
    try:
        with open(PROFILE_PATH, "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False, indent=2)
    except OSError as e:
        logger.error(f"Could not save profile: {e}")


def update_emotion_profile(emotion: str):
    """Record that the user expressed this emotion. Persists to JSON."""
    if not emotion or emotion == "neutral":
        return
    profile = _load_profile()
    counts  = profile.setdefault("emotion_counts", {})
    counts[emotion] = counts.get(emotion, 0) + 1
    _save_profile(profile)


def start_new_session():
    """Call at startup — increments session counter."""
    profile = _load_profile()
    profile["total_sessions"] = profile.get("total_sessions", 0) + 1
    profile["last_session"]   = datetime.now().isoformat()
    _save_profile(profile)
    logger.info(f"Session #{profile['total_sessions']} started.")


def get_emotion_profile_context() -> str:
    """
    Returns a short Arabic string describing user's emotional tendencies.
    Used as context in the AI system prompt.
    """
    profile = _load_profile()
    counts  = profile.get("emotion_counts", {})
    if not counts:
        return ""

    _EMOTION_ARABIC = {
        "happy":    "السعادة",
        "sad":      "الحزن",
        "angry":    "الغضب",
        "anxious":  "القلق",
        "love":     "المحبة",
        "tired":    "التعب",
        "confused": "الحيرة",
        "excited":  "الحماس",
        "lonely":   "الوحدة",
    }

    sorted_emotions = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    top    = sorted_emotions[:2]
    labels = [_EMOTION_ARABIC.get(e, e) for e, _ in top]
    return f"يميل هذا المستخدم للتعبير عن: {' و'.join(labels)}"
