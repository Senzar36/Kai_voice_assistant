#!/usr/bin/env python3
"""
KAI Launcher
1. Auto-starts Ollama (waits until confirmed ready)
2. Starts WebSocket backend
3. Serves UI on http://localhost:5000
4. Opens your browser automatically
"""

import sys, os, time, threading, webbrowser, http.server, socketserver

KAI_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KAI_DIR)

UI_PORT = 5000
UI_DIR  = os.path.join(KAI_DIR, "app")

C = {"purple":"\033[95m","cyan":"\033[96m","green":"\033[92m",
     "yellow":"\033[93m","red":"\033[91m","dim":"\033[2m",
     "reset":"\033[0m","bold":"\033[1m"}

def log(tag, msg, color="cyan"):
    print(f"{C[color]}[{tag}]{C['reset']} {msg}", flush=True)

def banner():
    print(f"""
{C['purple']}{C['bold']}
  ██╗  ██╗ █████╗ ██╗
  ██║ ██╔╝██╔══██╗██║
  █████╔╝ ███████║██║
  ██╔═██╗ ██╔══██║██║
  ██║  ██╗██║  ██║██║
  ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝
{C['reset']}{C['dim']}  Personal AI Assistant  —  starting up...{C['reset']}
""")

# ── 1. Ollama ─────────────────────────────────────────────
def start_ollama() -> bool:
    import ollama_manager, config

    if ollama_manager.is_running():
        log("OLLAMA", "Already running ✓", "green")
    else:
        log("OLLAMA", "Not running — starting now...", "yellow")
        launched = ollama_manager.ensure_ready()
        if not launched:
            log("OLLAMA", "FAILED. Install Ollama from https://ollama.com/download", "red")
            return False
        log("OLLAMA", "Started ✓", "green")

    # Always wait for a confirmed HTTP response before proceeding
    log("OLLAMA", "Confirming connection...", "dim")
    if not ollama_manager.wait_until_ready(timeout=20):
        log("OLLAMA", "Ollama not responding after 20s — try running 'ollama serve' manually.", "red")
        return False

    log("OLLAMA", f"Connected ✓  (model: {config.OLLAMA_MODEL})", "green")
    ollama_manager.ensure_model(config.OLLAMA_MODEL)
    return True

# ── 2. WebSocket backend ──────────────────────────────────
def start_backend():
    import kai_server
    log("BACKEND", "Starting AI engine...", "cyan")
    t = threading.Thread(target=kai_server.run, daemon=True)
    t.start()
    time.sleep(1.5)
    log("BACKEND", "WebSocket ready on ws://localhost:8765 ✓", "green")
    return t

# ── 3. HTTP server for UI ─────────────────────────────────
class SilentHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=UI_DIR, **kw)
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

def start_ui_server():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("localhost", UI_PORT), SilentHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    log("UI", f"Serving at http://localhost:{UI_PORT} ✓", "green")
    return httpd

# ── 4. Open browser ───────────────────────────────────────
def open_browser():
    time.sleep(1.2)
    webbrowser.open(f"http://localhost:{UI_PORT}")
    log("UI", "Browser opened ✓", "green")

# ── Main ──────────────────────────────────────────────────
def main():
    banner()

    if not start_ollama():
        input("\nPress Enter to exit.")
        sys.exit(1)

    start_backend()
    start_ui_server()
    threading.Thread(target=open_browser, daemon=True).start()

    print()
    log("KAI", f"{C['bold']}Kai is running!{C['reset']}  Browser opening at http://localhost:{UI_PORT}", "green")
    log("KAI", "Keep this window open while using Kai.", "dim")
    log("KAI", "Press Ctrl+C to shut down.", "dim")
    print()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{C['cyan']}[KAI]{C['reset']} Shutting down...")
        try:
            import ollama_manager
            ollama_manager.stop()
        except Exception:
            pass
        log("KAI", "Goodbye.", "purple")

if __name__ == "__main__":
    main()
