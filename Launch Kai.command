#!/bin/bash
# Kai Launcher — macOS
# Double-click this, or drag it to your Dock.

KAI_DIR="$(cd "$(dirname "$0")" && pwd)"

# Find Python 3
PYTHON=""
for p in python3 python3.12 python3.11 python3.10 python3.9; do
    if command -v "$p" &>/dev/null; then
        PYTHON="$p"
        break
    fi
done

if [ -z "$PYTHON" ]; then
    osascript -e 'display alert "Kai — Python Not Found" message "Please install Python 3.9+ from python.org then try again." as critical'
    exit 1
fi

# Check Node.js for Electron
if ! command -v node &>/dev/null; then
    osascript -e 'display alert "Kai — Node.js Not Found" message "Please install Node.js from nodejs.org then try again." as critical'
    exit 1
fi

# Launch Kai
cd "$KAI_DIR"
"$PYTHON" launch_kai.py
