import subprocess
import tempfile
import os
import socket
import logging

logger = logging.getLogger(__name__)


def _detect_language(text):
    arabic_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
    return "ar" if arabic_chars / max(len(text), 1) > 0.3 else "en"


def _is_online():
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=2)
        return True
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────
#  Find Bluetooth / wireless headphone output
# ─────────────────────────────────────────────────────────────────────
def _get_bluetooth_sink():
    """
    Returns the PulseAudio/PipeWire sink name for the connected
    Bluetooth headphone, or None if not found.
    """
    try:
        result = subprocess.run(
            ["pactl", "list", "sinks", "short"],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            line_lower = line.lower()
            if any(kw in line_lower for kw in ["bluetooth", "bluez", "a2dp", "headphone",
                                                "headset", "wireless", "btsco"]):
                # pactl short format: <index> <name> <driver> <state>
                sink_name = line.split()[1]
                logger.info(f"Bluetooth sink found: {sink_name}")
                return sink_name
    except Exception as e:
        logger.warning(f"Could not query PulseAudio sinks: {e}")
    return None


def _play_audio(filepath):
    """
    Plays an audio file, routing to Bluetooth sink when available.
    mpg123 for MP3, aplay/paplay for WAV.
    """
    sink = _get_bluetooth_sink()

    if filepath.endswith(".mp3"):
        if sink:
            # mpg123 → Bluetooth via PulseAudio
            cmd = ["mpg123", "-q", "--au", "pulse", filepath]
            # Simpler: set default sink env variable for this call
            env = os.environ.copy()
            env["PULSE_SINK"] = sink
            subprocess.run(["mpg123", "-q", filepath], check=True, env=env)
        else:
            subprocess.run(["mpg123", "-q", filepath], check=True)
    else:
        # WAV / other
        if sink:
            env = os.environ.copy()
            env["PULSE_SINK"] = sink
            subprocess.run(["aplay", "-q", filepath], env=env)
        else:
            subprocess.run(["aplay", "-q", filepath])


def speak_offline(text, lang=None):
    """Offline TTS using espeak-ng — works for Arabic and English."""
    if lang is None:
        lang = _detect_language(text)
    try:
        espeak_lang = "ar" if lang == "ar" else "en"
        sink = _get_bluetooth_sink()

        if sink:
            # Write espeak output to WAV then play on BT sink
            tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            subprocess.run(
                ["espeak-ng", "-v", espeak_lang, "-s", "140", "-a", "180",
                 "-w", tmp.name, text],
                check=True
            )
            env = os.environ.copy()
            env["PULSE_SINK"] = sink
            subprocess.run(["aplay", "-q", tmp.name], env=env)
            os.unlink(tmp.name)
        else:
            subprocess.run(
                ["espeak-ng", "-v", espeak_lang, "-s", "140", "-a", "180", text],
                check=True
            )
    except Exception as e:
        logger.error(f"Offline TTS error: {e}")


def speak_gtts(text, lang=None):
    """Online TTS using gTTS — better voice quality."""
    if lang is None:
        lang = _detect_language(text)
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang)
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        tts.save(tmp.name)
        _play_audio(tmp.name)
        os.unlink(tmp.name)
        return True
    except Exception as e:
        logger.error(f"Online TTS error: {e}")
        return False


def speak(text, lang=None):
    """Main speak function — uses gTTS if online, espeak-ng if offline."""
    if lang is None:
        lang = _detect_language(text)
    logger.info(f"Speaking [{lang}]: {text}")
    if _is_online():
        if not speak_gtts(text, lang):
            speak_offline(text, lang)
    else:
        speak_offline(text, lang)
