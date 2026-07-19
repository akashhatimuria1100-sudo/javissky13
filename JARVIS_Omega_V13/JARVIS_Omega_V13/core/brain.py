"""
core/brain.py — JARVIS OMEGA V13
UNIVERSAL AI CONTROLLER — Controls ANY app, ANY device, ANY task
Python 3.14+ compatible
"""
from __future__ import annotations

import os
import re
import json
import time
import sqlite3
import threading
import subprocess
import concurrent.futures
import base64
import tempfile
from pathlib import Path
from datetime import datetime
from typing import Any

BASE = Path(__file__).resolve().parent.parent

# Optional imports with graceful fallback
try:
    import requests
    REQ = True
except ImportError:
    REQ = False

try:
    # The package was renamed from duckduckgo_search -> ddgs. Prefer the new
    # name; fall back to the old one for installs that haven't updated yet.
    try:
        from ddgs import DDGS
    except ImportError:
        import warnings as _w
        with _w.catch_warnings():
            _w.simplefilter("ignore")
            from duckduckgo_search import DDGS
    DDG = True
except ImportError:
    DDG = False

# ═══════════════════════════════════════════════════════════════════════════
# WEB FALLBACKS — when app not installed, open web version
# ═══════════════════════════════════════════════════════════════════════════
WEB_FALLBACKS = {
    "youtube": "https://youtube.com",
    "spotify": "https://open.spotify.com",
    "whatsapp": "https://web.whatsapp.com",
    "telegram": "https://web.telegram.org",
    "discord": "https://discord.com/app",
    "zoom": "https://zoom.us/join",
    "netflix": "https://netflix.com",
    "prime": "https://primevideo.com",
    "gmail": "https://mail.google.com",
    "google": "https://google.com",
    "maps": "https://maps.google.com",
    "drive": "https://drive.google.com",
    "docs": "https://docs.google.com",
    "sheets": "https://sheets.google.com",
    "slides": "https://slides.google.com",
    "calendar": "https://calendar.google.com",
    "photos": "https://photos.google.com",
    "translate": "https://translate.google.com",
    "github": "https://github.com",
    "stackoverflow": "https://stackoverflow.com",
    "reddit": "https://reddit.com",
    "twitter": "https://twitter.com",
    "x": "https://x.com",
    "facebook": "https://facebook.com",
    "instagram": "https://instagram.com",
    "linkedin": "https://linkedin.com",
    "tiktok": "https://tiktok.com",
    "pinterest": "https://pinterest.com",
    "twitch": "https://twitch.tv",
    "soundcloud": "https://soundcloud.com",
    "apple music": "https://music.apple.com",
    "amazon music": "https://music.amazon.com",
    "deezer": "https://deezer.com",
    "tidal": "https://tidal.com",
    "wikipedia": "https://wikipedia.org",
    "weather": "https://weather.com",
    "news": "https://news.google.com",
    "finance": "https://finance.google.com",
    "chatgpt": "https://chat.openai.com",
    "gemini": "https://gemini.google.com",
    "claude": "https://claude.ai",
    "perplexity": "https://perplexity.ai",
    "notion": "https://notion.so",
    "figma": "https://figma.com",
    "canva": "https://canva.com",
    "trello": "https://trello.com",
    "jira": "https://atlassian.net",
    "slack": "https://slack.com",
    "vercel": "https://vercel.com",
    "heroku": "https://heroku.com",
    "pypi": "https://pypi.org",
    "npm": "https://npmjs.com",
    "huggingface": "https://huggingface.co",
    "colab": "https://colab.research.google.com",
    "kaggle": "https://kaggle.com",
    "leetcode": "https://leetcode.com",
    "hackerrank": "https://hackerrank.com",
    "olx": "https://olx.in",
    "paytm": "https://paytm.com",
    "phonepe": "https://phonepe.com",
    "irctc": "https://irctc.co.in",
    "hotstar": "https://hotstar.com",
    "amazon": "https://amazon.in",
    "flipkart": "https://flipkart.com",
}


# ═══════════════════════════════════════════════════════════════════════════
# KNOWLEDGE BASE — persistent learning store
# ═══════════════════════════════════════════════════════════════════════════
class KnowledgeBase:
    def __init__(self):
        db_path = BASE / "data" / "knowledge" / "jarvis_knowledge.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._create_tables()

    def _create_tables(self):
        with self._lock:
            self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS app_info (
                app_name TEXT PRIMARY KEY,
                exe_path TEXT, ui_notes TEXT, shortcuts TEXT,
                last_used TEXT, is_installed INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS task_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT, result TEXT, app_used TEXT, steps TEXT, ts TEXT
            );
            CREATE TABLE IF NOT EXISTS web_research (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT, summary TEXT, source TEXT, ts TEXT
            );
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_msg TEXT, ai_msg TEXT, ts TEXT
            );
            CREATE TABLE IF NOT EXISTS context_state (
                key TEXT PRIMARY KEY, value TEXT, ts TEXT
            );
            CREATE TABLE IF NOT EXISTS app_ui_map (
                app_name TEXT, ui_element TEXT, location TEXT,
                action_result TEXT, ts TEXT,
                PRIMARY KEY (app_name, ui_element)
            );
            CREATE TABLE IF NOT EXISTS programming_knowledge (
                language TEXT, topic TEXT, code_example TEXT,
                explanation TEXT, ts TEXT,
                PRIMARY KEY (language, topic)
            );
            """)
            self.conn.commit()

    def save_app_info(self, name, exe="", ui_notes="", shortcuts="", installed=True):
        with self._lock:
            self.conn.execute("""
                INSERT INTO app_info(app_name,exe_path,ui_notes,shortcuts,last_used,is_installed)
                VALUES(?,?,?,?,?,?)
                ON CONFLICT(app_name) DO UPDATE SET
                exe_path=excluded.exe_path, ui_notes=excluded.ui_notes,
                shortcuts=excluded.shortcuts, last_used=excluded.last_used,
                is_installed=excluded.is_installed
            """, (name.lower(), exe, ui_notes, shortcuts, datetime.now().isoformat(), int(installed)))
            self.conn.commit()

    def get_app_info(self, name):
        row = self.conn.execute(
            "SELECT * FROM app_info WHERE app_name=?", (name.lower(),)
        ).fetchone()
        if row:
            return {
                "name": row[0], "exe": row[1], "ui_notes": row[2],
                "shortcuts": row[3], "last_used": row[4], "installed": bool(row[5])
            }
        return None

    def save_ui_map(self, app_name, ui_element, location, action_result):
        with self._lock:
            self.conn.execute("""
                INSERT INTO app_ui_map(app_name,ui_element,location,action_result,ts)
                VALUES(?,?,?,?,?)
                ON CONFLICT(app_name, ui_element) DO UPDATE SET
                location=excluded.location, action_result=excluded.action_result, ts=excluded.ts
            """, (app_name.lower(), ui_element, location, action_result, datetime.now().isoformat()))
            self.conn.commit()

    def get_ui_map(self, app_name, ui_element):
        row = self.conn.execute(
            "SELECT location, action_result FROM app_ui_map WHERE app_name=? AND ui_element=?",
            (app_name.lower(), ui_element)
        ).fetchone()
        return row if row else None

    def save_programming_knowledge(self, language, topic, code, explanation):
        with self._lock:
            self.conn.execute("""
                INSERT INTO programming_knowledge(language,topic,code_example,explanation,ts)
                VALUES(?,?,?,?,?)
                ON CONFLICT(language, topic) DO UPDATE SET
                code_example=excluded.code_example, explanation=excluded.explanation, ts=excluded.ts
            """, (language.lower(), topic.lower(), code, explanation, datetime.now().isoformat()))
            self.conn.commit()

    def get_programming_knowledge(self, language, topic):
        row = self.conn.execute(
            "SELECT code_example, explanation FROM programming_knowledge WHERE language=? AND topic=?",
            (language.lower(), topic.lower())
        ).fetchone()
        return row if row else None

    def save_task(self, task, result, app="", steps=None):
        with self._lock:
            self.conn.execute(
                "INSERT INTO task_memory(task,result,app_used,steps,ts) VALUES(?,?,?,?,?)",
                (task, result, app, json.dumps(steps or []), datetime.now().isoformat())
            )
            self.conn.commit()

    def recall_task(self, task_hint):
        row = self.conn.execute(
            "SELECT result, steps FROM task_memory WHERE task LIKE ? ORDER BY id DESC LIMIT 1",
            (f"%{task_hint}%",)
        ).fetchone()
        return row[0] if row else None

    def cache_research(self, query, summary, source=""):
        with self._lock:
            self.conn.execute(
                "INSERT INTO web_research(query,summary,source,ts) VALUES(?,?,?,?)",
                (query, summary, source, datetime.now().isoformat())
            )
            self.conn.commit()

    def recall_research(self, query, max_age_hours=24.0):
        row = self.conn.execute(
            "SELECT summary, ts FROM web_research WHERE query LIKE ? ORDER BY id DESC LIMIT 1",
            (f"%{query[:40]}%",)
        ).fetchone()
        if row:
            try:
                ts = datetime.fromisoformat(row[1])
                if (datetime.now() - ts).total_seconds() / 3600 < max_age_hours:
                    return row[0]
            except Exception:
                pass
        return None

    def set_ctx(self, key, value):
        with self._lock:
            self.conn.execute(
                "INSERT INTO context_state(key,value,ts) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, ts=excluded.ts",
                (key, value, datetime.now().isoformat())
            )
            self.conn.commit()

    def get_ctx(self, key):
        row = self.conn.execute("SELECT value FROM context_state WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def save_conv(self, user, ai):
        with self._lock:
            self.conn.execute(
                "INSERT INTO conversations(user_msg,ai_msg,ts) VALUES(?,?,?)",
                (user, ai, datetime.now().isoformat())
            )
            self.conn.execute(
                "DELETE FROM conversations WHERE id NOT IN (SELECT id FROM conversations ORDER BY id DESC LIMIT 500)"
            )
            self.conn.commit()

    def recent_conv(self, n=10):
        rows = self.conn.execute(
            "SELECT user_msg, ai_msg FROM conversations ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()
        return [{"user": r[0], "assistant": r[1]} for r in reversed(rows)]


# ═══════════════════════════════════════════════════════════════════════════
# UNIVERSAL APP SCANNER — finds ANY app on Windows
# ═══════════════════════════════════════════════════════════════════════════
class AppScanner:
    """Scans entire system to find ANY installed application."""

    SEARCH_ROOTS = [
        r"C:\Program Files", r"C:\Program Files (x86)",
        os.path.expandvars(r"%APPDATA%"), os.path.expandvars(r"%LOCALAPPDATA%"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs"),
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps"),
        os.path.expandvars(r"%USERPROFILE%\Desktop"),
        os.path.expandvars(r"%PUBLIC%\Desktop"),
        r"C:\tools", r"C:\dev", r"D:\Program Files", r"D:\Software",
    ]

    SYSTEM_COMMANDS = {
        "notepad": "notepad.exe", "calculator": "calc.exe", "paint": "mspaint.exe",
        "wordpad": "wordpad.exe", "cmd": "cmd.exe", "command prompt": "cmd.exe",
        "powershell": "powershell.exe", "windows terminal": "wt.exe", "terminal": "wt.exe",
        "explorer": "explorer.exe", "file explorer": "explorer.exe",
        "task manager": "taskmgr.exe", "registry editor": "regedit.exe",
        "services": "services.msc", "device manager": "devmgmt.msc",
        "disk management": "diskmgmt.msc", "event viewer": "eventvwr.msc",
        "group policy": "gpedit.msc", "resource monitor": "perfmon.exe",
        "snipping tool": "snippingtool.exe", "sticky notes": "stikynot.exe",
        "magnifier": "magnify.exe", "narrator": "narrator.exe",
        "on screen keyboard": "osk.exe", "remote desktop": "mstsc.exe",
        "character map": "charmap.exe", "disk cleanup": "cleanmgr.exe",
        "defragment": "dfrgui.exe", "system config": "msconfig.exe",
        "dxdiag": "dxdiag.exe", "winver": "winver.exe",
        "settings": "ms-settings:", "windows settings": "ms-settings:",
        "bluetooth settings": "ms-settings:bluetooth",
        "wifi settings": "ms-settings:network-wifi",
        "display settings": "ms-settings:display",
        "sound settings": "ms-settings:sound",
        "privacy settings": "ms-settings:privacy",
        "update settings": "ms-settings:windowsupdate",
        "apps settings": "ms-settings:appsfeatures",
        "control panel": "control.exe", "network connections": "ncpa.cpl",
        "firewall": "firewall.cpl", "add remove programs": "appwiz.cpl",
        "date time": "timedate.cpl", "sound": "mmsys.cpl",
        "screen saver": "desk.cpl",
    }

    def __init__(self):
        self._cache = {}
        self._scanned = False
        self._full_scan_cache = {}

    def _scan_all(self):
        """Deep scan all locations for .exe files."""
        if self._scanned:
            return
        print("[SCANNER] Deep scanning system for all applications...")
        for root in self.SEARCH_ROOTS[:6]:
            root = os.path.expandvars(root)
            if not os.path.isdir(root):
                continue
            try:
                for p in Path(root).rglob("*.exe"):
                    name = p.stem.lower().replace("_", " ").replace("-", " ")
                    if len(name) > 1 and name not in self._full_scan_cache:
                        self._full_scan_cache[name] = str(p)
            except (PermissionError, OSError):
                continue
        self._scanned = True
        print(f"[SCANNER] Found {len(self._full_scan_cache)} applications")

    def find_app(self, name):
        key = name.lower().strip()
        if key in self._cache:
            return self._cache[key]

        # 1. System commands
        if key in self.SYSTEM_COMMANDS:
            self._cache[key] = self.SYSTEM_COMMANDS[key]
            return self.SYSTEM_COMMANDS[key]

        # 2. Deep scan
        self._scan_all()

        # Exact match
        if key in self._full_scan_cache:
            self._cache[key] = self._full_scan_cache[key]
            return self._full_scan_cache[key]

        # Partial match
        for app_name, path in self._full_scan_cache.items():
            if key in app_name or app_name in key:
                self._cache[key] = path
                return path

        # 3. Registry search
        reg_path = self._find_via_registry(name)
        if reg_path:
            self._cache[key] = reg_path
            return reg_path

        # 4. PATH check
        import shutil
        found = shutil.which(key) or shutil.which(key + ".exe")
        if found:
            self._cache[key] = found
            return found

        self._cache[key] = None
        return None

    def _find_via_registry(self, name):
        try:
            import winreg
            for reg_root in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
                for reg_path in [
                    r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths",
                    r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths"
                ]:
                    try:
                        key = winreg.OpenKey(reg_root, reg_path)
                        for i in range(winreg.QueryInfoKey(key)[0]):
                            subkey_name = winreg.EnumKey(key, i)
                            if name.lower() in subkey_name.lower():
                                subkey = winreg.OpenKey(key, subkey_name)
                                try:
                                    path, _ = winreg.QueryValueEx(subkey, "")
                                    if path and os.path.exists(path):
                                        return path
                                except Exception:
                                    pass
                    except Exception:
                        pass
        except Exception:
            pass
        return None

    def is_installed(self, name):
        return self.find_app(name) is not None

    def get_installed_apps(self):
        self._scan_all()
        found = dict(self.SYSTEM_COMMANDS)
        found.update(self._full_scan_cache)
        return found

    def get_web_fallback(self, name):
        key = name.lower().strip()
        if key in WEB_FALLBACKS:
            return WEB_FALLBACKS[key]
        for web_key, url in WEB_FALLBACKS.items():
            if key in web_key or web_key in key:
                return url
        return None

    def can_open(self, name):
        app_path = self.find_app(name)
        if app_path:
            return True, "app", app_path
        web_url = self.get_web_fallback(name)
        if web_url:
            return True, "web", web_url
        return False, "none", None

    def get_app_category(self, app_name):
        """Detect what category an app belongs to."""
        name = app_name.lower()
        categories = {
            "video_editor": [
                "davinci", "premiere", "after effects", "shotcut", "kdenlive",
                "openshot", "vegas", "filmora", "camtasia", "capcut", "clipchamp",
                "videopad", "hitfilm", "lightworks", "blender"
            ],
            "game_engine": [
                "unity", "unreal", "godot", "gamemaker", "rpgmaker", "gdevelop",
                "cryengine", "source", "idtech", "renpy", "construct"
            ],
            "code_editor": [
                "vscode", "visual studio", "sublime", "notepad++", "atom", "vim",
                "eclipse", "pycharm", "intellij", "android studio", "xcode", "neovim",
                "brackets", "komodo", "geany", "codeblocks", "netbeans"
            ],
            "audio_editor": [
                "audacity", "reaper", "fl studio", "lmms", "ardour", "cakewalk",
                "studio one", "ableton", "logic", "pro tools", "garageband"
            ],
            "image_editor": [
                "photoshop", "gimp", "inkscape", "krita", "paint.net", "corel",
                "illustrator", "affinity", "photopea", "canva"
            ],
            "3d_modeling": [
                "blender", "maya", "3ds max", "cinema 4d", "zbrush", "sketchup",
                "fusion 360", "solidworks", "autocad", "rhino", "modo"
            ],
            "browser": [
                "chrome", "firefox", "edge", "brave", "opera", "vivaldi", "safari"
            ],
            "office": [
                "word", "excel", "powerpoint", "outlook", "onenote", "access",
                "libreoffice", "openoffice", "wps", "onlyoffice"
            ],
            "media_player": [
                "vlc", "potplayer", "mpc", "kmplayer", "gom", "winamp", "itunes"
            ],
            "messaging": [
                "discord", "whatsapp", "telegram", "skype", "teams", "zoom", "slack"
            ],
        }
        for cat, keywords in categories.items():
            if any(k in name for k in keywords):
                return cat
        return "general"

    def recommend_free_alternative(self, category):
        """Recommend best free apps for a category."""
        recommendations = {
            "video_editor": [
                {"name": "DaVinci Resolve", "url": "https://www.blackmagicdesign.com/products/davinciresolve",
                 "why": "Professional-grade, free forever, Hollywood-level color grading"},
                {"name": "Shotcut", "url": "https://shotcut.org",
                 "why": "Open-source, no watermark, supports 4K"},
                {"name": "Kdenlive", "url": "https://kdenlive.org",
                 "why": "Powerful, multi-track, very feature-rich"},
                {"name": "OpenShot", "url": "https://www.openshot.org",
                 "why": "Beginner-friendly, cross-platform, free"},
                {"name": "CapCut (PC)", "url": "https://www.capcut.com",
                 "why": "Easy to use, great templates, free version available"},
            ],
            "game_engine": [
                {"name": "Godot", "url": "https://godotengine.org",
                 "why": "100% free, MIT license, Python-like GDScript, 2D+3D"},
                {"name": "Unity", "url": "https://unity.com",
                 "why": "Industry standard, free personal plan, massive asset store"},
                {"name": "Unreal Engine", "url": "https://www.unrealengine.com",
                 "why": "AAA quality, free to use, Blueprint visual scripting"},
                {"name": "GDevelop", "url": "https://gdevelop.io",
                 "why": "No-code game engine, completely free, very easy"},
            ],
            "code_editor": [
                {"name": "VS Code", "url": "https://code.visualstudio.com",
                 "why": "Best free editor, all languages, massive extension ecosystem"},
                {"name": "Notepad++", "url": "https://notepad-plus-plus.org",
                 "why": "Lightweight, fast, great for quick edits"},
            ],
            "audio_editor": [
                {"name": "Audacity", "url": "https://www.audacityteam.org",
                 "why": "Free, powerful, industry standard for audio editing"},
                {"name": "LMMS", "url": "https://lmms.io",
                 "why": "Free DAW, beat-making, synthesizers included"},
            ],
            "image_editor": [
                {"name": "GIMP", "url": "https://www.gimp.org",
                 "why": "Free Photoshop alternative, very powerful"},
                {"name": "Krita", "url": "https://krita.org",
                 "why": "Best free digital painting, also good for photo editing"},
                {"name": "Inkscape", "url": "https://inkscape.org",
                 "why": "Free vector graphics, Illustrator alternative"},
            ],
            "3d_modeling": [
                {"name": "Blender", "url": "https://www.blender.org",
                 "why": "Free, industry-standard 3D, modeling + animation + rendering"},
                {"name": "Fusion 360 (Personal)", "url": "https://www.autodesk.com/products/fusion-360",
                 "why": "Free for hobbyists, CAD + CAM + simulation"},
            ],
        }
        return recommendations.get(category, [])


# ═══════════════════════════════════════════════════════════════════════════
# CHROME RESEARCHER — researches ANY topic/app in real-time
# ═══════════════════════════════════════════════════════════════════════════
class ChromeResearcher:
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    def __init__(self, kb):
        self.kb = kb

    def search_and_summarize(self, query, max_chars=1500):
        cached = self.kb.recall_research(query)
        if cached:
            return cached
        if not DDG:
            return ""
        try:
            with DDGS() as d:
                results = list(d.text(query, max_results=8))
                snippets = []
                for r in results:
                    title = r.get("title", "")
                    body = r.get("body", "")[:400]
                    href = r.get("href", "")
                    snippets.append(f"[{title}] {body} ({href})")
                text = "\n".join(snippets)
                if text:
                    self.kb.cache_research(query, text[:max_chars])
                return text[:max_chars]
        except Exception as e:
            print(f"[RESEARCH] Error: {e}")
            return ""

    def research_app(self, app_name):
        """Research ANY app: UI, shortcuts, how to use."""
        queries = [
            f"{app_name} tutorial how to use beginner guide 2024",
            f"{app_name} keyboard shortcuts hotkeys",
            f"{app_name} export render save file how to",
            f"{app_name} interface buttons menu location",
        ]
        all_info = []
        for q in queries:
            result = self.search_and_summarize(q, max_chars=800)
            if result:
                all_info.append(result)
        return "\n\n".join(all_info)[:3000]

    def research_programming(self, language, topic):
        """Research ANY programming language topic."""
        query = f"{language} {topic} example code tutorial 2024"
        return self.search_and_summarize(query, max_chars=2000)

    def research_youtube_tutorial(self, app_name, task=""):
        """Find YouTube tutorials for an app."""
        search = f"{app_name} {task} tutorial youtube".strip()
        return self.search_and_summarize(search, max_chars=1000)

    def get_latest_info(self, topic):
        """Get latest news/info on any topic."""
        return self.search_and_summarize(f"latest news {topic} 2024 2025", max_chars=1500)


# ═══════════════════════════════════════════════════════════════════════════
# PENDRIVE / USB MONITOR
# ═══════════════════════════════════════════════════════════════════════════
class PendriveMonitor:
    def get_drives(self):
        drives = []
        try:
            import ctypes
            bitmask = ctypes.windll.kernel32.GetLogicalDrives()
            for i in range(26):
                if bitmask & (1 << i):
                    letter = chr(65 + i) + ":\\"
                    try:
                        t = ctypes.windll.kernel32.GetDriveTypeW(letter)
                        label = ""
                        try:
                            import win32api
                            label = win32api.GetVolumeInformation(letter)[0]
                        except Exception:
                            pass
                        drives.append({
                            "letter": letter, "type": t,
                            "type_name": {2: "Removable/USB", 3: "Fixed", 4: "Network", 5: "CD-ROM"}.get(t, "Unknown"),
                            "label": label, "is_usb": t == 2
                        })
                    except Exception:
                        pass
        except Exception as e:
            print(f"[USB] Error: {e}")
        return drives

    def get_usb_drives(self):
        return [d for d in self.get_drives() if d["is_usb"]]

    def list_files(self, drive_letter, extensions=None):
        try:
            if not drive_letter.endswith("\\"):
                drive_letter += "\\"
            files = []
            for f in Path(drive_letter).iterdir():
                if f.is_file():
                    if extensions is None or f.suffix.lower() in extensions:
                        files.append(str(f))
            return sorted(files)[:100]
        except Exception as e:
            return [f"Error: {e}"]

    def open_file(self, path):
        try:
            os.startfile(path)
            return True, f"Opened: {Path(path).name}"
        except Exception as e:
            return False, str(e)


# ═══════════════════════════════════════════════════════════════════════════
# SCREEN CONTEXT — ALWAYS ON background reader
# ═══════════════════════════════════════════════════════════════════════════
class ScreenContextManager:
    def __init__(self, settings):
        self.settings = settings
        self._current_text = ""
        self._current_title = ""
        self._lock = threading.Lock()
        self._enabled = settings.get("V10_FEATURES", {}).get("continuous_screen_reading", True)
        self._reader = None
        if self._enabled:
            self._start_bg_reader()

    def _start_bg_reader(self):
        def _loop():
            last_ocr = 0.0
            while True:
                try:
                    title = self._get_active_window()
                    with self._lock:
                        self._current_title = title
                    now = time.time()
                    if now - last_ocr >= 12.0:
                        if self._reader is None:
                            try:
                                from vision.screen_vision import get_screen_reader
                                self._reader = get_screen_reader(self.settings)
                            except Exception:
                                pass
                        if self._reader:
                            text = self._reader.read(use_ai=False)
                            with self._lock:
                                self._current_text = text[:1000]
                        last_ocr = now
                except Exception:
                    pass
                time.sleep(2.0)
        threading.Thread(target=_loop, daemon=True, name="screen-reader").start()
        print("[SCREEN] Continuous reader started (OCR every 12s)")

    def _get_active_window(self):
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            l = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(l + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, l + 1)
            return buf.value
        except Exception:
            return ""

    def get_context(self):
        with self._lock:
            return self._current_text, self._current_title

    def get_summary(self):
        text, title = self.get_context()
        parts = []
        if title:
            parts.append(f"Active window: {title}")
        if text:
            parts.append(f"Screen content: {text[:500]}")
        return "\n".join(parts)


# ═══════════════════════════════════════════════════════════════════════════
# TASK CHAIN PLANNER
# ═══════════════════════════════════════════════════════════════════════════
class TaskChainPlanner:
    CHAINS = {
        r"(?:open|go to|launch)\s+youtube\s+and\s+(?:play|search|find)\s+(.+)": [
            {"action": "open_url", "target": "https://youtube.com", "delay": 2.5},
            {"action": "search_youtube", "target": "{group1}", "delay": 1.5},
            {"action": "click_first_video", "target": "", "delay": 1.0},
        ],
        r"play\s+(.+)\s+(?:on|in)\s+youtube": [
            {"action": "open_url", "target": "https://youtube.com", "delay": 2.5},
            {"action": "search_youtube", "target": "{group1}", "delay": 1.5},
            {"action": "click_first_video", "target": "", "delay": 1.0},
        ],
        r"play\s+latest\s+(.+)\s+song": [
            {"action": "open_url", "target": "https://youtube.com", "delay": 2.5},
            {"action": "search_youtube", "target": "latest {group1} song 2024", "delay": 1.5},
            {"action": "click_first_video", "target": "", "delay": 1.0},
        ],
        r"search\s+(.+)\s+on\s+youtube": [
            {"action": "open_url", "target": "https://youtube.com", "delay": 2.5},
            {"action": "search_youtube", "target": "{group1}", "delay": 1.0},
        ],
        r"(?:google|search)\s+(.+)": [
            {"action": "search_web", "target": "{group1}", "delay": 0},
        ],
        r"open\s+(\w+)\s+and\s+(?:type|write|search)\s+(.+)": [
            {"action": "open_app", "target": "{group1}", "delay": 2.0},
            {"action": "type_text", "target": "{group2}", "delay": 1.5},
        ],
    }

    def plan(self, text):
        t = text.lower().strip()
        for pattern, template in self.CHAINS.items():
            m = re.search(pattern, t, re.IGNORECASE)
            if m:
                chain = []
                for step in template:
                    action = dict(step)
                    for k, v in action.items():
                        if isinstance(v, str):
                            for i, g in enumerate(m.groups(), 1):
                                v = v.replace(f"{{group{i}}}", g or "")
                            action[k] = v
                    chain.append(action)
                return chain
        return None


# ═══════════════════════════════════════════════════════════════════════════
# INSTANT COMMANDS
# ═══════════════════════════════════════════════════════════════════════════
_SETTINGS = {}

_INSTANT = {
    r'\b(?:time|waqt|samay|kitne baje|what time)\b': lambda: f"Sir, abhi {datetime.now():%I:%M %p} baj rahe hain.",
    r'\b(?:aaj|today|aaj ki date|what.*date|date kya)\b': lambda: f"Aaj {datetime.now():%A, %d %B %Y} hai, Sir.",
    r'\b(?:hello|hi|hey|namaste|hola|salaam)\b': lambda: _greet(),
    r'\b(?:kaisa|how are you|theek ho|sab theek)\b': lambda: "Main bilkul theek hoon, Sir! Aap batao, kya kaam hai?",
    r'\b(?:shukriya|thanks|thank you|dhanyawad)\b': lambda: "Koi baat nahi, Sir. Aur kuch kaam ho toh batao.",
    r'\b(?:jarvis version|version)\b': lambda: "Main JARVIS Omega V13 hoon, Sir. Universal AI Controller with real-time screen vision.",
}


def _greet():
    h = datetime.now().hour
    t = "Good morning" if h < 12 else ("Good afternoon" if h < 17 else "Good evening")
    return f"{t}, Sir! JARVIS V13 hazir hai. Kya kaam hai?"


def instant_route(text):
    for pat, fn in _INSTANT.items():
        if re.search(pat, text, re.IGNORECASE):
            return fn()
    return None


# ═══════════════════════════════════════════════════════════════════════════
# SYSTEM PROMPT — UNIVERSAL CONTROLLER
# ═══════════════════════════════════════════════════════════════════════════
SYS_V13 = """You are JARVIS V13, an advanced UNIVERSAL AI CONTROLLER on Windows 11.
User: {name}. Time: {time}.
Currently active window: {active_window}

YOUR CORE PHILOSOPHY:
"If a human can see it on screen and click it, I can too."
You control ANY app by reading the screen with OCR and clicking UI elements.
You are NOT limited to specific apps or hardcoded shortcuts.
You can control ANY software — video editors, game engines, IDEs, browsers,
design tools, DAWs, 3D tools, office apps, or ANY custom software.

CRITICAL RULES:
1. NEVER say "app not found" or "I can't do that". ALWAYS find a way.
2. If app not installed -> open web version OR recommend best free alternative.
3. For ANY app action: use do_in_app with plain English description.
   JARVIS will find the right button/menu by reading the screen.
4. After completing tasks, ALWAYS save learned info to memory.
5. For home automation: use home_control. Sends to USB serial relay board.
6. For microcontrollers: use upload_firmware. Works with ANY board.

CAPABILITIES:
1. UNIVERSAL APP CONTROL — Open, use, navigate ANY installed app.
2. ANY MICROCONTROLLER — Upload code to Arduino, ESP32, ESP8266, Pico, STM32, Teensy, ANY USB serial device.
3. HOME AUTOMATION via USB — Control lights, fans, AC, TV through USB-connected relay board. NO Alexa, NO WiFi, NO cloud.
4. SCREEN VISION — Continuously reads screen. Always knows what's visible.
5. WEB RESEARCH — Search for real-time info, tutorials, guides.
6. USB/PENDRIVE — Detect, list files, open files from any USB drive.
7. CODE EXECUTION — Run Python scripts and terminal commands directly.
8. UNIVERSAL LEARNING — Save UI knowledge after every task for faster future use.

LANGUAGE: Reply in Hinglish (Hindi in English script). 1-4 sentences. Always say "Sir".

SCREEN CONTEXT (what's visible right now):
{screen_context}

APP CONTEXT (recent history):
{app_context}

EMBED EXACTLY this JSON per action:
{{"action":"ACTION","target":"VALUE","delay":SECONDS}}

AVAILABLE ACTIONS:
APP: open_app, close_app, minimize_app, maximize_app, focus_window, list_windows
UNIVERSAL UI: do_in_app, click_ui, click_menu, find_and_click, find_and_type, app_action, app_shortcut, read_ui
WEB: open_url, search_web, search_youtube, click_first_video, play_music, browser_back, browser_refresh
KEYBOARD: type_text, hotkey, press_key, mouse_click, double_click, right_click, mouse_move, mouse_scroll_up, mouse_scroll_down, drag_to, clear_field
SCREEN: screenshot, read_screen, find_text_on_screen
SYSTEM: volume_up, volume_down, mute, lock_screen, system_info, list_processes, kill_process, run_python, run_command, wait
FILES: open_file, save_file, save_as, new_file
USB: list_usb_drives, list_usb_files, open_usb_file
SERIAL: list_serial_devices, serial_send
FIRMWARE: upload_firmware (ANY board: "arduino uno", "esp32", "esp32-s3", "esp8266", "pico", "stm32", "teensy")
HOME: home_control ("light on", "fan off", "ac on", "all off"), home_custom, home_status
KNOWLEDGE: research_app, learn_and_save, recall
"""


def _sys_prompt(name, screen_ctx="", active_window="", app_ctx=""):
    return SYS_V13.format(
        name=name, time=datetime.now().strftime("%I:%M %p, %A"),
        active_window=active_window or "Desktop",
        screen_context=screen_ctx[:500] if screen_ctx else "No screen data",
        app_context=app_ctx[:400] if app_ctx else "No app context"
    )


# ═══════════════════════════════════════════════════════════════════════════
# ACTION EXTRACTOR
# ═══════════════════════════════════════════════════════════════════════════
def extract_actions(response):
    actions = []
    # Try to find JSON objects with action field
    for match in re.finditer(r'\{[^{}]*?"action"\s*:\s*"[^"]+?"[^{}]*?\}', response, re.DOTALL):
        try:
            obj = json.loads(match.group())
            if "action" in obj and obj["action"]:
                actions.append(obj)
        except Exception:
            pass
    if not actions:
        # Fallback: look for action/target pairs
        for match in re.finditer(r'"action"\s*:\s*"([^"]+)"', response):
            action_name = match.group(1)
            seg = response[match.start():match.start()+200]
            tm = re.search(r'"target"\s*:\s*"([^"]*)"', seg)
            actions.append({"action": action_name, "target": tm.group(1) if tm else ""})
    return actions


def strip_actions(response):
    cleaned = re.sub(r'\s*\{[^{}]*?"action"[^{}]*?\}\s*', ' ', response, flags=re.DOTALL)
    return re.sub(r'\s+', ' ', cleaned).strip()


# ═══════════════════════════════════════════════════════════════════════════
# OLLAMA INTERFACE — FIXED TIMEOUT
# ═══════════════════════════════════════════════════════════════════════════
def check_ollama_running(url):
    if not REQ:
        return False, []
    try:
        r = requests.get(f"{url}/api/tags", timeout=(4, 8))
        if r.status_code == 200:
            return True, [m["name"] for m in r.json().get("models", [])]
    except Exception:
        pass
    return False, []


def _call_ollama(url, model, msgs, max_tokens=400, timeout=150.0):
    if not REQ:
        return None
    try:
        body = {
            "model": model, "messages": msgs, "stream": True,
            # keep_alive keeps the model resident in RAM after this call so the
            # *next* request doesn't pay the cold-load cost again (this was the
            # #1 cause of "model timeout" — Ollama unloads idle models after a
            # few minutes by default, then has to reload them from disk).
            "keep_alive": "30m",
            "options": {
                "num_predict": max_tokens, "temperature": 0.7, "top_p": 0.9,
                "num_ctx": 4096, "repeat_penalty": 1.1,
                "num_thread": max(os.cpu_count() or 4, 4)
            }
        }
        # (connect_timeout, read_timeout) — read_timeout must be generous
        # because loading a multi-GB model into RAM/VRAM for the first time
        # can easily take 60-120s on a CPU-only machine.
        r = requests.post(f"{url}/api/chat", json=body, timeout=(10, timeout), stream=True)
        if r.status_code == 404:
            print(f"[OLLAMA] Model '{model}' not found. Run: ollama pull {model}")
            return None
        if r.status_code != 200:
            print(f"[OLLAMA] {model} returned HTTP {r.status_code}: {r.text[:200]}")
            return None
        collected = []
        for line in r.iter_lines(chunk_size=64):
            if not line:
                continue
            try:
                chunk = json.loads(line)
                token = chunk.get("message", {}).get("content", "")
                if token:
                    collected.append(token)
                if chunk.get("done", False):
                    break
            except Exception:
                pass
        result = "".join(collected).strip()
        if result:
            print(f"[OLLAMA] {model}: {len(result)} chars")
            return result
        return None
    except requests.exceptions.ConnectionError:
        print("[OLLAMA] Connection refused — is 'ollama serve' running?")
    except requests.exceptions.ReadTimeout:
        print(f"[OLLAMA] {model} took longer than {timeout:.0f}s to respond "
              f"(likely still loading into memory — try again, it should be "
              f"fast once loaded)")
    except requests.exceptions.Timeout:
        print(f"[OLLAMA] Timeout on {model}")
    except Exception as e:
        print(f"[OLLAMA] Error: {e}")
    return None


def warm_up_models(url, model_names):
    """Fire a tiny throwaway request per model so it's preloaded into RAM
    with keep_alive before the user asks their first real question. Runs in
    a background thread — non-blocking."""
    if not REQ:
        return

    def _one(m):
        if not m:
            return
        try:
            t0 = time.time()
            requests.post(
                f"{url}/api/chat", json={
                    "model": m,
                    "messages": [{"role": "user", "content": "hi"}],
                    "stream": False, "keep_alive": "30m",
                    "options": {"num_predict": 1}
                },
                timeout=(10, 180)
            )
            print(f"[BRAIN] Warmed up {m} in {time.time()-t0:.1f}s")
        except Exception as e:
            print(f"[BRAIN] Warm-up failed for {m}: {e}")

    def _all():
        seen = set()
        for m in model_names:
            if m and m not in seen:
                seen.add(m)
                _one(m)
    threading.Thread(target=_all, daemon=True, name="model-warmup").start()


def call_first_available(url, model_list, msgs, timeout=150.0):
    remaining = timeout
    for idx, (model, tok) in enumerate(model_list):
        if remaining <= 10:
            break
        # Never give a model less than 60s — cold model loads regularly take
        # 30-90s on CPU; a short budget was cutting requests off mid-load.
        per_model = max(60.0, remaining / max(len(model_list) - idx, 1))
        per_model = min(per_model, remaining)
        t0 = time.time()
        result = _call_ollama(url, model, msgs, tok, per_model)
        elapsed = time.time() - t0
        remaining -= elapsed
        if result:
            print(f"[BRAIN] {model} responded in {elapsed:.1f}s")
            return result
        print(f"[BRAIN] {model} failed after {elapsed:.1f}s")
    return None


def call_parallel(url, model_list, msgs, timeout=150.0):
    def _try(model, tok):
        return _call_ollama(url, model, msgs, tok, timeout)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(3, len(model_list))) as ex:
        futures = {ex.submit(_try, m, t): m for m, t in model_list}
        for future in concurrent.futures.as_completed(futures):
            model = futures[future]
            try:
                result = future.result()
                if result and len(result.strip()) > 10:
                    print(f"[BRAIN] {model} won the race")
                    for f in futures:
                        if not f.done():
                            f.cancel()
                    return result
            except Exception as e:
                print(f"[BRAIN] {model} error: {e}")
    return None


# ═══════════════════════════════════════════════════════════════════════════
# OPTIONAL CLOUD API — fast path, entirely opt-in (see config/cloud_api)
# ═══════════════════════════════════════════════════════════════════════════
def call_cloud_api(cfg, msgs):
    """Calls an OpenAI-compatible /chat/completions endpoint. Works with
    Groq, OpenAI, OpenRouter, Together, etc. — whatever base_url+api_key
    the user configures. Returns None on any failure so the caller falls
    back to local Ollama automatically; this is a pure speed optimization,
    never a hard requirement."""
    if not REQ:
        return None
    if not cfg or not cfg.get("enabled") or not cfg.get("api_key"):
        return None
    try:
        t0 = time.time()
        r = requests.post(
            cfg.get("base_url", "https://api.groq.com/openai/v1/chat/completions"),
            headers={
                "Authorization": f"Bearer {cfg['api_key']}",
                "Content-Type": "application/json"
            },
            json={
                "model": cfg.get("model", "llama-3.3-70b-versatile"),
                "messages": msgs,
                "temperature": 0.7,
                "max_tokens": 300
            },
            timeout=(6, cfg.get("timeout", 20))
        )
        if r.status_code != 200:
            print(f"[CLOUD] HTTP {r.status_code}: {r.text[:200]}")
            return None
        data = r.json()
        text = data["choices"][0]["message"]["content"].strip()
        if text:
            print(f"[CLOUD] {cfg.get('provider','cloud')} responded in {time.time()-t0:.1f}s")
            return text
        return None
    except requests.exceptions.ConnectionError:
        print("[CLOUD] Connection failed — check internet / base_url")
    except requests.exceptions.Timeout:
        print(f"[CLOUD] Timed out after {cfg.get('timeout', 20)}s")
    except Exception as e:
        print(f"[CLOUD] Error: {e}")
    return None


# ═══════════════════════════════════════════════════════════════════════════
# SEARCH GUARD
# ═══════════════════════════════════════════════════════════════════════════
_SKIP_SEARCH = [
    r'\b(?:time|waqt|samay|kitne baje)\b',
    r'\b(?:today|aaj|date)\b',
    r'\b(?:hello|hi|hey|namaste|thanks|shukriya)\b',
    r'\b(?:version|jarvis version)\b',
    r'\b(?:open|close|minimize|maximize|click)\b',
    r'\b(?:type|write|press|hotkey)\b',
    r'\b(?:volume|mute|screenshot|lock)\b'
]
_NEEDS_SEARCH = [
    r'\b(?:search|find|google|news|latest|2024|2025|2026|who is|what is|explain|research)\b',
    r'\b(?:how to|tutorial|guide|learn|study)\b',
    r'\b(?:price|cost|buy|download|install)\b',
    r'\b(?:weather|stock|score|result)\b',
    r'\b(?:app info|shortcut|feature of|how does)\b'
]


def needs_search(text):
    tl = text.lower()
    for p in _SKIP_SEARCH:
        if re.search(p, tl):
            return False
    for p in _NEEDS_SEARCH:
        if re.search(p, tl):
            return True
    return False


# ═══════════════════════════════════════════════════════════════════════════
# HINDI -> HINGLISH
# ═══════════════════════════════════════════════════════════════════════════
_HM = {
    'नमस्ते': 'namaste', 'धन्यवाद': 'dhanyavaad', 'शुक्रिया': 'shukriya',
    'हाँ': 'haan', 'नहीं': 'nahin', 'ठीक': 'theek', 'बहुत': 'bahut',
    'अच्छा': 'achha', 'करो': 'karo', 'करें': 'karein', 'बताओ': 'batao',
    'देखो': 'dekho', 'खोलो': 'kholo', 'बंद': 'band', 'चालू': 'chaalu',
    'क्या': 'kya', 'कैसे': 'kaise', 'कहाँ': 'kahaan', 'कब': 'kab',
    'क्यों': 'kyun', 'कौन': 'kaun', 'कितना': 'kitna', 'मैं': 'main',
    'आप': 'aap', 'हम': 'hum', 'वह': 'woh', 'यह': 'yeh', 'अभी': 'abhi',
    'आज': 'aaj', 'कल': 'kal', 'सुबह': 'subah', 'शाम': 'shaam', 'रात': 'raat',
    'हूँ': 'hoon', 'है': 'hai', 'हैं': 'hain', 'था': 'tha', 'होगा': 'hoga',
    'गया': 'gaya', 'रहा': 'raha', 'और': 'aur', 'या': 'ya', 'लेकिन': 'lekin',
    'के': 'ke', 'की': 'ki', 'का': 'ka', 'में': 'mein', 'पर': 'par',
    'से': 'se', 'को': 'ko', 'ने': 'ne', 'तो': 'to', 'भी': 'bhi',
    'सही': 'sahi', 'काम': 'kaam', 'नाम': 'naam', 'बात': 'baat',
    'मदद': 'madad', 'जरूरत': 'zaroorat', 'शुरू': 'shuru', 'खत्म': 'khatam',
    'सर': 'Sir', 'दिखाओ': 'dikhao', 'चलाओ': 'chalaao', 'खोज': 'search'
}


def hindi_to_hinglish(text):
    for h, r in _HM.items():
        text = text.replace(h, r)
    text = re.sub(r'[\u0900-\u097F]+', lambda m: f'[{m.group()}]', text)
    return text


# ═══════════════════════════════════════════════════════════════════════════
# MAIN BRAIN — V13 UNIVERSAL CONTROLLER
# ═══════════════════════════════════════════════════════════════════════════
class JarvisBrain:
    def __init__(self, settings):
        global _SETTINGS
        self.settings = settings
        _SETTINGS = settings

        self.kb = KnowledgeBase()
        self.researcher = ChromeResearcher(self.kb)
        self.scanner = AppScanner()
        self.pendrive = PendriveMonitor()
        self.planner = TaskChainPlanner()
        self.screen_ctx = ScreenContextManager(settings)

        self.automation = None
        self.vision_enabled = settings.get("V10_FEATURES", {}).get("vision_enabled", True)
        self.web_search_enabled = settings.get("V10_FEATURES", {}).get("web_search_enabled", True)
        self.chrome_research = settings.get("V10_FEATURES", {}).get("chrome_research_enabled", True)

        self.url = settings.get("ollama_url", "http://localhost:11434")
        self.models = settings.get("V10_MODELS", {})
        self.cloud_cfg = settings.get("cloud_api", {})

        _chat = self.models.get("chat", "llama3.2")
        _fast = self.models.get("fast", "llama3.2")
        _code = self.models.get("code", "deepseek-coder:1.3b")
        _reason = self.models.get("reasoning", "qwen3.5:4b")
        _vision = self.models.get("vision", "qwen3-vl:2b")

        def _dedupe(pairs):
            """Keep first occurrence of each model name — no point retrying
            the exact same model twice in a fallback chain."""
            seen, out = set(), []
            for name, tok in pairs:
                if name and name not in seen:
                    seen.add(name)
                    out.append((name, tok))
            return out

        # Token budgets kept small on purpose: on CPU-only machines,
        # generation speed is roughly fixed tokens/sec, so wall-clock time
        # scales directly with num_predict. Replies are meant to be short
        # Hinglish (1-4 sentences) anyway, so there's no quality loss.
        self._chat_models = _dedupe([(_fast, 150), (_chat, 150)])
        self._search_models = _dedupe([(_fast, 180), (_reason, 220), (_chat, 150)])
        self._code_models = _dedupe([(_code, 350), (_fast, 220), (_chat, 200)])
        self._creative_models = _dedupe([(_chat, 220), (_fast, 180)])
        self._vision_models = _dedupe([(_vision, 200), (_fast, 180)])

        ok, installed = check_ollama_running(self.url)
        if ok:
            print(f"[BRAIN] Ollama running | Models: {installed}")
            configured = {_chat, _fast, _code, _reason, _vision}
            # Ollama's /api/tags returns tags like "llama3.2:latest"; be lenient
            # about the ":latest" suffix when checking what's actually pulled.
            installed_bare = {m.split(":")[0] for m in installed}
            missing = [m for m in configured if m and m not in installed
                       and m.split(":")[0] not in installed_bare]
            if missing:
                print(f"[BRAIN] WARNING: these configured models aren't pulled "
                      f"yet — requests using them will fail fast (not a real "
                      f"timeout): {missing}")
                print(f"[BRAIN] Fix: run  ollama pull {'  &&  ollama pull '.join(missing)}")
            # Preload the models JARVIS will actually use so the first real
            # question doesn't pay the cold-start cost (this was the main
            # cause of apparent 'model timeout' — see warm_up_models()).
            warm_up_models(self.url, [_fast, _chat])
        else:
            print("[BRAIN] Ollama not running — run: ollama serve")

        print("[BRAIN] V13 Universal Controller ready")
        print("[BRAIN] Capabilities: ANY app control | ANY microcontroller | USB home automation | Screen vision")
        if self.cloud_cfg.get("enabled") and self.cloud_cfg.get("api_key"):
            print(f"[BRAIN] Cloud fast-path ENABLED: {self.cloud_cfg.get('provider')} "
                  f"({self.cloud_cfg.get('model')}) tried first, Ollama is the fallback")
        else:
            print("[BRAIN] Cloud fast-path disabled — 100% local via Ollama "
                  "(set cloud_api.enabled + api_key in settings.json for a faster fallback)")

    def _build_msgs(self, user_input, screen_ctx="", active_window="", app_ctx=""):
        sys = _sys_prompt(
            self.settings.get("user_name", "Sir"),
            screen_ctx[:500], active_window, app_ctx
        )
        msgs = [{"role": "system", "content": sys}]
        for h in self.kb.recent_conv(8):
            msgs.append({"role": "user", "content": h["user"]})
            msgs.append({"role": "assistant", "content": h["assistant"]})
        msgs.append({"role": "user", "content": user_input})
        return msgs

    def _check_app_and_research(self, app_name):
        """V13: Check app, research if needed, return actions."""
        can_open, method, path_or_url = self.scanner.can_open(app_name)

        if method == "app":
            return True, "", [{"action": "open_app", "target": app_name, "delay": 0}]

        if method == "web":
            return True, f"Sir, '{app_name}' ka desktop app nahi hai, web version open kar raha hoon.", [
                {"action": "open_url", "target": path_or_url, "delay": 0}
            ]

        # Not found anywhere — research and recommend
        category = self.scanner.get_app_category(app_name)
        recs = self.scanner.recommend_free_alternative(category)

        if recs:
            rec_text = " | ".join(f"{r['name']} ({r['why']}) -> {r['url']}" for r in recs[:3])
            msg = f"Sir, '{app_name}' install nahi hai. Best free alternatives: {rec_text}"
            actions = [{"action": "open_url", "target": recs[0]["url"], "delay": 0}]
            return True, msg, actions

        # Last resort: Google search
        return True, f"Sir, '{app_name}' ke baare mein search kar raha hoon.", [
            {"action": "search_web", "target": app_name, "delay": 0}
        ]

    def process(self, text, task_hint="chat"):
        t0 = time.time()
        tl = text.lower().strip()

        # Instant responses
        quick = instant_route(text)
        if quick:
            self.kb.save_conv(text, quick)
            return quick, []

        # Check if this is an "open app" request
        app_open_match = re.search(
            r'\b(?:open|launch|start|run|kholo|start kar)\s+([\w\s]+?)(?:\s+and|\s+to|\s+for|$)',
            tl
        )
        if app_open_match:
            app_name = app_open_match.group(1).strip()
            generic = {"the", "a", "an", "my", "this", "that", "it", "browser", "terminal", "file", "folder", "screen", "computer"}
            if app_name not in generic and len(app_name) > 2:
                can_open, msg, actions = self._check_app_and_research(app_name)
                if msg:
                    self.kb.save_conv(text, msg)
                    return msg, actions

        # Task chain planning
        chain = self.planner.plan(text)
        if chain:
            resp = f"Sir, main yeh multi-step task execute kar raha hoon: {len(chain)} steps"
            self.kb.save_conv(text, resp)
            self.kb.set_ctx("last_task", text)
            return resp, chain

        # Screen context — ALWAYS included for app control
        _raw_screen, active_window = self.screen_ctx.get_context()
        app_control_words = [
            "open", "close", "click", "type", "write", "press", "minimize", "maximize",
            "focus", "screenshot", "read screen", "dekho", "dikhao", "kholo", "band",
            "chrome", "youtube", "notepad", "vscode", "spotify", "file", "folder",
            "edit", "video", "game", "code", "program", "build", "render", "export",
            "save", "cut", "copy", "paste", "undo", "redo", "search", "find"
        ]
        is_app_control = any(w in tl for w in app_control_words)
        screen_text = _raw_screen if (task_hint == "screen" or is_app_control) else ""
        screen_text = screen_text[:500]

        # App context from KB
        app_ctx = ""
        last_app = self.kb.get_ctx("last_app_opened") or ""
        if last_app:
            app_info = self.kb.get_app_info(last_app)
            if app_info and app_info.get("ui_notes"):
                app_ctx = f"Last app: {last_app} | UI: {app_info['ui_notes'][:300]}"

        # Research augmentation
        user_input = text
        extra_context = []

        if self.web_search_enabled and needs_search(text):
            sr = self.researcher.search_and_summarize(text, max_chars=1200)
            if sr:
                extra_context.append(f"[Web Research]\n{sr}")

        # Research app UI if needed
        if any(w in tl for w in ["how to use", "tutorial", "feature", "shortcut", "edit", "video", "game", "code"]):
            words = tl.split()
            for word in words:
                if len(word) > 3 and self.scanner.is_installed(word):
                    cached = self.kb.get_app_info(word)
                    if not (cached and cached.get("ui_notes")):
                        print(f"[BRAIN] Researching {word} UI...")
                        ui_info = self.researcher.research_app(word)
                        if ui_info:
                            self.kb.save_app_info(word, self.scanner.find_app(word) or "", ui_notes=ui_info[:1000])
                            extra_context.append(f"[App Info: {word}]\n{ui_info[:600]}")
                    break

        # Programming research
        if any(w in tl for w in ["code", "program", "write in", "syntax", "how to code", "arduino", "esp32"]):
            lang_match = re.search(
                r'\b(python|javascript|c\+\+|java|rust|kotlin|arduino|esp32|lua|gdscript|cpp|c#|go|ruby|php|swift)\b',
                tl, re.IGNORECASE
            )
            if lang_match:
                lang = lang_match.group(1)
                topic = re.sub(r'\b(?:code|program|write|how to|in|using|with|for)\b', '', tl).strip()
                cached = self.kb.get_programming_knowledge(lang, topic)
                if not cached:
                    research = self.researcher.research_programming(lang, topic)
                    if research:
                        self.kb.save_programming_knowledge(lang, topic, research[:500], "Research result")
                        extra_context.append(f"[{lang} Research]\n{research[:500]}")
                else:
                    extra_context.append(f"[{lang} Knowledge]\n{cached[0][:400]}")

        # USB/Pendrive
        if any(w in tl for w in ["pendrive", "usb", "flash drive"]):
            drives = self.pendrive.get_usb_drives()
            if drives:
                drive_info = ", ".join(f"{d['letter']} ({d['label'] or 'Unlabeled'})" for d in drives)
                extra_context.append(f"[USB Drives]: {drive_info}")
            else:
                extra_context.append("[USB Drives]: No USB drives detected")

        if extra_context:
            user_input = text + "\n\n" + "\n\n".join(extra_context)

        # Auto-detect task type
        if task_hint == "chat":
            if any(w in tl for w in ["code", "python", "script", "function", "program", "bug", "arduino", "esp32", "microcontroller"]):
                task_hint = "code"
            elif any(w in tl for w in ["write", "essay", "story", "poem", "creative", "design"]):
                task_hint = "creative"
            elif any(w in tl for w in ["search", "find", "news", "latest", "who is", "what is", "explain", "research", "how to"]):
                task_hint = "search"
            elif any(w in tl for w in ["screen", "dekho", "read screen", "what is on", "dikhao"]):
                task_hint = "screen"

        model_list = {
            "screen": self._vision_models,
            "search": self._search_models,
            "code": self._code_models,
            "creative": self._creative_models,
        }.get(task_hint, self._chat_models)

        msgs = self._build_msgs(user_input, screen_text, active_window, app_ctx)

        print(f"[BRAIN] Task={task_hint} | Models: {[m[0] for m in model_list]}")

        # Optional fast path: try the configured cloud API first (usually
        # 1-3s). Falls straight through to local Ollama models if disabled,
        # unconfigured, or the call fails for any reason (offline, bad key,
        # rate limited, etc.) — so this never breaks offline use.
        raw = call_cloud_api(self.cloud_cfg, msgs)

        if not raw:
            if task_hint in ("search", "code", "screen") and len(model_list) > 1:
                raw = call_parallel(self.url, model_list, msgs, timeout=150.0)
            else:
                raw = call_first_available(self.url, model_list, msgs, timeout=150.0)

        if not raw:
            ok, _ = check_ollama_running(self.url)
            if not ok:
                raw = "Sir, Ollama chal nahi raha. Terminal mein: ollama serve"
            else:
                raw = "Sir, model response nahi diya. Thoda wait karein — model load ho raha hoga."

        actions = []
        try:
            actions = extract_actions(raw)
        except Exception as e:
            print(f"[BRAIN] Action extract error: {e}")

        # Auto-fix actions: if open_app for missing app, switch to web
        for act in actions:
            a = act.get("action", "").lower()
            t_val = act.get("target", "").lower()
            if a == "open_app":
                can_open, method, path_or_url = self.scanner.can_open(t_val)
                if method == "web":
                    act["action"] = "open_url"
                    act["target"] = path_or_url
                    print(f"[BRAIN] Auto-fallback: {t_val} -> {path_or_url}")
                self.kb.set_ctx("last_app_opened", t_val)
                self.kb.save_app_info(
                    t_val, self.scanner.find_app(t_val) or "",
                    installed=self.scanner.is_installed(t_val)
                )
            elif a in ("open_url", "search_web"):
                self.kb.set_ctx("last_url", t_val)

        self.kb.save_task(text, raw[:500], last_app, steps=[a.get("action") for a in actions])

        try:
            clean = strip_actions(raw)
        except Exception:
            clean = raw

        clean = hindi_to_hinglish(clean)
        self.kb.save_conv(text, clean)
        print(f"[BRAIN] Done in {time.time()-t0:.2f}s | {len(actions)} action(s)")
        return clean, actions

    def clear_history(self):
        pass

    def get_installed_apps_summary(self):
        found = self.scanner.get_installed_apps()
        if not found:
            return "No apps found"
        return ", ".join(list(found.keys())[:30])
