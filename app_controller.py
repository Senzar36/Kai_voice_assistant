"""
KAI App Controller
Opens/closes apps, types text, takes screenshots.
Smart fuzzy matching + platform-aware launching.
"""

import os, subprocess, platform, time, shutil
import config

PLATFORM = platform.system()

# ── Comprehensive app name → command map ────────────────────────────────────
# Keys are lowercase spoken names. Values are commands or (mac, linux, win) tuples.

_APP_MAP = {
    # ── Browsers ──
    "chrome":         ("open -a 'Google Chrome'",    "google-chrome || chromium-browser || chromium", "chrome"),
    "google chrome":  ("open -a 'Google Chrome'",    "google-chrome || chromium-browser || chromium", "chrome"),
    "firefox":        ("open -a Firefox",             "firefox",          "firefox"),
    "safari":         ("open -a Safari",              "safari",           "safari"),
    "brave":          ("open -a Brave",               "brave-browser",    "brave"),
    "edge":           ("open -a 'Microsoft Edge'",    "microsoft-edge",   "msedge"),
    "opera":          ("open -a Opera",               "opera",            "opera"),
    "browser":        ("open -a 'Google Chrome'",    "xdg-open https://",  "chrome"),

    # ── Music / Media ──
    "spotify":        ("open -a Spotify",             "spotify || flatpak run com.spotify.Client", "spotify"),
    "music":          ("open -a Music",               "rhythmbox || audacious || spotify", "wmplayer"),
    "vlc":            ("open -a VLC",                 "vlc",              "vlc"),
    "youtube":        ("open https://youtube.com",    "xdg-open https://youtube.com", "start https://youtube.com"),
    "soundcloud":     ("open https://soundcloud.com", "xdg-open https://soundcloud.com", "start https://soundcloud.com"),

    # ── Productivity ──
    "vscode":         ("open -a 'Visual Studio Code'", "code",            "code"),
    "vs code":        ("open -a 'Visual Studio Code'", "code",            "code"),
    "visual studio code": ("open -a 'Visual Studio Code'", "code",        "code"),
    "code":           ("open -a 'Visual Studio Code'", "code",            "code"),
    "notion":         ("open -a Notion",              "notion-app || xdg-open https://notion.so", "notion"),
    "slack":          ("open -a Slack",               "slack",            "slack"),
    "discord":        ("open -a Discord",             "discord",          "discord"),
    "zoom":           ("open -a zoom.us",             "zoom",             "zoom"),
    "teams":          ("open -a 'Microsoft Teams'",   "teams",            "teams"),
    "telegram":       ("open -a Telegram",            "telegram-desktop", "telegram"),
    "whatsapp":       ("open -a WhatsApp",            "whatsapp-desktop || xdg-open https://web.whatsapp.com", "whatsapp"),

    # ── Terminal / Dev ──
    "terminal":       ("open -a Terminal",            "x-terminal-emulator || gnome-terminal || konsole || xterm", "cmd"),
    "iterm":          ("open -a iTerm",               "tilix || terminator", "cmd"),
    "iterm2":         ("open -a iTerm",               "tilix",            "cmd"),

    # ── Files / Finder ──
    "finder":         ("open -a Finder",              "nautilus || thunar || dolphin", "explorer"),
    "files":          ("open -a Finder",              "nautilus || thunar || dolphin", "explorer"),
    "explorer":       ("open -a Finder",              "nautilus",         "explorer"),

    # ── Notes / Docs ──
    "notes":          ("open -a Notes",               "gedit || kate || mousepad", "notepad"),
    "notepad":        ("open -a TextEdit",            "gedit",            "notepad"),
    "word":           ("open -a 'Microsoft Word'",    "libreoffice --writer", "winword"),
    "excel":          ("open -a 'Microsoft Excel'",   "libreoffice --calc", "excel"),
    "powerpoint":     ("open -a 'Microsoft PowerPoint'", "libreoffice --impress", "powerpnt"),
    "libreoffice":    ("open -a LibreOffice",         "libreoffice",      "soffice"),

    # ── System ──
    "calendar":       ("open -a Calendar",            "gnome-calendar || thunderbird", "outlookcal:"),
    "mail":           ("open -a Mail",                "thunderbird || evolution", "outlook"),
    "settings":       ("open -a 'System Preferences'", "gnome-control-center || systemsettings5", "ms-settings:"),
    "calculator":     ("open -a Calculator",          "gnome-calculator || kcalc", "calc"),
    "photos":         ("open -a Photos",              "shotwell || gthumb || eog", "ms-photos:"),
    "maps":           ("open https://maps.google.com", "xdg-open https://maps.google.com", "start https://maps.google.com"),

    # ── Merge user config on top ──
}

# Merge user's custom APP_MAP from config.py (user overrides built-ins)
for k, v in config.APP_MAP.items():
    _APP_MAP[k.lower()] = v


def _get_command(name: str) -> str:
    """Return the right shell command for this platform."""
    entry = _APP_MAP.get(name.lower())

    if entry is None:
        # Not in map — use smart platform default
        if PLATFORM == "Darwin":
            return f"open -a '{name}'"
        elif PLATFORM == "Linux":
            return name   # try as-is; fallback handles errors
        else:
            return f"start {name}"

    if isinstance(entry, tuple):
        # (mac_cmd, linux_cmd, win_cmd)
        if PLATFORM == "Darwin":
            return entry[0]
        elif PLATFORM == "Linux":
            return entry[1]
        else:
            return entry[2]

    # Plain string — use as-is
    return entry


def _fuzzy_match(name: str) -> str:
    """
    If exact key not found, try prefix/substring matching in the map.
    E.g. "spotif" → "spotify", "google" → "google chrome"
    """
    name_l = name.lower().strip()
    if name_l in _APP_MAP:
        return name_l
    # Prefix match
    for key in _APP_MAP:
        if key.startswith(name_l) or name_l.startswith(key):
            return key
    # Substring match
    for key in _APP_MAP:
        if name_l in key or key in name_l:
            return key
    return name_l


class AppController:
    def __init__(self):
        pass

    def open_app(self, app_name: str) -> str:
        name = app_name.strip()
        matched = _fuzzy_match(name)
        cmd = _get_command(matched)

        print(f"[KAI APP] open_app({name!r}) → matched={matched!r} cmd={cmd!r}")

        # Linux: commands may have || fallbacks — run through shell
        try:
            if PLATFORM == "Windows":
                subprocess.Popen(cmd, shell=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.Popen(cmd, shell=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return f"Opened {name}."
        except Exception as e:
            print(f"[KAI APP ERROR] {e}")
            return f"Couldn't open {name}: {e}"

    def close_app(self, app_name: str) -> str:
        name = app_name.lower().strip()
        killed = []

        try:
            import psutil
            for proc in psutil.process_iter(['name', 'pid']):
                try:
                    pname = proc.info['name'].lower()
                    if name in pname or pname.startswith(name[:5]):
                        proc.terminate()
                        killed.append(proc.info['name'])
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        except ImportError:
            pass

        if not killed:
            # Fallback: system kill commands
            if PLATFORM == "Darwin":
                os.system(f"pkill -fi '{name}' 2>/dev/null")
                os.system(f"osascript -e 'quit app \"{name}\"' 2>/dev/null")
            elif PLATFORM == "Linux":
                os.system(f"pkill -fi '{name}' 2>/dev/null")
            elif PLATFORM == "Windows":
                os.system(f"taskkill /F /IM {name}.exe 2>nul")
            return f"Sent close signal to {name}."

        return f"Closed {', '.join(set(killed))}."

    def type_text(self, text: str):
        try:
            import pyautogui
            time.sleep(0.4)
            pyautogui.typewrite(text, interval=0.04)
        except ImportError:
            print(f"[KAI TYPE] pyautogui missing. Text: {text}")
        except Exception as e:
            print(f"[KAI TYPE ERROR] {e}")

    def press_key(self, key: str):
        try:
            import pyautogui
            pyautogui.press(key)
        except Exception as e:
            print(f"[KAI KEY ERROR] {e}")

    def hotkey(self, *keys):
        try:
            import pyautogui
            pyautogui.hotkey(*keys)
        except Exception as e:
            print(f"[KAI HOTKEY ERROR] {e}")

    def take_screenshot(self) -> str:
        try:
            import pyautogui
            from datetime import datetime
            fname = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            path = os.path.join(config.KAI_WORKSPACE, fname)
            pyautogui.screenshot().save(path)
            return f"Screenshot saved: {path}"
        except ImportError:
            return "Screenshot unavailable — install pyautogui."
        except Exception as e:
            return f"Screenshot failed: {e}"

    def get_running_apps(self) -> list:
        try:
            import psutil
            return sorted({p.info['name'] for p in psutil.process_iter(['name'])
                           if p.info['name'] and len(p.info['name']) > 2})
        except Exception:
            return []
