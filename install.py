#!/usr/bin/env python3
"""
KAI Installer — Windows/macOS/Linux
Run once after setup.py to create your desktop icon.

    python install.py
"""

import os, sys, subprocess, platform, shutil, textwrap

PLATFORM = platform.system()
KAI_DIR  = os.path.dirname(os.path.abspath(__file__))
HOME     = os.path.expanduser("~")
APP_DIR  = os.path.join(KAI_DIR, "app")

def ok(msg):   print(f"  \033[92m✓\033[0m  {msg}")
def err(msg):  print(f"  \033[91m✗\033[0m  {msg}")
def info(msg): print(f"     {msg}")

def find_python():
    for p in ["python","python3","python3.12","python3.11","python3.10","python3.9"]:
        exe = shutil.which(p)
        if exe:
            try:
                v = subprocess.check_output([exe,"--version"],
                    stderr=subprocess.STDOUT).decode()
                if any(f"3.{n}" in v for n in range(9,20)):
                    return exe
            except: pass
    return sys.executable

def npm_install():
    nm = os.path.join(APP_DIR, "node_modules")
    if os.path.exists(nm):
        ok("Electron already installed")
        return True
    info("Installing Electron (first time, ~45 seconds)...")
    npm = shutil.which("npm")
    if not npm:
        err("npm not found — install Node.js from nodejs.org")
        return False
    r = subprocess.run([npm, "install"], cwd=APP_DIR,
                       capture_output=True, text=True)
    if r.returncode != 0:
        err(f"npm install failed:\n{r.stderr[:400]}")
        return False
    ok("Electron installed")
    return True

# ── WINDOWS ──────────────────────────────────────────────────────
def get_windows_desktop():
    """Find the real Desktop path — works even when OneDrive moves it."""
    # Method 1: Windows Shell API (most reliable)
    try:
        import ctypes, ctypes.wintypes
        buf = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0, None, 0, buf)
        if buf.value and os.path.exists(buf.value):
            return buf.value
    except: pass

    # Method 2: Windows Registry
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders")
        val, _ = winreg.QueryValueEx(key, "Desktop")
        winreg.CloseKey(key)
        if val and os.path.exists(val):
            return val
    except: pass

    # Method 3: PowerShell
    try:
        r = subprocess.run(
            ["powershell","-NoProfile","-Command",
             "[Environment]::GetFolderPath('Desktop')"],
            capture_output=True, text=True, timeout=5)
        path = r.stdout.strip()
        if path and os.path.exists(path):
            return path
    except: pass

    # Method 4: OneDrive Desktop (very common in Windows 11)
    onedrive = os.path.join(HOME, "OneDrive", "Desktop")
    if os.path.exists(onedrive):
        return onedrive

    # Method 5: Create standard path as last resort
    fallback = os.path.join(HOME, "Desktop")
    os.makedirs(fallback, exist_ok=True)
    return fallback

def install_windows(python):
    desktop = get_windows_desktop()
    print(f"     Desktop path: {desktop}")

    # 1. Unblock the VBS file so Windows stops warning about it
    vbs_src = os.path.join(KAI_DIR, "Kai.vbs")

    # Copy VBS to Desktop
    vbs_dst = os.path.join(desktop, "Kai.vbs")
    shutil.copy(vbs_src, vbs_dst)

    # Unblock it (removes the "downloaded from internet" flag)
    try:
        subprocess.run(
            ["powershell","-NoProfile","-Command",
             f"Unblock-File -Path '{vbs_dst}'"],
            capture_output=True, check=False
        )
        ok("Unblocked Kai.vbs (no more security warnings)")
    except: pass

    ok(f"Desktop launcher created: {vbs_dst}")

    # 2. Also create a proper .lnk shortcut pointing to the VBS
    lnk = os.path.join(desktop, "Kai.lnk")
    icon = os.path.join(APP_DIR, "assets", "icon.png")
    ps = f"""
$ws = New-Object -ComObject WScript.Shell
$s  = $ws.CreateShortcut('{lnk}')
$s.TargetPath       = 'wscript.exe'
$s.Arguments        = '"{vbs_dst}"'
$s.WorkingDirectory = '{KAI_DIR}'
$s.Description      = 'Kai - Your Personal AI Assistant'
$s.WindowStyle      = 7
$s.Save()
"""
    try:
        subprocess.run(["powershell","-NoProfile","-Command", ps],
                       capture_output=True, check=False)
        ok(f"Desktop shortcut created: {lnk}")
    except Exception as e:
        info(f"Shortcut creation skipped ({e}) — use Kai.vbs directly")

    # 3. Start menu shortcut
    start = os.path.join(
        os.environ.get("APPDATA",""),
        "Microsoft","Windows","Start Menu","Programs"
    )
    if os.path.exists(start):
        lnk2 = os.path.join(start, "Kai.lnk")
        ps2 = ps.replace(lnk, lnk2)
        try:
            subprocess.run(["powershell","-NoProfile","-Command", ps2],
                           capture_output=True, check=False)
            ok("Start menu entry added")
        except: pass

    # 4. Unblock the batch file too
    bat = os.path.join(KAI_DIR, "Launch Kai.bat")
    if os.path.exists(bat):
        try:
            subprocess.run(
                ["powershell","-NoProfile","-Command",
                 f"Unblock-File -Path '{bat}'"],
                capture_output=True, check=False
            )
            ok("Unblocked Launch Kai.bat")
        except: pass

    print(f"""
  How to launch Kai from now on:
    → Double-click 'Kai' on your Desktop
    → Or find 'Kai' in the Start Menu
    → Or double-click Kai.vbs in your kai folder

  When Kai is running:
    → A Kai icon appears in your system tray (bottom-right)
    → Close the window to hide it (it stays running in tray)
    → Right-click tray icon → Quit to fully exit
""")

# ── macOS ─────────────────────────────────────────────────────────
def install_mac(python):
    app_name = "Kai.app"
    app_dest = os.path.join(HOME, "Applications", app_name)
    os.makedirs(os.path.join(HOME, "Applications"), exist_ok=True)

    contents  = os.path.join(app_dest, "Contents")
    macos_dir = os.path.join(contents, "MacOS")
    res_dir   = os.path.join(contents, "Resources")
    os.makedirs(macos_dir, exist_ok=True)
    os.makedirs(res_dir,   exist_ok=True)

    plist = textwrap.dedent(f"""\
        <?xml version="1.0" encoding="UTF-8"?>
        <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
          "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
        <plist version="1.0"><dict>
          <key>CFBundleName</key><string>Kai</string>
          <key>CFBundleDisplayName</key><string>Kai</string>
          <key>CFBundleIdentifier</key><string>com.kai.assistant</string>
          <key>CFBundleVersion</key><string>2.0</string>
          <key>CFBundleExecutable</key><string>kai-launcher</string>
          <key>NSHighResolutionCapable</key><true/>
        </dict></plist>
    """)
    with open(os.path.join(contents, "Info.plist"), "w") as f:
        f.write(plist)

    icon_src = os.path.join(APP_DIR, "assets", "icon.png")
    if os.path.exists(icon_src):
        shutil.copy(icon_src, os.path.join(res_dir, "AppIcon.png"))

    launcher = os.path.join(macos_dir, "kai-launcher")
    with open(launcher, "w") as f:
        f.write(textwrap.dedent(f"""\
            #!/bin/bash
            cd "{KAI_DIR}"
            "{python}" "{os.path.join(KAI_DIR,'launch_kai.py')}" &
        """))
    os.chmod(launcher, 0o755)

    # Desktop alias
    desktop = os.path.join(HOME, "Desktop")
    alias   = os.path.join(desktop, "Kai.app")
    if os.path.exists(alias): shutil.rmtree(alias)
    try: os.symlink(app_dest, alias)
    except: pass

    ok(f"macOS app created: {app_dest}")
    ok("Desktop shortcut added")
    info("Also find Kai in ~/Applications or Spotlight (Cmd+Space → Kai)")

# ── LINUX ─────────────────────────────────────────────────────────
def install_linux(python):
    apps_dir = os.path.join(HOME, ".local", "share", "applications")
    os.makedirs(apps_dir, exist_ok=True)

    icon    = os.path.join(APP_DIR, "assets", "icon.png")
    launch  = os.path.join(KAI_DIR, "launch_kai.py")

    content = textwrap.dedent(f"""\
        [Desktop Entry]
        Version=1.0
        Type=Application
        Name=Kai
        Comment=Your Personal AI Assistant
        Exec=bash -c 'cd "{KAI_DIR}" && "{python}" "{launch}"'
        Icon={icon}
        Terminal=false
        StartupNotify=true
        Categories=Utility;
        StartupWMClass=kai-assistant
    """)

    df = os.path.join(apps_dir, "kai.desktop")
    with open(df, "w") as f: f.write(content)
    os.chmod(df, 0o755)

    desktop_dir = os.path.join(HOME, "Desktop")
    if os.path.exists(desktop_dir):
        dst = os.path.join(desktop_dir, "Kai.desktop")
        shutil.copy(df, dst)
        os.chmod(dst, 0o755)
        try:
            subprocess.run(["gio","set",dst,"metadata::trusted","true"],
                           capture_output=True)
        except: pass
        ok("Desktop shortcut created")

    try:
        subprocess.run(["update-desktop-database", apps_dir],
                       capture_output=True, check=False)
    except: pass
    ok("App menu entry added")

# ── MAIN ──────────────────────────────────────────────────────────
def main():
    print("""
\033[95m╔══════════════════════════════════════╗
║       KAI — Desktop Installer        ║
╚══════════════════════════════════════╝\033[0m
""")

    print("[1/3] Finding Python...")
    python = find_python()
    ok(f"Python: {python}")

    if PLATFORM != "Windows":
        if not shutil.which("node"):
            err("Node.js not found — install from nodejs.org")
            sys.exit(1)
        ok("Node.js found")

        print("\n[2/3] Installing Electron...")
        if not npm_install():
            sys.exit(1)
    else:
        print("\n[2/3] Checking Electron...")
        npm_install()  # best effort on Windows

    print(f"\n[3/3] Creating desktop shortcut ({PLATFORM})...")
    if   PLATFORM == "Windows": install_windows(python)
    elif PLATFORM == "Darwin":  install_mac(python)
    elif PLATFORM == "Linux":   install_linux(python)
    else:
        err(f"Unsupported platform: {PLATFORM}")
        sys.exit(1)

    print("\033[92m  Installation complete!\033[0m\n")

if __name__ == "__main__":
    main()
