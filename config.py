"""
KAI Configuration
Edit this file to configure Ollama and your preferences.
"""

import os

# ─── OLLAMA SETTINGS ─────────────────────────────────────────
# Ollama runs locally — no API key needed!
# Make sure Ollama is running: https://ollama.com
OLLAMA_HOST = "http://localhost:11434"  # Default Ollama address

# The model to use. Recommended options:
#   "llama3"         — Great all-rounder (Meta, 8B)
#   "llama3:70b"     — More powerful, needs ~40GB RAM
#   "mistral"        — Fast and smart (7B)
#   "mixtral"        — Excellent quality (8x7B MoE)
#   "gemma2"         — Google's model, very capable
#   "phi3"           — Microsoft, very fast on laptops
#   "qwen2"          — Strong at coding tasks
#   "deepseek-coder" — Best for coding tasks
OLLAMA_MODEL = "llama3"

# Optional: ElevenLabs for high-quality voice (https://elevenlabs.io)
# Leave empty to use free offline TTS (pyttsx3)
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
ELEVENLABS_VOICE_ID = "pNInz6obpgDQGcFmaJgB"  # "Adam" voice — change at elevenlabs.io

# ─── KAI PERSONALITY ─────────────────────────────────────────
KAI_NAME = "Kai"
USER_CALLNAME = "Boss"  # How Kai addresses you (change to your name)

# ─── VOICE SETTINGS ─────────────────────────────────────────
WHISPER_MODEL = "base"          # Options: tiny, base, small, medium, large
                                # Larger = more accurate but slower
LISTEN_DURATION = 6             # Seconds to listen per prompt
SAMPLE_RATE = 16000
TTS_RATE = 175                  # Speech speed for pyttsx3 (words per minute)
TTS_VOLUME = 0.95

# ─── SAFETY: PERSONAL DIRECTORIES ───────────────────────────
# Kai will ALWAYS ask your permission before touching these
HOME = os.path.expanduser("~")
PERSONAL_DIRS = [
    os.path.join(HOME, "Documents"),
    os.path.join(HOME, "Downloads"),
    os.path.join(HOME, "Desktop"),
    os.path.join(HOME, "Pictures"),
    os.path.join(HOME, "Videos"),
    os.path.join(HOME, "Music"),
    os.path.join(HOME, ".ssh"),
    os.path.join(HOME, ".config"),
]

# ─── SAFE WORKING DIRECTORY ─────────────────────────────────
# Kai can freely read/write here without asking
KAI_WORKSPACE = os.path.join(HOME, "kai_workspace")
os.makedirs(KAI_WORKSPACE, exist_ok=True)

# ─── APP MAPPINGS ───────────────────────────────────────────
# Maps spoken names to system commands
# Add or edit these for your system
APP_MAP = {
    # Browsers
    "chrome": "google-chrome",
    "firefox": "firefox",
    "safari": "safari",
    "browser": "google-chrome",

    # Dev tools
    "vscode": "code",
    "vs code": "code",
    "terminal": "gnome-terminal",
    "iterm": "iterm2",
    "vim": "gnome-terminal -- vim",

    # Productivity
    "spotify": "spotify",
    "slack": "slack",
    "zoom": "zoom",
    "notion": "notion-app",

    # macOS specific (auto-detected)
    "finder": "open -a Finder",
    "notes": "open -a Notes",
    "calendar": "open -a Calendar",
    "mail": "open -a Mail",
}

# ─── LLM SETTINGS ───────────────────────────────────────────
MAX_TOKENS = 1024
TEMPERATURE = 0.7

# Convenience alias
MODEL = OLLAMA_MODEL
