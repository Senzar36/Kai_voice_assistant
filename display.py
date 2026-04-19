"""
KAI Display — Terminal HUD
Displays Kai's animated status in the terminal.
A lightweight Jarvis-like interface without needing a GUI.
"""

import sys
import time
import threading
import os
from datetime import datetime

class KaiDisplay:
    STATES = {
        "Listening": "🎙",
        "Thinking":  "🧠",
        "Speaking":  "🔊",
        "Offline":   "💤",
        "Working":   "⚙️",
        "Ready":     "✅",
    }

    COLORS = {
        "cyan":   "\033[96m",
        "blue":   "\033[94m",
        "green":  "\033[92m",
        "yellow": "\033[93m",
        "red":    "\033[91m",
        "purple": "\033[95m",
        "white":  "\033[97m",
        "dim":    "\033[2m",
        "reset":  "\033[0m",
        "bold":   "\033[1m",
    }

    def __init__(self):
        self.status = "Ready"
        self.running = True
        self._lock = threading.Lock()
        self._last_print = ""

    def set_status(self, status: str):
        with self._lock:
            self.status = status

    def _color(self, text: str, color: str) -> str:
        return f"{self.COLORS.get(color, '')}{text}{self.COLORS['reset']}"

    def _print_hud(self):
        """Print a single-line HUD that updates in place."""
        c = self.COLORS
        now = datetime.now().strftime("%H:%M:%S")
        icon = self.STATES.get(self.status, "◉")
        
        status_colors = {
            "Listening": "cyan",
            "Thinking": "yellow",
            "Speaking": "green",
            "Offline": "dim",
            "Working": "blue",
            "Ready": "white",
        }
        color = status_colors.get(self.status, "white")
        
        line = (
            f"{c['dim']}[{now}]{c['reset']} "
            f"{c['purple']}{c['bold']}KAI{c['reset']} "
            f"{c['dim']}│{c['reset']} "
            f"{icon} {c[color]}{self.status}{c['reset']}    "
        )
        
        if line != self._last_print:
            sys.stdout.write(f"\r{line}")
            sys.stdout.flush()
            self._last_print = line

    def run(self):
        """Background thread that updates the HUD display."""
        # Print the header once
        self._print_header()
        
        dots = 0
        while self.running:
            self._print_hud()
            time.sleep(0.3)
            dots = (dots + 1) % 4

    def _print_header(self):
        c = self.COLORS
        print(f"""
{c['purple']}{c['bold']}
  ██╗  ██╗ █████╗ ██╗
  ██║ ██╔╝██╔══██╗██║
  █████╔╝ ███████║██║
  ██╔═██╗ ██╔══██║██║
  ██║  ██╗██║  ██║██║
  ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝
{c['reset']}
{c['dim']}  Personal AI Assistant — Always at your service, Boss.{c['reset']}
{c['dim']}  ─────────────────────────────────────────────────────{c['reset']}
{c['dim']}  Say 'Hey Kai' followed by your command.{c['reset']}
{c['dim']}  Say 'Shutdown Kai' to exit.{c['reset']}
{c['dim']}  ─────────────────────────────────────────────────────{c['reset']}
""")

    def stop(self):
        self.running = False
