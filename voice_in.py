"""
KAI Voice Input
Converts microphone audio to text using OpenAI Whisper (runs fully offline).
"""

import numpy as np
import config

_model = None

def _load_model():
    global _model
    if _model is None:
        print(f"[KAI] Loading Whisper model '{config.WHISPER_MODEL}'... (first time may take a minute)")
        import whisper
        _model = whisper.load_model(config.WHISPER_MODEL)
        print("[KAI] Whisper model ready.")
    return _model

def listen(duration: int = None) -> str:
    """
    Record audio from the microphone and transcribe it.
    Returns the transcribed text string.
    """
    import sounddevice as sd

    duration = duration or config.LISTEN_DURATION
    model = _load_model()

    print(f"[KAI] 🎙  Listening for {duration}s...")

    try:
        audio = sd.rec(
            int(duration * config.SAMPLE_RATE),
            samplerate=config.SAMPLE_RATE,
            channels=1,
            dtype='float32'
        )
        sd.wait()
        audio_np = np.squeeze(audio)

        # Skip if audio is basically silence
        if np.abs(audio_np).max() < 0.01:
            return ""

        result = model.transcribe(audio_np, fp16=False, language="en")
        text = result["text"].strip()
        return text

    except Exception as e:
        print(f"[KAI VOICE IN ERROR] {e}")
        return ""

def is_wake_word(text: str) -> bool:
    """Check if the text contains the wake word 'Hey Kai'."""
    return "hey kai" in text.lower() or "kai" in text.lower()

def listen_for_yesno() -> bool:
    """
    Listen for a yes/no permission answer.
    Returns True for yes, False for no.
    """
    response = listen(duration=4)
    yes_words = ["yes", "yeah", "sure", "go ahead", "okay", "ok", "do it", "proceed", "yep", "absolutely"]
    no_words = ["no", "nope", "stop", "don't", "cancel", "abort", "negative"]
    
    text = response.lower()
    if any(w in text for w in yes_words):
        return True
    if any(w in text for w in no_words):
        return False
    # Default to no if unclear (safety first)
    return False
