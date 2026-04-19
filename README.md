# KAI — Personal AI Assistant

```
  ██╗  ██╗ █████╗ ██╗
  ██║ ██╔╝██╔══██╗██║
  █████╔╝ ███████║██║
  ██╔═██╗ ██╔══██║██║
  ██║  ██╗██║  ██║██║
  ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝
```

> *"Sometimes you want a J.A.R.V.I.S. of your own — not a cloud service, not a subscription,
> just a genuinely intelligent assistant that lives on your machine and does what you say."*

---

## Why I Built This

I'm a Computer Science and AI student who loves building things. For a long time I used various
AI tools and assistants, but none of them felt truly personal. They were either locked behind
APIs, required an internet connection for every single response, couldn't actually control your
computer, or just felt like a chatbot in a box.

I wanted something different — something closer to J.A.R.V.I.S. from Iron Man. An AI that:

- **Talks to you** and listens back, like a real conversation
- **Actually does things** on your laptop, not just describes how to do them
- **Runs entirely locally** — your conversations, your data, your machine, no cloud
- **Respects your privacy** — asks before touching your personal files
- **Has a personality** — calm, witty, a little like a co-pilot rather than a tool

So I built Kai. It started as a Python script and grew into a full desktop app with a voice
interface, a Jarvis-style UI, and a brain powered by local LLMs through Ollama. No API keys.
No subscriptions. No data leaving your laptop.

This is the kind of project I build because I genuinely want to use it — and I hope you do too.

---

## What Kai Can Do

| Capability | How |
|---|---|
| Voice conversation | Speak to Kai, it listens and responds out loud |
| Open / close apps | "Open Spotify", "Close Chrome" |
| Write & run code | Generates and executes Python autonomously |
| Take screenshots | Saves to your workspace folder |
| File management | Read/write files — always asks for personal dirs |
| Web search | DuckDuckGo instant answers |
| Full conversations | Remembers context across your session |
| 100% offline AI | Powered by Ollama — nothing leaves your machine |

---

## Architecture

```
╔══════════════════════════════════════════════════════════════════╗
║                        KAI — SYSTEM OVERVIEW                     ║
╚══════════════════════════════════════════════════════════════════╝

  ┌─────────────────────────────────────────────────────────────┐
  │                     DESKTOP UI LAYER                         │
  │                                                              │
  │   ┌──────────────────────────────────────────────────────┐  │
  │   │          Electron App  (app/index.html)               │  │
  │   │   Dark sci-fi interface · Voice orb · Chat bubbles    │  │
  │   │   Frameless window · System tray · Permission cards   │  │
  │   └──────────────────┬───────────────────────────────────┘  │
  └─────────────────────┼───────────────────────────────────────┘
                         │  WebSocket  ws://localhost:8765
  ┌─────────────────────┼───────────────────────────────────────┐
  │                     │   BRIDGE LAYER                         │
  │   ┌─────────────────▼──────────────────────────────────┐   │
  │   │              kai_server.py                          │   │
  │   │   WebSocket server · Routes messages · Broadcasts   │   │
  │   │   status updates · Handles permission responses     │   │
  │   └──────────────────┬──────────────────────────────────┘   │
  └─────────────────────┼───────────────────────────────────────┘
                         │
  ┌─────────────────────┼───────────────────────────────────────┐
  │                     │   CORE AI LAYER                        │
  │                     │                                        │
  │   ┌─────────────────▼──────────────────────────────────┐   │
  │   │                  brain.py                           │   │
  │   │   Builds prompt · Calls Ollama · Parses [SIGNALS]   │   │
  │   │   Fallback intent parser · Cleans response text     │   │
  │   └──┬─────────────────────────────────────────────┬───┘   │
  │      │ HTTP POST /api/chat                          │        │
  │   ┌──▼──────────────────┐              ┌───────────▼─────┐  │
  │   │   ollama_manager.py  │              │   Signal Router  │  │
  │   │   Auto-finds &       │              │   Dispatches to  │  │
  │   │   starts Ollama.exe  │              │   tool modules   │  │
  │   └──┬──────────────────┘              └───────────┬─────┘  │
  │      │                                             │         │
  │   ┌──▼──────────────────┐                          │         │
  │   │   Ollama (local LLM) │                          │         │
  │   │   llama3 / mistral   │                          │         │
  │   │   phi3 / gemma2 etc. │                          │         │
  │   └─────────────────────┘                          │         │
  └────────────────────────────────────────────────────┼────────┘
                                                        │
  ┌─────────────────────────────────────────────────────┼────────┐
  │                     TOOL MODULES                    │        │
  │                                                     │        │
  │   ┌─────────────┐  ┌──────────────┐  ┌─────────────▼──────┐ │
  │   │ voice_in.py │  │ voice_out.py │  │  app_controller.py  │ │
  │   │  Whisper    │  │ ElevenLabs / │  │  Open/close apps    │ │
  │   │  (offline)  │  │  pyttsx3     │  │  Type · Screenshot  │ │
  │   └─────────────┘  └──────────────┘  └────────────────────┘ │
  │                                                               │
  │   ┌─────────────┐  ┌──────────────┐  ┌────────────────────┐ │
  │   │ code_agent  │  │ file_manager │  │  permission_guard   │ │
  │   │  Write &    │  │  Read/write  │  │  Intercepts access  │ │
  │   │  run Python │  │  files       │  │  to personal dirs   │ │
  │   └─────────────┘  └──────────────┘  └────────────────────┘ │
  │                                                               │
  │   ┌─────────────┐  ┌──────────────────────────────────────┐  │
  │   │  memory.py  │  │             config.py                  │ │
  │   │  SQLite     │  │  Model · Voice · Paths · App map       │ │
  │   │  history    │  │  Everything configurable in one file   │ │
  │   └─────────────┘  └──────────────────────────────────────┘  │
  └───────────────────────────────────────────────────────────────┘
```

### Data Flow — A Single Voice Command

```
  You speak  →  voice_in.py (Whisper)  →  text
      │
      ▼
  kai_server.py  →  brain.py builds prompt  →  Ollama LLM
                                                    │
                              response with [OPEN_APP: spotify]
                                                    │
                              brain.py parses signal tags
                                                    │
                              app_controller.open_app("spotify")
                                                    │
                              Spotify launches on your desktop
                                                    │
                              voice_out.py speaks response
                                                    │
                              UI shows chat bubble + status update
```

### Permission System

```
  Kai wants to read ~/Documents/resume.pdf
          │
          ▼
  permission_guard.py detects personal directory
          │
          ▼
  UI shows a permission card  +  Kai asks out loud
          │
   ┌──────┴──────┐
  Allow         Deny
   │               │
  Access        Access
  granted       blocked
  this session  permanently
```

---

## Tech Stack

| Component | Technology |
|---|---|
| AI Brain | Ollama (llama3, mistral, phi3, gemma2…) |
| Speech-to-text | OpenAI Whisper (runs fully offline) |
| Text-to-speech | pyttsx3 (offline) or ElevenLabs (optional) |
| Desktop UI | Electron + vanilla HTML/CSS/JS |
| UI ↔ Python bridge | WebSockets (websockets library) |
| App control | pyautogui + psutil + subprocess |
| Memory | SQLite via Python stdlib |
| Language | Python 3.9+ · Node.js 18+ |

---

## Setup (First Time Only)

**Prerequisites — install these first:**
- Python 3.9+  →  https://python.org
- Node.js 18+  →  https://nodejs.org
- Ollama        →  https://ollama.com

**Then run:**
```bash
python setup.py    # installs packages + pulls AI model
python install.py  # creates desktop shortcut
```

That's it. From now on just double-click **Kai** on your desktop.

---

## Daily Use

Double-click the Kai icon. It will auto-start Ollama, load the model, and open
the window. Click the orb to speak, or type in the input bar. Say "Shutdown Kai"
or close the window to exit.

---

## Configuration

Everything lives in `config.py`. Key settings:

```python
OLLAMA_MODEL    = "llama3"     # change to mistral, phi3, gemma2, deepseek-coder
USER_CALLNAME   = "Boss"       # what Kai calls you
LISTEN_DURATION = 6            # seconds of mic recording per prompt
ELEVENLABS_API_KEY = ""        # optional: better voice from elevenlabs.io
```

**Switching models:**
```bash
ollama pull mistral
# then set OLLAMA_MODEL = "mistral" in config.py
```

**Recommended models by use case:**

| Model | Size | Best for |
|---|---|---|
| `llama3` | ~4.7 GB | Best all-around (default) |
| `mistral` | ~4.1 GB | Fast and very capable |
| `phi3` | ~2.3 GB | Low RAM / older laptops |
| `gemma2` | ~5.4 GB | Smart general assistant |
| `deepseek-coder` | ~4.7 GB | Heavy coding tasks |

---

## Project Files

```
kai/
├── launch_kai.py           Master launcher (Ollama + backend + UI)
├── main.py                 Terminal-mode entry point
├── config.py               All settings — edit this
├── brain.py                LLM core: prompt → Ollama → parse signals
├── ollama_manager.py       Auto-finds and starts Ollama
├── kai_server.py           WebSocket bridge (UI ↔ Python)
├── voice_in.py             Microphone → text (Whisper, offline)
├── voice_out.py            Text → speech (pyttsx3 / ElevenLabs)
├── app_controller.py       Open/close apps, type, screenshot
├── code_agent.py           Write and execute Python code
├── file_manager.py         File read/write operations
├── permission_guard.py     Safety gate for personal directories
├── memory.py               SQLite conversation + preferences store
├── display.py              Terminal HUD (non-UI mode)
├── setup.py                First-run package installer
├── install.py              Desktop shortcut creator
├── app/
│   ├── main.js             Electron main process
│   ├── preload.js          Secure Node ↔ renderer bridge
│   ├── index.html          The entire UI (HTML + CSS + JS)
│   └── assets/             Icons
├── Launch Kai.bat          Windows double-click launcher
├── Launch Kai.command      macOS double-click launcher
└── install_linux_shortcut.sh   Linux app menu installer
```

---

## Troubleshooting

**Ollama not starting**
```bash
python ollama_manager.py   # runs full diagnostics
```

**Microphone not working**
```bash
python -c "import sounddevice; print(sounddevice.query_devices())"
```
Make sure your mic is set as default in Windows Sound Settings.

**App won't open (e.g. Spotify)**
Check the `APP_MAP` in `config.py` and add the correct executable name for your system.

**Kai responds but doesn't act**
Look at the terminal output for `[KAI RAW RESPONSE]` — if the model's reply doesn't
contain `[OPEN_APP: ...]` style tags, try a more capable model like `llama3` or `mistral`.

---

*Built by a CS + AI student who wanted a Jarvis of their own.*
*Kai — always at your service.*
