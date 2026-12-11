"""
brain.py — Nova Therapy AI Engine
==================================
- Detects user emotion from Arabic/English text (keyword matching)
- Sends message + emotion context to Ollama (offline)
- Extracts [emotion] tag from AI reply → maps to face state
- Falls back gracefully if Ollama is down
"""

import re
import ollama
import logging
import random
from config import OLLAMA_MODEL, SYSTEM_PROMPT, FALLBACK_RESPONSES
from memory import build_memory_context, get_recent_history, update_emotion_profile

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────
#  User emotion keyword dictionary (Arabic + English)
# ─────────────────────────────────────────────────────────────────────
_USER_EMOTION_KEYWORDS: dict[str, list[str]] = {
    "happy": [
        "سعيد", "سعيدة", "فرحان", "فرحانة", "مبسوط", "مبسوطة",
        "ممتاز", "رائع", "أحب", "بحب", "حلو", "بخير", "تمام",
        "happy", "great", "wonderful", "glad", "excellent", "awesome",
    ],
    "sad": [
        "حزين", "حزينة", "زعلان", "زعلانة", "أبكي", "بكاء",
        "وحيد", "تعبان", "محطم", "محبط", "مش كويس", "ما في أمل",
        "sad", "unhappy", "depressed", "down", "miserable", "crying",
    ],
    "angry": [
        "غاضب", "غاضبة", "زعلان", "مستفز", "غضبان", "قرفان",
        "مش طايق", "تعبت منه", "كره", "بكره",
        "angry", "furious", "annoyed", "frustrated", "mad",
    ],
    "anxious": [
        "قلق", "قلقة", "خايف", "خايفة", "توتر", "متوتر",
        "مرعوب", "ضغط", "إجهاد", "مش قادر أتنفس",
        "anxious", "worried", "nervous", "scared", "stressed", "panic",
    ],
    "love": [
        "أحبك", "بحبك", "حب", "مشتاق", "مشتاقة",
        "وحشتني", "أعزك", "حبيبي", "حبيبتي",
        "love", "miss", "adore", "care",
    ],
    "tired": [
        "تعبان", "تعبانة", "مرهق", "مرهقة", "نعسان", "نعسانة",
        "محتاج راحة", "خلاص", "ما قادر",
        "tired", "exhausted", "sleepy", "drained", "burnt out",
    ],
    "confused": [
        "مش فاهم", "مش فاهمة", "حائر", "حائرة", "ما أعرف",
        "مش عارف", "محتار",
        "confused", "lost", "unclear", "don't understand",
    ],
    "excited": [
        "متحمس", "متحمسة", "رائع", "ما يصدق", "عظيم",
        "ياه", "وووو", "مو طبيعي",
        "excited", "thrilled", "pumped", "wow", "amazing",
    ],
    "lonely": [
        "وحيد", "وحيدة", "ما في أحد", "محتاج أحد",
        "ما عندي صاحب", "ما يفهمني",
        "lonely", "alone", "isolated", "no one",
    ],
}

# ─────────────────────────────────────────────────────────────────────
#  [emotion] tag → face state mapping
# ─────────────────────────────────────────────────────────────────────
_TAG_TO_FACE: dict[str, str] = {
    "happy":      "happy",
    "sad":        "sad",
    "empathetic": "empathetic",
    "thinking":   "thinking",
    "love":       "love",
    "listening":  "listening",
    "excited":    "excited",
    "calm":       "calm",
    "shy":        "shy",
    "confused":   "confused",
    "surprised":  "surprised",
    "angry":      "angry",
}


def detect_user_emotion(text: str) -> str:
    """
    Detect the dominant emotion from user's text.
    Returns emotion key string (e.g. "sad", "happy", "neutral").
    """
    if not text:
        return "neutral"

    text_lower = text.lower()
    scores = {emotion: 0 for emotion in _USER_EMOTION_KEYWORDS}

    for emotion, keywords in _USER_EMOTION_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                scores[emotion] += 1

    best       = max(scores, key=scores.get)
    best_score = scores[best]

    if best_score == 0:
        return "neutral"

    logger.info(f"User emotion detected: {best} (score {best_score})")
    return best


def extract_emotion_from_reply(ai_text: str) -> tuple[str, str]:
    """
    Extract [emotion_tag] from the AI reply.
    Returns (face_state, clean_text_without_tag).

    Example:
        "أنا هنا معك [empathetic]" → ("empathetic", "أنا هنا معك")
    """
    match = re.search(r'\[(\w+)\]', ai_text)
    if match:
        tag        = match.group(1).lower()
        face_state = _TAG_TO_FACE.get(tag, "listening")
        clean_text = re.sub(r'\[\w+\]', '', ai_text).strip()
        logger.info(f"Nova emotion tag: [{tag}] → face: {face_state}")
        return face_state, clean_text

    # No tag found — default to listening
    return "listening", ai_text.strip()


def think(text: str, lang: str = "ar", user_emotion: str = "neutral") -> tuple[str, str]:
    """
    Send message to Ollama (phi3, offline).
    Returns (clean_reply_text, face_state).

    user_emotion: passed as context hint to the model.
    """
    try:
        memory_context = build_memory_context()
        history        = get_recent_history(10)

        system = SYSTEM_PROMPT
        if memory_context:
            system += "\n\n" + memory_context

        # Build messages
        messages = [{"role": "system", "content": system}]
        for msg in history:
            messages.append(msg)

        # Add user emotion hint to message
        user_content = text
        if user_emotion and user_emotion != "neutral":
            emotion_ar = {
                "sad":     "حزن",    "angry":   "غضب",
                "anxious": "قلق",    "happy":   "سعادة",
                "tired":   "تعب",    "lonely":  "وحدة",
                "excited": "حماس",   "confused": "حيرة",
                "love":    "محبة",
            }.get(user_emotion, user_emotion)
            user_content += f"\n[المشاعر المكتشفة: {emotion_ar}]"

        messages.append({"role": "user", "content": user_content})

        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=messages
        )

        raw_reply  = response["message"]["content"].strip()
        face_state, clean_reply = extract_emotion_from_reply(raw_reply)

        # Save emotion to profile
        update_emotion_profile(user_emotion)

        logger.info(f"Nova [{face_state}]: {clean_reply}")
        return clean_reply, face_state

    except Exception as e:
        logger.error(f"Brain error: {e}")
        fallback = FALLBACK_RESPONSES.get(
            user_emotion,
            FALLBACK_RESPONSES["default"]
        )
        reply_text, face_state = fallback
        # Strip tag from fallback text
        _, clean = extract_emotion_from_reply(reply_text)
        return clean, face_state
