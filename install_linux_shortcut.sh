#!/bin/bash
# Kai Launcher — Linux
# Run this script once to install Kai to your applications menu.

KAI_DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP_FILE="$HOME/.local/share/applications/kai.desktop"

cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Kai
Comment=Your Personal AI Assistant
Exec=bash -c "cd '$KAI_DIR' && python3 launch_kai.py"
Icon=$KAI_DIR/app/assets/icon.png
Terminal=false
Categories=Utility;AI;
StartupWMClass=kai-assistant
EOF

chmod +x "$DESKTOP_FILE"
echo "Kai has been added to your applications menu."
echo "You can also double-click 'launch_kai.sh' to start it directly."

# Also create a direct launch script
cat > "$KAI_DIR/launch_kai.sh" << 'LAUNCH'
#!/bin/bash
KAI_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$KAI_DIR"
python3 launch_kai.py
LAUNCH

chmod +x "$KAI_DIR/launch_kai.sh"
echo "Done. Launch Kai from your app menu or run: ./launch_kai.sh"
