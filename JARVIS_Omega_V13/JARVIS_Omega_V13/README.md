# JARVIS OMEGA V13 🤖
### Universal Local AI Controller — 100% Free, No API Keys, Python 3.14

---

## What V13 actually does

JARVIS is a floating-ball desktop assistant for Windows 11 that can:

- **Control any installed app** — not a hardcoded list. It deep-scans
  `Program Files`, `AppData`, the registry, and `PATH` to find any `.exe`,
  then drives it by reading the screen (OCR) and clicking/typing like a
  human would (`tools/universal_controller.py`).
- **Recommend + open free alternatives** when an app isn't installed
  (e.g. "edit my video" with no editor installed → opens DaVinci
  Resolve / Shotcut / Kdenlive's site, your choice).
- **Research any app or language on the fly** via DuckDuckGo search,
  caching what it learns (menus, shortcuts, export steps) into a local
  SQLite knowledge base so the next request is faster.
- **Flash any microcontroller** — Arduino Uno, ESP32, ESP32-S3, ESP8266,
  Pico, STM32, Teensy — via `arduino-cli`/`esptool`, not just one board.
- **Run home automation over a plain USB serial relay board** — no
  Alexa, no cloud, no WiFi requirement. Sends `LIGHT_ON`, `FAN_OFF`,
  etc. over serial to whatever microcontroller you've wired up.
- **Read the screen continuously in the background** (OCR every ~12s)
  so it always has fresh context on what app/window is active.
- **Detect and browse USB pendrives**, list and open files on them.
- Speak and listen in **Hinglish**, with a small floating glow-ball UI.

## Controls

| Key | Action |
|---|---|
| `ESC` | Hide the full window → show only the 52px ball. Press `ESC` again (ball has focus) or click the ball to restore the full GUI. |
| `SPACE` | Toggle voice listening on/off |
| `Ctrl+J` | Open chat panel |
| `Ctrl+O` | Open output/log panel |
| `Ctrl+T` | Settings |
| `Ctrl+S` | Quick screenshot |
| `Ctrl+Q` | Quit |

Ball glow: 🟠 orange = listening · 🟢 green = thinking/working · 🔵 blue = idle/done.

## How "control any app" actually works

1. JARVIS opens/focuses the app (`AppScanner` in `core/brain.py` finds it
   anywhere on disk — no per-app whitelist required).
2. It takes a screenshot and OCRs it (`vision/screen_vision.py`,
   `tools/universal_controller.py`) to get every visible button/menu/label
   and its on-screen coordinates.
3. The model is told, in plain English, what you asked for
   (`do_in_app`, `click_ui`, `find_and_type`, `app_action`, …) and picks
   the closest matching UI text to click or type into.
4. The result is saved to the knowledge base (`app_ui_map` /
   `programming_knowledge` tables) so repeated tasks in that app get
   faster and more reliable over time.

This is genuinely best-effort computer use, not certainty — OCR
misreads and UI layout changes will occasionally confuse it, same as
any screen-vision agent. It gets better the more you use a given app,
because it remembers what it learned.

## Setup

```bash
pip install -r requirements.txt --break-system-packages
```

Install [Ollama](https://ollama.ai) and pull at least one chat model:

```bash
ollama pull llama3.2
ollama pull phi3:3.8b
```

Install [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) and
make sure it's on your `PATH` — this is what powers screen reading.

Run:

```bash
python main.py
```

## Notes

- Everything runs 100% locally through Ollama — no API keys, no cloud.
- `config/settings.json` controls model choice, voice, and feature toggles.
- Home automation and firmware upload are entirely optional — JARVIS
  works as a plain desktop assistant without any hardware attached.
