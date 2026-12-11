"""
main.py — Nova Therapy Voice Assistant
========================================
تسلسل المحادثة:
  wake word → LISTENING → يسجل → THINKING
  → Ollama (therapy) → SPEAKING → يتكلم
  → emotion face (2 ثانية) → IDLE
"""

import threading
import logging
import os
import sys
import time

# ── Logging setup (أول حاجة) ────────────────────────────────────────
os.makedirs(os.path.expanduser("~/nova/logs"), exist_ok=True)
os.makedirs(os.path.expanduser("~/nova/data"), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(os.path.expanduser("~/nova/logs/nova.log")),
        logging.StreamHandler(sys.stdout),
    ]
)

logger = logging.getLogger(__name__)

from config import ASSISTANT_NAME, USER_NAME, WAKE_WORD
from memory import init_db, save_message, start_new_session
from speech import load_model, listen_and_transcribe
from tts import speak
from brain import think, detect_user_emotion
from wakeword import listen_for_wake_word
from face import (
    NovaFace,
    IDLE, LISTENING, THINKING, SPEAKING,
    HAPPY, SAD, EXCITED, CONFUSED,
    EMPATHETIC, CALM, LOVE, SHY, SURPRISED, ANGRY,
)

# Global face reference
face: NovaFace = None

# Emotion display durations (seconds)
_EMOTION_DURATION = {
    HAPPY:      2.5,
    SAD:        3.0,
    EXCITED:    2.0,
    CONFUSED:   2.5,
    EMPATHETIC: 3.5,   # أطول — يخلي Nova تفضل في حالة التعاطف
    CALM:       3.0,
    LOVE:       3.0,
    SHY:        2.0,
    SURPRISED:  2.0,
    ANGRY:      2.5,
}


def on_wake_word():
    """بيتنادى كل ما يُكتشف wake word."""
    global face

    face.set_state(LISTENING)
    speak("نعم؟", "ar")

    try:
        # تسجيل + STT
        text, lang = listen_and_transcribe()

        if not text.strip():
            face.set_state(IDLE)
            return

        logger.info(f"{USER_NAME}: {text}")
        save_message("user", text)

        # ① كشف مشاعر المستخدم من النص
        user_emotion = detect_user_emotion(text)
        logger.info(f"User emotion: {user_emotion}")

        # ② تفكير — Ollama Therapy
        face.set_state(THINKING)
        reply, face_emotion = think(text, lang, user_emotion)

        logger.info(f"{ASSISTANT_NAME} [{face_emotion}]: {reply}")
        save_message("assistant", reply)

        # ③ الكلام
        face.set_state(SPEAKING)
        speak(reply, lang)

        # ④ إظهار المشاعر على الوجه
        face.set_state(face_emotion)
        duration = _EMOTION_DURATION.get(face_emotion, 2.5)
        time.sleep(duration)

        face.set_state(IDLE)

    except Exception as e:
        logger.error(f"Conversation error: {e}")
        face.set_state(IDLE)


def assistant_thread(model):
    """بيشتغل في background — بيستنى wake word للأبد."""
    listen_for_wake_word(model, on_wake_word)


def main():
    global face

    print(f"\n🤖  Starting {ASSISTANT_NAME} Therapy Mode...\n")

    # Database + emotional profile
    init_db()
    start_new_session()

    # Whisper model
    model = load_model()

    # وجه النوفا
    face = NovaFace()
    face.set_state(IDLE)

    # Assistant thread في الخلفية
    t = threading.Thread(target=assistant_thread, args=(model,), daemon=True)
    t.start()

    # تحية ترحيبية
    greeting = (
        f"مرحباً يا {USER_NAME}، أنا {ASSISTANT_NAME}، "
        "مرافقتك العلاجية. "
        "أنا هنا لأسمعك وأدعمك في أي وقت. "
        "قولي هاي نوفا وأنا هنا."
    )
    logger.info(greeting)

    face.set_state(EMPATHETIC)
    speak(greeting, "ar")
    time.sleep(2)
    face.set_state(IDLE)

    logger.info(f"Waiting for wake word: '{WAKE_WORD}'")

    # Face loop على الـ main thread (pygame requirement)
    face.run_loop()

    logger.info(f"{ASSISTANT_NAME} stopped.")


if __name__ == "__main__":
    main()
