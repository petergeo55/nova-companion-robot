import whisper
import sounddevice as sd
import numpy as np
import tempfile
import os
import scipy.io.wavfile as wav
import logging
from config import WHISPER_MODEL, SAMPLE_RATE, SILENCE_THRESHOLD, SILENCE_DURATION

logger = logging.getLogger(__name__)
_model = None


# ─────────────────────────────────────────────────────────────────────
#  Find USB microphone device automatically
# ─────────────────────────────────────────────────────────────────────
def _find_usb_mic_device():
    """
    Returns the device index of the first USB microphone found.
    Falls back to the system default input device if none found.
    """
    devices = sd.query_devices()
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            name_lower = dev["name"].lower()
            # Common USB mic keywords
            if any(kw in name_lower for kw in ["usb", "3.5", "uac", "audio adapter",
                                                "c-media", "cmedia", "pcm2902",
                                                "usb audio", "headset"]):
                logger.info(f"USB mic found → device {i}: {dev['name']}")
                return i

    # Fallback: first available input device
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            logger.warning(f"No USB mic found, using default input → device {i}: {dev['name']}")
            return i

    raise RuntimeError(
        "No input audio device found!\n"
        "Run: python3 -c \"import sounddevice as sd; print(sd.query_devices())\"\n"
        "to see all available devices."
    )


# Resolved once at import time
MIC_DEVICE = _find_usb_mic_device()


def load_model():
    global _model
    print("Loading Whisper model... (first time takes a moment)")
    _model = whisper.load_model(WHISPER_MODEL)
    print("Whisper ready.")
    return _model


def get_model():
    global _model
    if _model is None:
        load_model()
    return _model


def record_until_silence():
    print(f"Listening on device {MIC_DEVICE}...")
    chunks = []
    silent_count = 0
    chunk_sec = 0.5
    chunk_size = int(SAMPLE_RATE * chunk_sec)
    silence_needed = int(SILENCE_DURATION / chunk_sec)

    with sd.InputStream(
        device=MIC_DEVICE,          # ← explicit USB mic
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    ) as stream:
        while True:
            chunk, _ = stream.read(chunk_size)
            chunks.append(chunk.copy())
            volume = np.abs(chunk).mean()
            if volume < SILENCE_THRESHOLD:
                silent_count += 1
            else:
                silent_count = 0
            if silent_count >= silence_needed and len(chunks) > silence_needed:
                break

    return np.concatenate(chunks).flatten()


def transcribe(audio):
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wav.write(tmp.name, SAMPLE_RATE, (audio * 32767).astype(np.int16))
    result = get_model().transcribe(tmp.name)
    os.unlink(tmp.name)
    text = result["text"].strip()
    language = result.get("language", "en")
    return text, language


def listen_and_transcribe():
    audio = record_until_silence()
    text, language = transcribe(audio)
    logger.info(f"Heard [{language}]: {text}")
    return text, language
