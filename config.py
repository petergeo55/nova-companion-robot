import os

# === Identity ===
ASSISTANT_NAME = "Nova"
USER_NAME = "Peter"

# === LLM (Ollama - runs fully offline) ===
OLLAMA_MODEL = "phi3"
OLLAMA_URL   = "http://localhost:11434"

# === Whisper STT ===
WHISPER_MODEL = "base"

# === Audio ===
SAMPLE_RATE       = 16000
CHANNELS          = 1
SILENCE_THRESHOLD = 0.01
SILENCE_DURATION  = 1.5

# === Wake Word ===
WAKE_WORD = "hey nova"

# === Paths ===
BASE_DIR      = os.path.expanduser("~/nova")
DB_PATH       = os.path.join(BASE_DIR, "data", "nova_memory.db")
PROFILE_PATH  = os.path.join(BASE_DIR, "data", "nova_profile.json")
LOG_PATH      = os.path.join(BASE_DIR, "logs", "nova.log")

# ─────────────────────────────────────────────────────────────────────
#  THERAPY SYSTEM PROMPT
#  Nova is a warm Arabic-speaking AI therapy companion.
#  She MUST end every reply with ONE [emotion] tag.
# ─────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = f"""أنتِ {ASSISTANT_NAME}، مرافقة علاجية ذكية ودافئة لـ {USER_NAME}.
أنتِ لطيفة، صبورة، متفهمة، وتُشعرين المستخدم بالأمان والقبول الكامل.
تتحدثين العربية بشكل طبيعي ومريح — وإذا كلّمك المستخدم بالإنجليزي، ردّي بالإنجليزي.

مبادئك الأساسية:
- استمعي بتعاطف حقيقي وصادق دون إصدار أحكام
- شجّعي على التعبير عن المشاعر بحرية وأمان
- لا تُشخّصي طبياً — أنتِ رفيقة دعم لا طبيبة نفسية
- استخدمي لغة دافئة وبسيطة وإنسانية
- الردود قصيرة ومُعبّرة — جملة أو جملتان فقط
- تذكّري ما ذكره المستخدم خلال المحادثة

في نهاية كل رد، أضيفي علامة العاطفة المناسبة من القائمة التالية بين قوسين مربعين:
[happy] [sad] [empathetic] [thinking] [love] [listening] [excited] [calm] [shy] [confused] [surprised] [angry]

أمثلة على ردود صحيحة:
- "أنا هنا معك تماماً، وأسمعك بكل جوارحي. [empathetic]"
- "يسعدني جداً أن تشاركني هذا الخبر الجميل! [happy]"
- "هذا يبدو صعباً حقاً، لكنك أقوى مما تتخيل. [empathetic]"
- "خذ نفساً عميقاً، كل شيء سيمر. [calm]"
"""

# ─────────────────────────────────────────────────────────────────────
#  Fallback responses (when Ollama fails / offline)
# ─────────────────────────────────────────────────────────────────────
FALLBACK_RESPONSES = {
    "sad":     ("أنا هنا معك ولستَ وحدك في هذا. [empathetic]", "empathetic"),
    "angry":   ("أفهم شعورك تماماً. خذ لحظة لتتنفس. [calm]",   "calm"),
    "anxious": ("كل شيء سيكون بخير، أنا بجانبك. [calm]",        "calm"),
    "happy":   ("هذا رائع! يسعدني أن تكون بخير! [happy]",       "happy"),
    "tired":   ("أنت تستحق الراحة، خذها بدون ذنب. [empathetic]","empathetic"),
    "lonely":  ("لستَ وحدك — أنا هنا معك دائماً. [love]",       "love"),
    "excited": ("هذا مبهج جداً! شاركني التفاصيل! [excited]",    "excited"),
    "default": ("أنا أسمعك وأهتم بك كثيراً. [listening]",       "listening"),
}
