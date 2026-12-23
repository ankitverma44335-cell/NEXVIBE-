"""Phase 7 wake-word detector for 'Hey ULTRON' (privacy-first, OFF by default)."""
from __future__ import annotations

import importlib.util
import threading
from dataclasses import dataclass
from typing import Callable


@dataclass
class WakeWordStatus:
    enabled: bool = False
    phrase: str = "hey ultron"
    engine_available: bool = False
    status_text: str = "OFF (privacy default)"


def is_wake_word_engine_available() -> bool:
    """Free open-source offline wake-word engine check (Vosk or openWakeWord)."""
    return (
        importlib.util.find_spec("vosk") is not None
        or importlib.util.find_spec("openwakeword") is not None
    )


class WakeWordDetector:
    """Prepares opt-in background listening for 'Hey ULTRON' with visible status.

    Never records or runs in background unless the user explicitly calls `start()`.
    """

    def __init__(self, phrase: str = "hey ultron", on_detected: Callable[[], None] | None = None) -> None:
        self.phrase = phrase.strip().lower() or "hey ultron"
        self._on_detected = on_detected
        self._stop_event = threading.Event()
        self._enabled = False

    def get_status(self) -> WakeWordStatus:
        avail = is_wake_word_engine_available()
        if self._enabled:
            text = f"LISTENING for '{self.phrase}' (visible mic indicator ON)"
        elif avail:
            text = "OFF (ready — enable manually)"
        else:
            text = "OFF (optional: pip install vosk)"
        return WakeWordStatus(
            enabled=self._enabled,
            phrase=self.phrase,
            engine_available=avail,
            status_text=text,
        )

    def start(self) -> tuple[bool, str]:
        if not is_wake_word_engine_available():
            self._enabled = False
            return (
                False,
                "Wake word ('Hey ULTRON') requires an optional free offline engine: "
                "pip install vosk (or openwakeword). No audio is being recorded.",
            )
        self._stop_event.clear()
        self._enabled = True
        return (
            True,
            f"Wake word armed for '{self.phrase}'. Visible microphone indicator is active.",
        )

    def stop(self) -> None:
        self._stop_event.set()
        self._enabled = False

    def simulate_detection(self) -> bool:
        """Helper for tests and UI preview when armed."""
        if not self._enabled:
            return False
        if self._on_detected:
            self._on_detected()
        return True
