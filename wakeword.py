import sounddevice as sd
import numpy as np
import tempfile
import scipy.io.wavfile as wav
import os
import time
import logging
from config import WAKE_WORD, SAMPLE_RATE
from speech import MIC_DEVICE   # reuse same device resolved in speech.py

logger = logging.getLogger(__name__)

# All the ways the user might say the wake word
_TRIGGERS = [
    "hey nova", "nova", "نوفا", "هاي نوفا", "يا نوفا", "ها نوفا"
]


def _contains_wake_word(text):
    text_lower = text.lower().strip()
    return any(t in text_lower for t in _TRIGGERS)


def listen_for_wake_word(model, callback):
    """
    Runs forever in a loop.
    Listens in 3-second chunks, transcribes each chunk.
    When wake word detected → calls callback().
    """
    logger.info(f"Waiting for wake word: '{WAKE_WORD}' (device {MIC_DEVICE}) ...")
    chunk_size = int(SAMPLE_RATE * 3)

    while True:
        try:
            audio = sd.rec(
                chunk_size,
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                device=MIC_DEVICE       # ← explicit USB mic
            )
            sd.wait()
            audio = audio.flatten()

            # Skip if silence (nobody talking)
            if np.abs(audio).mean() < 0.005:
                continue

            tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            wav.write(tmp.name, SAMPLE_RATE, (audio * 32767).astype(np.int16))
            result = model.transcribe(tmp.name, language=None)
            os.unlink(tmp.name)

            text = result["text"].strip()
            if text:
                logger.debug(f"Wake word check: '{text}'")

            if _contains_wake_word(text):
                logger.info("Wake word detected!")
                callback()
                time.sleep(0.5)

        except Exception as e:
            logger.error(f"Wake word loop error: {e}")
            time.sleep(1)
