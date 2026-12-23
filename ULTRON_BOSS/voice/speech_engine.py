"""Phase 4 Voice Engine: optional free STT (Hindi/English) and offline TTS (pyttsx3)."""
from __future__ import annotations

import importlib.util
from dataclasses import dataclass


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


@dataclass(frozen=True)
class VoiceResult:
    success: bool
    text: str
    error: str = ""


class SpeechEngine:
    """Privacy-first wrapper around SpeechRecognition (STT) and pyttsx3 (TTS).

    - Never records audio in the background without an explicit call to `listen_once()`.
    - Gracefully reports missing optional packages instead of crashing.
    """

    def __init__(self, language: str = "en-IN") -> None:
        self.language = language  # Supports "en-IN" (English India) and "hi-IN" (Hindi)

    def capabilities(self) -> dict[str, bool]:
        return {
            "stt_speech_recognition": _has_module("speech_recognition"),
            "tts_pyttsx3": _has_module("pyttsx3"),
            "offline_vosk": _has_module("vosk"),
        }

    def set_language(self, lang: str) -> None:
        normalized = lang.strip().lower()
        if "hi" in normalized:
            self.language = "hi-IN"
        else:
            self.language = "en-IN"

    def speak(self, text: str) -> VoiceResult:
        """Speak text offline using Windows SAPI5 / system TTS via pyttsx3."""
        cleaned = text.strip()
        if not cleaned:
            return VoiceResult(False, "", "Empty text.")

        if not _has_module("pyttsx3"):
            return VoiceResult(
                False,
                "",
                "Offline TTS requires optional package: pip install pyttsx3",
            )

        try:
            import pyttsx3  # type: ignore[import-not-found]

            engine = pyttsx3.init()
            engine.setProperty("rate", 172)
            # Pick a matching voice when available
            for voice in engine.getProperty("voices") or []:
                v_name = str(getattr(voice, "name", "")).lower()
                if self.language == "hi-IN" and "hindi" in v_name:
                    engine.setProperty("voice", voice.id)
                    break
            engine.say(cleaned[:300])
            engine.runAndWait()
            return VoiceResult(True, cleaned[:300])
        except Exception as exc:
            return VoiceResult(False, "", f"TTS error: {exc}")

    def listen_once(self, timeout: int = 5, phrase_time_limit: int = 8) -> VoiceResult:
        """Capture a single voice command after explicit user button press."""
        if not _has_module("speech_recognition"):
            return VoiceResult(
                False,
                "",
                "Voice input requires optional free packages: pip install SpeechRecognition PyAudio",
            )

        try:
            import speech_recognition as sr  # type: ignore[import-not-found]

            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            transcript = recognizer.recognize_google(audio, language=self.language)
            return VoiceResult(True, str(transcript))
        except Exception as exc:
            return VoiceResult(False, "", f"Could not recognize speech: {exc}")
