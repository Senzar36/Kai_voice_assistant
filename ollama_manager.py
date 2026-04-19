"""
KAI Ollama Manager — Windows-first Edition
On Windows, Ollama installs as a tray app (Ollama.exe), not a CLI server.
This manager handles both the tray-app style and CLI style correctly.
"""

import subprocess
import platform
import time
import urllib.request
import urllib.error
import os
import sys
import shutil

PLATFORM    = platform.system()
OLLAMA_HOST = "http://localhost:11434"
_proc       = None


# ── Health check ─────────────────────────────────────────────────────────────

def is_running() -> bool:
    try:
        urllib.request.urlopen(f"{OLLAMA_HOST}/api/tags", timeout=3)
        return True
    except Exception:
        return False

def wait_until_ready(timeout: int = 45) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if is_running():
            return True
        time.sleep(0.5)
    return False


# ── Windows registry lookup ───────────────────────────────────────────────────

def _registry_install_dir() -> str:
    """Find Ollama's install directory from the Windows registry."""
    if PLATFORM != "Windows":
        return None
    try:
        import winreg
        keys = [
            (winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Ollama"),
            (winreg.HKEY_LOCAL_MACHINE,
             r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Ollama"),
            (winreg.HKEY_LOCAL_MACHINE,
             r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Ollama"),
        ]
        for hive, subkey in keys:
            try:
                with winreg.OpenKey(hive, subkey) as k:
                    # Try InstallLocation first, then DisplayIcon (points to exe)
                    for val in ("InstallLocation", "DisplayIcon"):
                        try:
                            v, _ = winreg.QueryValueEx(k, val)
                            if val == "DisplayIcon":
                                # DisplayIcon = "C:\...\Ollama.exe,0"  — strip the ,0
                                v = v.split(",")[0].strip('"')
                                v = os.path.dirname(v)
                            if v and os.path.isdir(v):
                                return v
                        except OSError:
                            pass
            except OSError:
                pass
    except ImportError:
        pass
    return None


# ── Enriched environment ──────────────────────────────────────────────────────

def _enriched_env() -> dict:
    """
    Return os.environ plus all common Ollama install dirs injected into PATH.
    This is critical on Windows where Python subprocesses don't inherit
    the full user PATH set by the installer.
    """
    env = os.environ.copy()
    home = os.path.expanduser("~")

    if PLATFORM == "Windows":
        local   = os.environ.get("LOCALAPPDATA", "")
        profile = os.environ.get("USERPROFILE", home)
        roaming = os.environ.get("APPDATA", "")

        # Also pull from registry
        reg_dir = _registry_install_dir()

        extra = [d for d in [
            reg_dir,
            os.path.join(local,   "Programs", "Ollama"),
            os.path.join(profile, "AppData", "Local", "Programs", "Ollama"),
            os.path.join(roaming, "Ollama"),
            r"C:\Program Files\Ollama",
            r"C:\Program Files (x86)\Ollama",
            os.path.join(profile, "scoop", "shims"),   # Scoop package manager
        ] if d]
        sep = ";"
    else:
        extra = [
            "/usr/local/bin",
            "/opt/homebrew/bin",
            "/opt/homebrew/sbin",
            os.path.join(home, ".local", "bin"),
            os.path.join(home, "bin"),
            "/snap/bin",
        ]
        sep = ":"

    current = env.get("PATH", "")
    new_parts = [p for p in extra if p and p not in current]
    if new_parts:
        env["PATH"] = sep.join(new_parts) + sep + current

    return env


# ── Binary discovery ──────────────────────────────────────────────────────────

def find_ollama_binary() -> str:
    """
    Find the ollama CLI binary (ollama.exe on Windows, ollama on Unix).
    On Windows this is separate from Ollama.exe (the tray app).
    Returns the full path or None.
    """
    home = os.path.expanduser("~")
    enriched = _enriched_env()

    # shutil.which searches the enriched PATH — best first attempt
    found = shutil.which("ollama", path=enriched.get("PATH"))
    if found:
        print(f"[OLLAMA] Found via PATH: {found}")
        return found

    # Explicit candidate list per platform
    if PLATFORM == "Windows":
        local   = os.environ.get("LOCALAPPDATA", "")
        profile = os.environ.get("USERPROFILE", home)
        roaming = os.environ.get("APPDATA", "")
        reg_dir = _registry_install_dir()

        candidates = [c for c in [
            os.path.join(reg_dir, "ollama.exe") if reg_dir else None,
            os.path.join(local,   "Programs", "Ollama", "ollama.exe"),
            os.path.join(profile, "AppData", "Local", "Programs", "Ollama", "ollama.exe"),
            os.path.join(roaming, "Ollama", "ollama.exe"),
            r"C:\Program Files\Ollama\ollama.exe",
            r"C:\Program Files (x86)\Ollama\ollama.exe",
            os.path.join(profile, "scoop", "shims", "ollama.exe"),
        ] if c]

    elif PLATFORM == "Darwin":
        candidates = [
            "/usr/local/bin/ollama",
            "/opt/homebrew/bin/ollama",
            os.path.join(home, ".local", "bin", "ollama"),
            "/Applications/Ollama.app/Contents/MacOS/ollama",
            os.path.join(home, "Applications", "Ollama.app", "Contents", "MacOS", "ollama"),
        ]
    else:
        candidates = [
            "/usr/local/bin/ollama",
            "/usr/bin/ollama",
            os.path.join(home, ".local", "bin", "ollama"),
            "/snap/bin/ollama",
        ]

    for c in candidates:
        if not c or not os.path.isfile(c):
            continue
        try:
            r = subprocess.run([c, "--version"], capture_output=True,
                               timeout=5, env=enriched)
            if r.returncode == 0:
                print(f"[OLLAMA] Found binary: {c}")
                return c
        except Exception:
            continue

    return None


def _find_windows_tray_app() -> str:
    """
    Find Ollama.exe — the Windows tray application.
    This is different from the ollama CLI; it starts the server automatically.
    """
    home = os.path.expanduser("~")
    local   = os.environ.get("LOCALAPPDATA", "")
    profile = os.environ.get("USERPROFILE", home)
    reg_dir = _registry_install_dir()

    candidates = [c for c in [
        os.path.join(reg_dir, "Ollama.exe") if reg_dir else None,
        os.path.join(local,   "Programs", "Ollama", "Ollama.exe"),
        os.path.join(profile, "AppData", "Local", "Programs", "Ollama", "Ollama.exe"),
        r"C:\Program Files\Ollama\Ollama.exe",
        r"C:\Program Files (x86)\Ollama\Ollama.exe",
    ] if c]

    for c in candidates:
        if c and os.path.isfile(c):
            print(f"[OLLAMA] Found tray app: {c}")
            return c
    return None


# ── Start Ollama ──────────────────────────────────────────────────────────────

def ensure_ready(log_fn=None) -> bool:
    """
    Ensure Ollama is running. Auto-starts it if not.
    On Windows: launches Ollama.exe (tray app) which self-starts the server.
    On Mac/Linux: runs `ollama serve` as a background process.
    """
    global _proc

    def log(msg):
        print(f"[OLLAMA] {msg}", flush=True)
        if log_fn:
            log_fn(msg)

    if is_running():
        log("Already running. ✓")
        return True

    env = _enriched_env()

    # ── Windows: launch the tray app ────────────────────────────────────────
    if PLATFORM == "Windows":
        # Strategy 1: launch Ollama.exe tray app (starts server automatically)
        tray = _find_windows_tray_app()
        if tray:
            log(f"Launching Ollama tray app: {tray}")
            try:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = 0
                subprocess.Popen(
                    [tray],
                    startupinfo=si,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    env=env,
                )
                log("Waiting for Ollama server to be ready (up to 45s)...")
                if wait_until_ready(45):
                    log("Ollama is ready. ✓")
                    return True
                log("Tray app launched but server not responding yet — trying CLI fallback...")
            except Exception as e:
                log(f"Could not launch tray app: {e}")

        # Strategy 2: fall back to `ollama serve` CLI
        cli = find_ollama_binary()
        if cli:
            log(f"Starting via CLI: {cli} serve")
            try:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = 0
                _proc = subprocess.Popen(
                    [cli, "serve"],
                    startupinfo=si,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=env,
                )
                log("Waiting for Ollama to be ready (up to 45s)...")
                if wait_until_ready(45):
                    log("Ollama is ready. ✓")
                    return True
                log("CLI serve did not respond in time.")
            except Exception as e:
                log(f"CLI serve failed: {e}")

        # Nothing worked
        log("=" * 50)
        log("Could not start Ollama automatically.")
        log("Please open the Ollama app from your Start Menu")
        log("or reinstall from: https://ollama.com/download/windows")
        log("=" * 50)
        return False

    # ── macOS / Linux: `ollama serve` ───────────────────────────────────────
    binary = find_ollama_binary()
    if not binary:
        log("Ollama not found. Install from: https://ollama.com")
        return False

    log(f"Starting: {binary} serve")
    try:
        _proc = subprocess.Popen(
            [binary, "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env=env,
        )
    except Exception as e:
        log(f"Failed to start: {e}")
        return False

    log("Waiting for Ollama to be ready (up to 45s)...")
    if wait_until_ready(45):
        log("Ollama is ready. ✓")
        return True

    log("Ollama did not respond. Try running 'ollama serve' in a terminal to see errors.")
    return False


# Backward-compat alias
def start(log_callback=None) -> bool:
    return ensure_ready(log_callback)


# ── Stop ─────────────────────────────────────────────────────────────────────

def stop():
    global _proc
    if _proc and _proc.poll() is None:
        print("[OLLAMA] Stopping...", flush=True)
        _proc.terminate()
        try:
            _proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _proc.kill()
        _proc = None
        print("[OLLAMA] Stopped.")


# ── Model management ──────────────────────────────────────────────────────────

def ensure_model(model: str, log_fn=None) -> bool:
    import json

    def log(msg):
        print(f"[OLLAMA] {msg}", flush=True)
        if log_fn: log_fn(msg)

    try:
        with urllib.request.urlopen(f"{OLLAMA_HOST}/api/tags", timeout=5) as r:
            data = json.loads(r.read())
        available = [m["name"].split(":")[0] for m in data.get("models", [])]
        if model.split(":")[0] in available:
            log(f"Model '{model}' ready. ✓")
            return True

        log(f"Pulling model '{model}'...")
        binary = find_ollama_binary()
        if not binary:
            return False
        res = subprocess.run([binary, "pull", model],
                             timeout=600, env=_enriched_env())
        ok = res.returncode == 0
        log(f"Model '{model}' {'ready. ✓' if ok else 'pull FAILED.'}")
        return ok
    except Exception as e:
        log(f"Model check error: {e}")
        return False


# ── Diagnostics ───────────────────────────────────────────────────────────────

def diagnose() -> str:
    import socket
    lines = ["=" * 48, "  KAI — Ollama Diagnostics", "=" * 48, ""]
    lines.append(f"Platform   : {PLATFORM} {platform.version()[:60]}")
    lines.append(f"Python     : {sys.version.split()[0]}")
    lines.append(f"PATH       : {os.environ.get('PATH', '(empty)')}")
    lines.append("")

    if PLATFORM == "Windows":
        reg = _registry_install_dir()
        lines.append(f"Registry   : {reg or 'not found'}")
        tray = _find_windows_tray_app()
        lines.append(f"Tray app   : {tray or 'NOT FOUND'}")

    cli = find_ollama_binary()
    lines.append(f"CLI binary : {cli or 'NOT FOUND'}")

    if cli:
        try:
            r = subprocess.run([cli, "--version"], capture_output=True,
                               text=True, timeout=5)
            lines.append(f"Version    : {(r.stdout + r.stderr).strip()}")
        except Exception as e:
            lines.append(f"Version    : error — {e}")

    running = is_running()
    lines.append(f"Running    : {'YES ✓' if running else 'NO'}")

    try:
        s = socket.create_connection(("localhost", 11434), timeout=2)
        s.close()
        lines.append("Port 11434 : OPEN")
    except Exception:
        lines.append("Port 11434 : CLOSED")

    lines += ["", "=" * 48]
    return "\n".join(lines)


if __name__ == "__main__":
    import platform  # needed at module level for diagnose()
    print(diagnose())
    print()
    print("Attempting to start Ollama...")
    ok = ensure_ready()
    print(f"\nResult: {'SUCCESS ✓' if ok else 'FAILED ✗'}")
