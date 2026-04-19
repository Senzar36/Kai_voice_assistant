#!/usr/bin/env python3
"""
KAI — Your Personal AI Assistant
Main entry point. Run this file to start Kai.

Usage:
    python main.py
"""

import sys
import time
import threading

def check_dependencies():
    """Check that all required packages are installed."""
    missing = []
    required = [
        ("websockets", "websockets"),
        ("whisper", "openai-whisper"),
        ("sounddevice", "sounddevice"),
        ("numpy", "numpy"),
        ("pyttsx3", "pyttsx3"),
    ]
    optional = [
        ("pyautogui", "pyautogui"),
        ("psutil", "psutil"),
        ("requests", "requests"),
    ]

    for module, package in required:
        try:
            __import__(module)
        except ImportError:
            missing.append(package)

    if missing:
        print("\n[KAI] Missing required packages. Please install them:")
        print(f"\n    pip install {' '.join(missing)}\n")
        sys.exit(1)

    for module, package in optional:
        try:
            __import__(module)
        except ImportError:
            print(f"[KAI] Optional package '{package}' not installed. Some features disabled.")

def check_api_key():
    """Auto-start Ollama if not already running."""
    import ollama_manager, config
    if not ollama_manager.is_running():
        print("[KAI] Ollama not running — starting automatically...")
        ok = ollama_manager.start()
        if not ok:
            print("\n[KAI] Could not start Ollama.")
            print("  Install from: https://ollama.com")
            print(f"  Then run:     ollama pull {config.OLLAMA_MODEL}\n")
            sys.exit(1)
    print("[KAI] Ollama ready.")

def main():
    print("\n[KAI] Checking dependencies...")
    check_dependencies()
    check_api_key()

    # Import after dependency check
    from voice_out import speak
    from voice_in import listen
    from brain import KaiBrain
    from app_controller import AppController
    from code_agent import CodeAgent
    from file_manager import FileManager
    from permission_guard import PermissionGuard
    from display import KaiDisplay
    import config

    # Initialize modules
    print("[KAI] Initializing systems...")
    guard = PermissionGuard()
    file_mgr = FileManager(guard)
    app_ctrl = AppController()
    code_agent = CodeAgent()
    brain = KaiBrain(app_ctrl, file_mgr, code_agent, guard)

    # Start display
    display = KaiDisplay()
    display_thread = threading.Thread(target=display.run, daemon=True)
    display_thread.start()

    time.sleep(0.5)
    speak(f"Kai online. All systems ready. How can I help you today, {config.USER_CALLNAME}?")
    display.set_status("Ready")

    conversation_history = []

    print("\n")  # Space after the HUD header

    while True:
        try:
            display.set_status("Listening")
            user_input = listen()

            if not user_input or not user_input.strip():
                continue

            user_text = user_input.strip()
            print(f"\n\n[YOU] {user_text}")

            # Exit commands
            if any(phrase in user_text.lower() for phrase in [
                "shutdown kai", "goodbye kai", "exit kai", "quit kai",
                "turn off kai", "go to sleep kai"
            ]):
                speak(f"Shutting down. Always a pleasure, {config.USER_CALLNAME}. Goodbye.")
                display.set_status("Offline")
                time.sleep(2)
                sys.exit(0)

            # Process with brain
            display.set_status("Thinking")
            response = brain.process(user_text, conversation_history)

            print(f"\n[KAI] {response}\n")
            display.set_status("Speaking")
            speak(response)

            # Update conversation history
            conversation_history.append({"role": "user", "content": user_text})
            conversation_history.append({"role": "assistant", "content": response})

            # Keep last 20 exchanges (40 messages)
            if len(conversation_history) > 40:
                conversation_history = conversation_history[-40:]

        except KeyboardInterrupt:
            print("\n\n[KAI] Ctrl+C detected. Shutting down...")
            speak("Shutting down. Goodbye, Boss.")
            display.stop()
            sys.exit(0)
        except Exception as e:
            print(f"\n[KAI ERROR] {e}")
            try:
                speak("I hit an unexpected error, Boss. Check the terminal for details.")
            except Exception:
                pass

if __name__ == "__main__":
    main()
