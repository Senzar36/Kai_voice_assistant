"""
KAI WebSocket Server
Bridges the Electron desktop UI to the Python AI/voice backend.
The UI connects here to send commands and receive responses in real-time.
"""

import asyncio
import json
import threading
import sys
import os

# Add kai directory to path
sys.path.insert(0, os.path.dirname(__file__))

import config
import ollama_manager
from brain import KaiBrain
from app_controller import AppController
from code_agent import CodeAgent
from file_manager import FileManager
from permission_guard import PermissionGuard
from voice_in import listen as voice_listen
from voice_out import speak as voice_speak

try:
    import websockets
except ImportError:
    print("[KAI SERVER] websockets not installed. Run: pip install websockets")
    sys.exit(1)

# ── Global state ────────────────────────────────────────────
connected_clients = set()
conversation_history = []
kai_brain = None
is_listening = False
listen_thread = None
_loop = None  # asyncio event loop captured at startup

# ── Init AI modules ─────────────────────────────────────────
def init_modules():
    global kai_brain
    guard = PermissionGuard()
    file_mgr = FileManager(guard)
    app_ctrl = AppController()
    code_agent = CodeAgent()
    kai_brain = KaiBrain(app_ctrl, file_mgr, code_agent, guard)
    print("[KAI SERVER] Modules initialized.")

# ── Broadcast to all connected UI clients ────────────────────
async def broadcast(message: dict):
    if connected_clients:
        data = json.dumps(message)
        await asyncio.gather(*[c.send(data) for c in connected_clients], return_exceptions=True)

def broadcast_sync(message: dict):
    """Thread-safe broadcast from any thread into the asyncio event loop."""
    global _loop
    if _loop is None or not _loop.is_running():
        return
    try:
        asyncio.run_coroutine_threadsafe(broadcast(message), _loop)
    except Exception as e:
        print(f"[KAI SERVER] Broadcast error: {e}")

# ── Permission handler (called from permission_guard) ─────────
def handle_permission_request(path: str, action: str) -> bool:
    """Send a permission request to the UI and wait for response."""
    import queue
    response_queue = queue.Queue()

    broadcast_sync({
        "type": "permission_request",
        "path": path,
        "action": action,
    })

    # Wait up to 30 seconds for the user to respond via UI
    try:
        granted = response_queue.get(timeout=30)
        return granted
    except queue.Empty:
        return False

# ── Voice listening thread ────────────────────────────────────
def start_listening_loop(loop):
    """Run the voice listening loop in a background thread."""
    global is_listening

    broadcast_sync({"type": "status", "value": "listening"})

    while is_listening:
        try:
            text = voice_listen()
            if not text or not text.strip():
                continue

            user_text = text.strip()

            # Exit commands
            if any(p in user_text.lower() for p in ["shutdown kai", "goodbye kai", "exit kai", "quit kai"]):
                broadcast_sync({"type": "status", "value": "offline"})
                broadcast_sync({"type": "message", "role": "system", "text": "Kai is shutting down..."})
                voice_speak(f"Shutting down. Always a pleasure, {config.USER_CALLNAME}.")
                os._exit(0)

            # Show user message in UI
            broadcast_sync({"type": "message", "role": "user", "text": user_text})
            broadcast_sync({"type": "status", "value": "thinking"})

            # Get AI response
            response = kai_brain.process(user_text, conversation_history)

            # Update history
            conversation_history.append({"role": "user", "content": user_text})
            conversation_history.append({"role": "assistant", "content": response})
            if len(conversation_history) > 40:
                conversation_history[:] = conversation_history[-40:]

            # Send response to UI and speak it
            broadcast_sync({"type": "message", "role": "assistant", "text": response})
            broadcast_sync({"type": "status", "value": "speaking"})
            voice_speak(response)
            broadcast_sync({"type": "status", "value": "listening"})

        except Exception as e:
            print(f"[KAI VOICE LOOP] Error: {e}")
            broadcast_sync({"type": "status", "value": "listening"})

# ── Text message handler (from UI text input) ─────────────────
async def handle_text_message(text: str):
    """Process a text message sent from the UI."""
    broadcast_sync({"type": "message", "role": "user", "text": text})
    await broadcast({"type": "status", "value": "thinking"})

    def process():
        response = kai_brain.process(text, conversation_history)
        conversation_history.append({"role": "user", "content": text})
        conversation_history.append({"role": "assistant", "content": response})
        if len(conversation_history) > 40:
            conversation_history[:] = conversation_history[-40:]
        broadcast_sync({"type": "message", "role": "assistant", "text": response})
        broadcast_sync({"type": "status", "value": "speaking"})
        voice_speak(response)
        broadcast_sync({"type": "status", "value": "listening"})

    threading.Thread(target=process, daemon=True).start()

# ── WebSocket connection handler ───────────────────────────────
async def handler(websocket):
    global is_listening, listen_thread

    connected_clients.add(websocket)
    print(f"[KAI SERVER] UI connected. Clients: {len(connected_clients)}")

    # Send initial state
    await websocket.send(json.dumps({
        "type": "init",
        "model": config.OLLAMA_MODEL,
        "name": config.USER_CALLNAME,
        "status": "listening" if is_listening else "ready"
    }))

    try:
        async for raw in websocket:
            try:
                msg = json.loads(raw)
                mtype = msg.get("type")

                if mtype == "start_voice":
                    if not is_listening:
                        is_listening = True
                        listen_thread = threading.Thread(
                            target=start_listening_loop,
                            args=(asyncio.get_event_loop(),),
                            daemon=True
                        )
                        listen_thread.start()
                        await websocket.send(json.dumps({"type": "status", "value": "listening"}))

                elif mtype == "stop_voice":
                    is_listening = False
                    await websocket.send(json.dumps({"type": "status", "value": "ready"}))

                elif mtype == "text_message":
                    await handle_text_message(msg.get("text", ""))

                elif mtype == "permission_response":
                    # UI answered a permission request
                    pass  # handled via queue in permission_guard

                elif mtype == "clear_history":
                    conversation_history.clear()
                    await websocket.send(json.dumps({"type": "history_cleared"}))

            except json.JSONDecodeError:
                pass

    except Exception as e:
        print(f"[KAI SERVER] Client disconnected: {e}")
    finally:
        connected_clients.discard(websocket)

# ── Main ───────────────────────────────────────────────────────
async def main():
    print("[KAI SERVER] Starting WebSocket server on ws://localhost:8765")
    async with websockets.serve(handler, "localhost", 8765):
        await asyncio.Future()  # run forever

def run():
    """Entry point called from launch_kai.py"""
    global _loop
    print("[KAI SERVER] Initializing modules...")
    init_modules()
    print("[KAI SERVER] Ready. Waiting for UI connection...")
    _loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_loop)
    _loop.run_until_complete(main())

if __name__ == "__main__":
    run()
