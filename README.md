# KAI — Your Personal AI Assistant
### 100% local · No API key · One-click desktop app

---

## First Time Setup (run once)

### Step 1 — Install prerequisites

You need three things installed:
- Python 3.9+   →  https://python.org
- Node.js 18+   →  https://nodejs.org
- Ollama        →  https://ollama.com

### Step 2 — Install Python packages + pull AI model

    python setup.py

This installs all packages and downloads your AI model.

### Step 3 — Create your desktop app icon

    python install.py

This installs the Electron UI and creates a desktop shortcut.

**That's it.** From now on just double-click the Kai icon on your desktop.

---

## Daily Use

Double-click **Kai** on your desktop. It will:
- Auto-start Ollama silently in the background
- Load your AI model
- Open the Kai window
- Stay in your system tray when you close the window
- Right-click the tray icon → Quit Kai to fully exit

---

## What Kai can do

- Talk to you using your microphone (click the orb)
- Open and close applications
- Write and run Python code
- Take screenshots
- Read and write files (always asks for personal folders)
- Search the web
- Answer questions and have full conversations

---

## Changing your AI model

Edit config.py and change OLLAMA_MODEL. Good options:

  llama3          ~4.7 GB   Best all-around (default)
  mistral         ~4.1 GB   Fast and capable
  phi3            ~2.3 GB   Best for low-RAM laptops
  gemma2          ~5.4 GB   Very smart
  deepseek-coder  ~4.7 GB   Best for coding tasks

Then run:  ollama pull <model-name>

---

## Adding a better voice

Open config.py and set:

  ELEVENLABS_API_KEY = "your-key"   # from elevenlabs.io
  ELEVENLABS_VOICE_ID = "your-voice-id"

Then:  pip install pygame

---

## Project files

  install.py          Create desktop icon (run once)
  setup.py            Install packages + pull model (run once)
  launch_kai.py       Backend entry point (called by the app)
  kai_server.py       WebSocket bridge
  brain.py            Ollama LLM core
  ollama_manager.py   Auto-starts Ollama
  voice_in.py         Microphone to text
  voice_out.py        Text to speech
  app_controller.py   Open apps, screenshots
  code_agent.py       Write and run code
  file_manager.py     File operations
  permission_guard.py Personal file safety
  config.py           All settings
  app/                Electron desktop UI

