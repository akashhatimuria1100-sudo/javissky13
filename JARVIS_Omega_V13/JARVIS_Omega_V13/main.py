"""
main.py — JARVIS OMEGA V13
100% FREE — No API Keys — Multi-Model Ollama Architecture
Python 3.14.5 | Windows 11

V13 — UNIVERSAL AI CONTROLLER:
  - Controls ANY installed app via screen OCR + click (not hardcoded per-app)
  - Deep-scans the whole system to find any .exe, falls back to web version,
    and recommends the best free alternative if nothing is installed
  - Controls ANY microcontroller (Arduino, ESP32, ESP8266, Pico, STM32, Teensy...)
  - Home automation via a USB serial relay board — no Alexa, no cloud, no WiFi
  - Continuous background screen reading (OCR) — JARVIS always knows what's on screen
  - Chrome/DuckDuckGo research for app tutorials, shortcuts and programming topics,
    cached into a local SQLite knowledge base so it gets faster over time
  - ESC hides the full GUI and shows only the 52px floating ball;
    click the ball OR press ESC again (while it has focus) to restore the GUI
  - SPACE toggles listening ON/OFF; ball glows ORANGE=listening, GREEN=working, BLUE=done
  - Parallel model racing — fastest Ollama model to respond wins
  - AI always replies (even a graceful fallback message) on error
"""
from __future__ import annotations
import sys
import os
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))


def _load_settings() -> dict:
    path = BASE / "config" / "settings.json"
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print("[MAIN] settings.json not found, using defaults")
        s = {}
    except json.JSONDecodeError as e:
        print(f"[MAIN] settings.json parse error: {e}")
        s = {}

    s.setdefault("user_name", "Sir")
    s.setdefault("ai_name", "JARVIS")
    s.setdefault("tts_voice", "en-IN-PrabhatNeural")
    s.setdefault("tts_edge_rate", "+5%")
    s.setdefault("tts_edge_pitch", "+0Hz")
    s.setdefault("tts_rate", 185)
    s.setdefault("hinglish_display_mode", True)
    s.setdefault("hinglish_speak_mode", True)
    s.setdefault("hindi_speak_mode", False)
    s.setdefault("stt_language", "hi-en")
    s.setdefault("stt_fallback_langs", ["hi-IN", "en-IN", "en-US"])
    s.setdefault("whisper_model", "base")
    s.setdefault("offline_mode", True)
    s.setdefault("ollama_url", "http://localhost:11434")

    s.setdefault("V10_MODELS", {})
    s["V10_MODELS"].setdefault("chat",      "llama3.2")
    s["V10_MODELS"].setdefault("vision",    "qwen3-vl:2b")
    s["V10_MODELS"].setdefault("code",      "deepseek-coder:1.3b")
    s["V10_MODELS"].setdefault("reasoning", "qwen3.5:4b")
    s["V10_MODELS"].setdefault("fast",      "llama3.2")
    s["V10_MODELS"].setdefault("creative",  "llama3.2")

    s.setdefault("cloud_api", {})
    s["cloud_api"].setdefault("enabled", False)
    s["cloud_api"].setdefault("provider", "groq")
    s["cloud_api"].setdefault("base_url", "https://api.groq.com/openai/v1/chat/completions")
    s["cloud_api"].setdefault("api_key", "")
    s["cloud_api"].setdefault("model", "llama-3.3-70b-versatile")
    s["cloud_api"].setdefault("timeout", 20)

    s.setdefault("V10_FEATURES", {})
    s["V10_FEATURES"].setdefault("computer_control_enabled", True)
    s["V10_FEATURES"].setdefault("vision_enabled",           True)
    s["V10_FEATURES"].setdefault("learning_enabled",         True)
    s["V10_FEATURES"].setdefault("web_search_enabled",       True)
    s["V10_FEATURES"].setdefault("chrome_research_enabled",  True)
    s["V10_FEATURES"].setdefault("esc_orb_mode",             False)
    s["V10_FEATURES"].setdefault("esc_orb_size",             52)
    s["V10_FEATURES"].setdefault("continuous_screen_reading", True)
    s["V10_FEATURES"].setdefault("auto_learn_ui",             True)

    return s


os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")


def main():
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt

    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS OMEGA V13")
    app.setQuitOnLastWindowClosed(False)

    settings = _load_settings()

    print("[MAIN] 🚀 JARVIS OMEGA V13 Starting...")
    print("[MAIN] 💰 100% FREE — No API Keys Required")
    print(f"[MAIN] 🧠 Ollama @ {settings['ollama_url']}")
    print(f"[MAIN] 📦 Models: {settings['V10_MODELS']}")
    print("[MAIN] 🆕 V13: Universal app control | Screen vision | USB home automation | ESC=ball, SPACE=listen")

    from gui.main_window import JarvisOmegaWindow
    win = JarvisOmegaWindow(settings)
    win.show()

    print("[MAIN] ✅ JARVIS OMEGA V13 Ready")
    print("[MAIN]   SPACE = Toggle Listen | ESC = Ball mode | Ctrl+J = Chat")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
