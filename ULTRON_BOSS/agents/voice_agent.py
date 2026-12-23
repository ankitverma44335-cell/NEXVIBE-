"""Specialist Voice Agent wired to Phase 4 SpeechEngine and Phase 7 WakeWordDetector."""
from __future__ import annotations

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, TaskRequest
from voice.speech_engine import SpeechEngine
from voice.wake_word import WakeWordDetector


class VoiceAgent(BaseAgent):
    """Manages STT/TTS (Hindi & English) and opt-in 'Hey ULTRON' wake word."""

    name = "voice"
    display_name = "Voice Agent"
    description = "Handles microphone input (STT), TTS (Hindi & English), and future wake word."
    phase_ready = 4

    def __init__(self, language: str = "en-IN", wake_word: str = "hey ultron") -> None:
        super().__init__()
        self.engine = SpeechEngine(language=language)
        self.wake_detector = WakeWordDetector(phrase=wake_word)

    @property
    def language(self) -> str:
        return self.engine.language

    def get_capabilities(self) -> dict[str, bool]:
        return self.engine.capabilities()

    def listen_once(self) -> tuple[bool, str]:
        res = self.engine.listen_once()
        if res.success:
            self.last_task_summary = f"Heard: {res.text[:16]}"
            return True, res.text
        self.last_task_summary = "Mic deps missing"
        return False, res.error

    def speak(self, text: str) -> tuple[bool, str]:
        res = self.engine.speak(text)
        return (res.success, res.text if res.success else res.error)

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        lowered = task.text.strip().lower()
        try:
            if "hindi" in lowered:
                self.engine.set_language("hi-IN")
                self.last_task_summary = "Language set: hi-IN"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message="[Voice Agent] Language set to Hindi (hi-IN).",
                    task_id=task.task_id,
                    data={"language": self.language},
                )
            if "english" in lowered:
                self.engine.set_language("en-IN")
                self.last_task_summary = "Language set: en-IN"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message="[Voice Agent] Language set to English (en-IN).",
                    task_id=task.task_id,
                    data={"language": self.language},
                )
            if "wake" in lowered and ("on" in lowered or "enable" in lowered):
                ok, msg = self.wake_detector.start()
                self.last_task_summary = "Wake word ON" if ok else "Wake deps missing"
                return AgentResult(agent_name=self.name, success=ok, message=f"[Voice Agent] {msg}", task_id=task.task_id)
            if "wake" in lowered and ("off" in lowered or "disable" in lowered):
                self.wake_detector.stop()
                self.last_task_summary = "Wake word OFF"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message="[Voice Agent] Wake word disabled. Microphone privacy restored.",
                    task_id=task.task_id,
                )

            caps = self.get_capabilities()
            wake_status = self.wake_detector.get_status()
            msg = (
                "[Voice Agent — Readiness Report]\n"
                f"• Language: {self.language}\n"
                f"• SpeechRecognition (STT): {'INSTALLED' if caps['stt_speech_recognition'] else 'Not installed (pip install SpeechRecognition PyAudio)'}\n"
                f"• Offline TTS (pyttsx3): {'INSTALLED' if caps['tts_pyttsx3'] else 'Not installed (pip install pyttsx3)'}\n"
                f"• Offline STT (Vosk): {'INSTALLED' if caps['offline_vosk'] else 'Not installed (optional)'}\n"
                f"• Wake Word ('{wake_status.phrase}'): {wake_status.status_text}\n"
                "• Privacy: No audio is being recorded or transmitted."
            )
            self.last_task_summary = f"Ready ({self.language}, mic off)"
            return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id, data=caps)
        finally:
            self.status = AgentStatus.IDLE
