# Nova: Offline Arabic Companion Robot (Raspberry Pi)

Nova is a voice companion robot that runs fully offline on a Raspberry Pi. You wake it with "Hey Nova", speak in Arabic or English, and it answers with a voice and an animated face that shows its emotion.

## Conversation loop

```
wake word -> LISTENING (record until silence) -> THINKING -> local LLM reply
          -> SPEAKING (text-to-speech) -> emotion face -> IDLE
```

| Module | What it does |
|---|---|
| `wakeword.py` | Listens for "Hey Nova" (and common variants) |
| `speech.py` | Records until silence, transcribes with OpenAI Whisper (runs locally) |
| `brain.py` | Detects the user's emotion from Arabic/English keywords, sends the message + memory context to a local LLM (Ollama, Phi-3), extracts the `[emotion]` tag from the reply, and falls back to canned replies if the LLM is down |
| `memory.py` | SQLite conversation history + a JSON emotional profile that persists across sessions |
| `tts.py` | Speaks the reply, picking Arabic or English automatically |
| `face.py` | Pygame animated face with 12 emotions and a microphone indicator |
| `test_audio.py` | Checks the microphone and speaker before running |

Nova is a supportive companion, not a medical tool: its prompt tells it never to diagnose.

## Run

Setup steps (Arabic): [INSTALL_AR.md](INSTALL_AR.md). In short, on Raspberry Pi OS:

```bash
sudo apt install python3-venv mpg123 portaudio19-dev ffmpeg espeak-ng
curl -fsSL https://ollama.com/install.sh | sh && ollama pull phi3
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python3 test_audio.py
python3 main.py          # ESC quits; nova.service runs it at boot
```

Stack: Python, Whisper, Ollama (Phi-3), SQLite, Pygame, OpenCV, Raspberry Pi.
