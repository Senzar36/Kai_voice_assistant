"""
KAI Voice Output
Converts text to speech.
- If ELEVENLABS_API_KEY is set: uses ElevenLabs (natural, human-like voice)
- Otherwise: uses pyttsx3 (free, fully offline)
"""

import config

def speak(text: str):
    """Speak the given text aloud."""
    if not text or not text.strip():
        return

    # Try ElevenLabs first (high quality)
    if config.ELEVENLABS_API_KEY and config.ELEVENLABS_API_KEY != "":
        if _speak_elevenlabs(text):
            return

    # Fallback to pyttsx3 (offline)
    _speak_pyttsx3(text)

def _speak_elevenlabs(text: str) -> bool:
    """Use ElevenLabs API for natural voice. Returns True on success."""
    try:
        import requests
        import io

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{config.ELEVENLABS_VOICE_ID}"
        headers = {
            "xi-api-key": config.ELEVENLABS_API_KEY,
            "Content-Type": "application/json"
        }
        payload = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.6,
                "similarity_boost": 0.8
            }
        }

        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            _play_audio_bytes(response.content)
            return True
        return False
    except Exception as e:
        print(f"[KAI TTS] ElevenLabs failed: {e}. Falling back to pyttsx3.")
        return False

def _play_audio_bytes(audio_bytes: bytes):
    """Play raw MP3 bytes from ElevenLabs."""
    try:
        import pygame
        import io
        pygame.mixer.init()
        sound = pygame.mixer.Sound(io.BytesIO(audio_bytes))
        sound.play()
        import time
        while pygame.mixer.get_busy():
            time.sleep(0.1)
    except ImportError:
        # Try playsound if pygame not available
        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(audio_bytes)
            tmp = f.name
        try:
            import playsound
            playsound.playsound(tmp)
        except Exception:
            os.system(f"mpg123 {tmp} 2>/dev/null || afplay {tmp} 2>/dev/null")
        finally:
            os.unlink(tmp)

def _speak_pyttsx3(text: str):
    """Offline TTS using pyttsx3."""
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty('rate', config.TTS_RATE)
        engine.setProperty('volume', config.TTS_VOLUME)

        # Try to find a good voice
        voices = engine.getProperty('voices')
        for voice in voices:
            if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                engine.setProperty('voice', voice.id)
                break

        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"[KAI TTS ERROR] {e}")
        # Last resort: print to console
        print(f"[KAI SPEAKS] {text}")
