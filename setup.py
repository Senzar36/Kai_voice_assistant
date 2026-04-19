#!/usr/bin/env python3
"""
KAI Setup Script (Ollama Edition)
Run this once before starting Kai for the first time.
"""

import subprocess
import sys
import os
import platform
import urllib.request
import urllib.error

PLATFORM = platform.system()

def run(cmd, desc=""):
    if desc:
        print(f"  -> {desc}...")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0 and result.stderr:
        print(f"  !  {result.stderr.strip()[:200]}")
    return result.returncode == 0

def check_python():
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print(f"  Python 3.9+ required. You have {version.major}.{version.minor}")
        sys.exit(1)
    print(f"  OK Python {version.major}.{version.minor}.{version.micro}")

def check_ollama():
    print("\n[1/5] Checking Ollama...")

    result = subprocess.run("ollama --version", shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print("  Ollama not found.")
        print("\n  -- Install Ollama --")
        if PLATFORM == "Darwin":
            print("  Run:  brew install ollama")
            print("  Or:   https://ollama.com/download/mac")
        elif PLATFORM == "Linux":
            print("  Run:  curl -fsSL https://ollama.com/install.sh | sh")
        elif PLATFORM == "Windows":
            print("  Download: https://ollama.com/download/windows")
        print("\n  After installing, re-run this setup script.\n")
        sys.exit(1)

    print(f"  OK Ollama found: {result.stdout.strip()}")

    try:
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2)
        print("  OK Ollama server is running")
    except urllib.error.URLError:
        print("  Ollama installed but not running. Starting it...")
        if PLATFORM == "Windows":
            subprocess.Popen("ollama serve", shell=True, creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            subprocess.Popen("ollama serve", shell=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import time; time.sleep(3)
        print("  OK Ollama server started")

def pull_model():
    print("\n[2/5] Setting up AI model...")

    import json

    # Read current model from config
    config_path = os.path.join(os.path.dirname(__file__), "config.py")
    model = "llama3"
    with open(config_path) as f:
        for line in f:
            if line.strip().startswith("OLLAMA_MODEL"):
                model = line.split("=")[1].strip().strip('"').strip("'")
                break

    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5) as resp:
            data = json.loads(resp.read())
        available = [m["name"] for m in data.get("models", [])]
    except Exception:
        available = []

    if any(model.split(":")[0] in m for m in available):
        print(f"  OK Model '{model}' already downloaded.")
        return

    print(f"  Downloading model '{model}' (this may take a few minutes)...")
    process = subprocess.Popen(
        f"ollama pull {model}", shell=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    for raw_line in process.stdout:
        try:
            line = raw_line.decode("utf-8", errors="replace").rstrip()
            line = re.sub(r"\x1b\[[0-9;]*[mGKH]", "", line)  # strip ANSI codes
            if line.strip():
                print(f"  {line}")
        except Exception:
            pass
    process.wait()
    if process.returncode == 0:
        print(f"\n  OK Model '{model}' ready.")
    else:
        print(f"\n  Pull may have failed. Try manually: ollama pull {model}")

def install_python_packages():
    print("\n[3/5] Installing Python packages...")
    packages = [
        ("openai-whisper", "Whisper speech recognition"),
        ("sounddevice",    "Microphone input"),
        ("numpy",          "Audio processing"),
        ("pyttsx3",        "Text-to-speech"),
        ("pyautogui",      "App automation"),
        ("psutil",         "Process management"),
        ("requests",       "HTTP requests"),
    ]
    for package, desc in packages:
        success = run(f"{sys.executable} -m pip install {package} --quiet",
                      f"Installing {desc}")
        print(f"  {'OK' if success else '!!'} {package}")

def install_system_deps():
    print("\n[4/5] Checking system audio dependencies...")
    if PLATFORM == "Linux":
        run("sudo apt-get install -y portaudio19-dev python3-pyaudio ffmpeg espeak 2>/dev/null")
        print("  OK Linux audio libraries")
    elif PLATFORM == "Darwin":
        if run("which brew > /dev/null 2>&1"):
            run("brew install portaudio ffmpeg 2>/dev/null")
        else:
            print("  Homebrew not found. If audio fails: https://brew.sh")
        print("  OK macOS audio checked")
    elif PLATFORM == "Windows":
        print("  If audio fails, install ffmpeg: https://ffmpeg.org/download.html")

def configure():
    print("\n[5/5] Configuration")
    print("-" * 40)

    config_path = os.path.join(os.path.dirname(__file__), "config.py")
    with open(config_path, 'r') as f:
        content = f.read()

    print("\n  Model options (pull whichever you prefer):")
    print("    llama3        -- Great all-rounder (default, ~4.7GB)")
    print("    mistral       -- Fast and smart (~4.1GB)")
    print("    phi3          -- Very fast on laptops (~2.3GB)")
    print("    gemma2        -- Google model, very capable (~5.4GB)")
    print("    deepseek-coder -- Best for coding tasks (~4.7GB)")
    print()

    model = input("  Which model should Kai use? (Press Enter for 'llama3'): ").strip()
    if model:
        import re
        content = re.sub(r'OLLAMA_MODEL\s*=\s*"[^"]*"', f'OLLAMA_MODEL = "{model}"', content)
        print(f"  OK Model set to '{model}'")
    else:
        print("  OK Using default: llama3")

    name = input("\n  What should Kai call you? (Press Enter for 'Boss'): ").strip()
    if name:
        content = content.replace('USER_CALLNAME = "Boss"', f'USER_CALLNAME = "{name}"')
        print(f"  OK Kai will call you '{name}'")

    with open(config_path, 'w') as f:
        f.write(content)

def main():
    print("""
+--------------------------------------------+
|   KAI Setup -- Ollama Edition              |
|   100% local -- no API key needed          |
+--------------------------------------------+
    """)

    print("[0/5] Checking Python version...")
    check_python()

    check_ollama()
    pull_model()
    install_python_packages()
    install_system_deps()
    configure()

    print("""
+--------------------------------------------+
|           Setup Complete!                  |
+--------------------------------------------+

  To start Kai, run:

      python main.py

  Speak after the microphone prompt.
  Say 'Shutdown Kai' to exit.

  Everything runs locally on your machine.
  No internet needed. No data leaves your laptop.
""")

if __name__ == "__main__":
    main()
