#!/usr/bin/env python3
"""
test_audio.py — اختبار المايك والسماعة قبل ما تشغل Nova
تشغيل:  python3 test_audio.py
"""

import sounddevice as sd
import numpy as np
import subprocess
import sys
import os
import tempfile
import scipy.io.wavfile as wav

# ─── Colors ────────────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RESET  = "\033[0m"

ok   = lambda s: print(f"{GREEN}  ✓ {s}{RESET}")
fail = lambda s: print(f"{RED}  ✗ {s}{RESET}")
info = lambda s: print(f"{CYAN}  → {s}{RESET}")
warn = lambda s: print(f"{YELLOW}  ⚠ {s}{RESET}")


# ══════════════════════════════════════════════════════════════════════
#  1. List all audio devices
# ══════════════════════════════════════════════════════════════════════
print(f"\n{CYAN}{'═'*55}")
print("  NOVA AUDIO TEST")
print(f"{'═'*55}{RESET}\n")

print("📋  All audio devices:")
devices = sd.query_devices()
for i, d in enumerate(devices):
    tag = ""
    if d["max_input_channels"] > 0:
        tag += " [INPUT]"
    if d["max_output_channels"] > 0:
        tag += " [OUTPUT]"
    print(f"   [{i:2d}] {d['name']}{tag}")


# ══════════════════════════════════════════════════════════════════════
#  2. Find USB microphone
# ══════════════════════════════════════════════════════════════════════
print(f"\n🎤  Looking for USB microphone...")

mic_device = None
for i, dev in enumerate(devices):
    if dev["max_input_channels"] > 0:
        name_lower = dev["name"].lower()
        if any(kw in name_lower for kw in ["usb", "3.5", "uac", "audio adapter",
                                            "c-media", "cmedia", "pcm2902",
                                            "usb audio", "headset"]):
            mic_device = i
            ok(f"USB mic found → [{i}] {dev['name']}")
            break

if mic_device is None:
    warn("No USB mic found by keyword — using default input device")
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            mic_device = i
            info(f"Using → [{i}] {dev['name']}")
            break

if mic_device is None:
    fail("No input device found at all! Check USB connection.")
    sys.exit(1)


# ══════════════════════════════════════════════════════════════════════
#  3. Record 2 seconds from mic
# ══════════════════════════════════════════════════════════════════════
print(f"\n🔴  Recording 2 seconds from device [{mic_device}]...")
print("     (say something!)")

try:
    SAMPLE_RATE = 16000
    audio = sd.rec(
        int(SAMPLE_RATE * 2),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=mic_device
    )
    sd.wait()
    audio = audio.flatten()
    volume = np.abs(audio).mean()
    ok(f"Recorded — average volume: {volume:.5f}")

    if volume < 0.001:
        warn("Volume is very low — check mic is plugged in and not muted")
    elif volume > 0.0005:
        ok("Mic is picking up sound correctly ✓")

except Exception as e:
    fail(f"Recording failed: {e}")
    sys.exit(1)


# ══════════════════════════════════════════════════════════════════════
#  4. Playback test — Bluetooth sink detection
# ══════════════════════════════════════════════════════════════════════
print(f"\n🔊  Looking for Bluetooth headphone...")

bt_sink = None
try:
    result = subprocess.run(
        ["pactl", "list", "sinks", "short"],
        capture_output=True, text=True, timeout=5
    )
    for line in result.stdout.splitlines():
        line_lower = line.lower()
        if any(kw in line_lower for kw in ["bluetooth", "bluez", "a2dp",
                                            "headphone", "headset", "wireless"]):
            bt_sink = line.split()[1]
            ok(f"Bluetooth sink found: {bt_sink}")
            break

    if bt_sink is None:
        warn("No Bluetooth sink found — will use default output")
        info("Make sure your headphone is paired and connected:")
        info("  bluetoothctl → connect <MAC>")

except FileNotFoundError:
    warn("pactl not found — install pulseaudio-utils:")
    info("  sudo apt install pulseaudio-utils")
except Exception as e:
    warn(f"Could not query sinks: {e}")


# ══════════════════════════════════════════════════════════════════════
#  5. Play recorded audio back
# ══════════════════════════════════════════════════════════════════════
print(f"\n▶   Playing back recorded audio...")

try:
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wav.write(tmp.name, SAMPLE_RATE, (audio * 32767).astype(np.int16))

    env = os.environ.copy()
    if bt_sink:
        env["PULSE_SINK"] = bt_sink
        info(f"Routing playback to Bluetooth: {bt_sink}")

    result = subprocess.run(["aplay", "-q", tmp.name], env=env,
                             capture_output=True, text=True)
    os.unlink(tmp.name)

    if result.returncode == 0:
        ok("Playback succeeded — did you hear yourself? ✓")
    else:
        fail(f"aplay error: {result.stderr.strip()}")

except Exception as e:
    fail(f"Playback failed: {e}")


# ══════════════════════════════════════════════════════════════════════
#  6. Test espeak-ng offline TTS
# ══════════════════════════════════════════════════════════════════════
print(f"\n🗣   Testing espeak-ng (offline TTS)...")

try:
    env = os.environ.copy()
    if bt_sink:
        # write to wav then play
        tmp2 = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        subprocess.run(
            ["espeak-ng", "-v", "ar", "-s", "140", "-a", "180",
             "-w", tmp2.name, "مرحبا، اختبار الصوت"],
            check=True, capture_output=True
        )
        env["PULSE_SINK"] = bt_sink
        subprocess.run(["aplay", "-q", tmp2.name], env=env, check=True)
        os.unlink(tmp2.name)
    else:
        subprocess.run(
            ["espeak-ng", "-v", "ar", "-s", "140", "-a", "180", "مرحبا، اختبار الصوت"],
            check=True, capture_output=True
        )
    ok("espeak-ng Arabic TTS works ✓")

except FileNotFoundError:
    fail("espeak-ng not installed → sudo apt install espeak-ng")
except Exception as e:
    fail(f"espeak-ng error: {e}")


# ══════════════════════════════════════════════════════════════════════
#  Summary
# ══════════════════════════════════════════════════════════════════════
print(f"\n{CYAN}{'═'*55}")
print("  SUMMARY")
print(f"{'═'*55}{RESET}")
ok(f"Mic device index: {mic_device}")
if bt_sink:
    ok(f"Bluetooth sink:   {bt_sink}")
else:
    warn("Bluetooth sink:   not found (using default)")

print(f"""
{YELLOW}If everything looks good, copy these files to your project:
  speech.py   → explicit mic device {mic_device}
  wakeword.py → uses same device
  tts.py      → routes to Bluetooth{RESET}

Then run:  python3 main.py
""")
