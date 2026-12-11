# Nova — تعليمات التثبيت

## الخطوة 1 — باكدجات النظام

```bash
sudo apt update
sudo apt install python3-pip python3-venv mpg123 portaudio19-dev ffmpeg espeak-ng -y
```

## الخطوة 2 — تثبيت Ollama (المخ الأوفلاين)

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

## الخطوة 3 — تحميل موديل Phi-3 (مرة واحدة بس، ~2GB)

```bash
ollama pull phi3
```

## الخطوة 4 — البيئة الافتراضية

```bash
cd ~/nova
python3 -m venv venv
source venv/bin/activate
```

## الخطوة 5 — Python packages

```bash
pip install -r requirements.txt
```

## الخطوة 6 — تشغيل نوفا يدوياً (للتجربة)

```bash
cd ~/nova
source venv/bin/activate
python main.py
```

## الخطوة 7 — تشغيل تلقائي عند بدء التشغيل (اختياري)

```bash
sudo cp nova.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable nova
sudo systemctl start nova
```

---

## ملاحظات

- الكاميرا: لو الكاميرا الرسمية مش بتشتغل، شغّل هذا الأمر أولاً:
  ```bash
  sudo raspi-config
  # Interface Options → Camera → Enable
  ```

- لو الصوت مش شغال على الـ USB speaker:
  ```bash
  # اختار الـ USB device
  pacmd set-default-sink $(pacmd list-sinks | grep -i usb | head -1 | awk '{print $2}')
  ```

- إيقاف نوفا:
  ```bash
  sudo systemctl stop nova
  ```
  أو اضغط ESC على الشاشة.
