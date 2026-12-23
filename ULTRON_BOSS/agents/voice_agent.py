"""Specialist Voice Agent: honest dependency diagnostics, language toggle, and wake-word prep."""
from __future__ import annotations

import importlib.util

from agents.base_agent import BaseAgent
from core.models import AgentResult, AgentStatus, TaskRequest


def _is_module_available(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


class VoiceAgent(BaseAgent):
    """Manages STT/TTS readiness (Hindi & English) and future 'Hey ULTRON' wake word."""

    name = "voice"
    display_name = "Voice Agent"
    description = "Handles microphone input (STT), TTS (Hindi & English), and future wake word."
    phase_ready = 4

    def __init__(self, language: str = "en-IN", wake_word: str = "hey ultron") -> None:
        super().__init__()
        self.language = language
        self.wake_word = wake_word
        self.wake_word_enabled = False  # Phase 7 opt-in only.

    def get_capabilities(self) -> dict[str, bool]:
        return {
            "speech_recognition": _is_module_available("speech_recognition"),
            "pyttsx3_tts": _is_module_available("pyttsx3"),
            "vosk_offline_stt": _is_module_available("vosk"),
        }

    def handle(self, task: TaskRequest) -> AgentResult:
        self.status = AgentStatus.WORKING
        lowered = task.text.strip().lower()
        try:
            if "hindi" in lowered:
                self.language = "hi-IN"
                self.last_task_summary = "Language set: hi-IN"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message="[Voice Agent] Preferred voice language set to Hindi (hi-IN). Audio engine activates in Phase 4.",
                    task_id=task.task_id,
                    data={"language": self.language},
                )
            if "english" in lowered:
                self.language = "en-IN"
                self.last_task_summary = "Language set: en-IN"
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    message="[Voice Agent] Preferred voice language set to English (en-IN). Audio engine activates in Phase 4.",
                    task_id=task.task_id,
                    data={"language": self.language},
                )

            caps = self.get_capabilities()
            msg = (
                "[Voice Agent — Readiness Report]\n"
                f"• Language: {self.language}\n"
                f"• SpeechRecognition: {'INSTALLED' if caps['speech_recognition'] else 'Not installed (Phase 4)'}\n"
                f"• Offline TTS (pyttsx3): {'INSTALLED' if caps['pyttsx3_tts'] else 'Not installed (Phase 4)'}\n"
                f"• Offline STT (Vosk): {'INSTALLED' if caps['vosk_offline_stt'] else 'Not installed (optional)'}\n"
                f"• Wake Word ('{self.wake_word}'): DISABLED (Phase 7)\n"
                "• Privacy: No audio is being recorded or transmitted."
            )
            self.last_task_summary = f"Ready ({self.language}, mic off)"
            return AgentResult(agent_name=self.name, success=True, message=msg, task_id=task.task_id, data=caps)
        finally:
            self.status = AgentStatus.IDLE
