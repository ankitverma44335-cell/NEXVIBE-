"""Provider-independent AI brain interface (Offline default, optional Gemini & Ollama)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from config.settings import Settings


class AIProvider(ABC):
    """Abstract interface so ULTRON BOSS never depends on a single AI vendor."""

    name: str = "base"

    @abstractmethod
    def is_connected(self) -> bool:
        """Return True only when a live AI model is actually configured and reachable."""

    @abstractmethod
    def generate_reply(self, prompt: str, context: str = "") -> str:
        """Return a natural-language response for the user."""


class OfflineRuleProvider(AIProvider):
    """Zero-cost built-in brain that works without API keys or internet."""

    name = "offline"

    def is_connected(self) -> bool:
        return True

    def generate_reply(self, prompt: str, context: str = "") -> str:
        cleaned = prompt.strip().lower()
        if any(g in cleaned for g in ("hello", "hi", "hey", "namaste", "good morning", "good evening")):
            return (
                "Greetings. I am ULTRON BOSS, operating in Offline Local Mode (₹0 cost). "
                "All 6 specialist agents are registered. Type 'help' to see what I can do."
            )
        if "help" in cleaned or "commands" in cleaned or "what can you do" in cleaned:
            return (
                "Phase 1 Commands Available:\n"
                "• status — Show AI brain, RAM & agent status\n"
                "• agents — List all 6 specialist agents\n"
                "• history — Show recent tasks from SQLite\n"
                "• open <app> — Route to System Control Agent (safe preview in Phase 1)\n"
                "• code / python ... — Route to Coding Agent\n"
                "• search ... — Route to Research Agent\n"
                "• file / folder ... — Route to File Management Agent\n"
                "• voice / listen — Route to Voice Agent\n"
                "• security / audit — Route to Security Agent\n"
                "• clear — Clear chat window"
            )
        if "who are you" in cleaned or "your name" in cleaned:
            return (
                "I am ULTRON BOSS — your lightweight, modular personal desktop AI assistant "
                "designed for Windows 11 (4 GB RAM, local-first, ₹0 budget)."
            )
        return (
            "I received your message in Offline Local Mode (no cloud AI API key configured). "
            "In Phase 1, I can route commands to my specialist agents and log tasks locally. "
            "Configure an optional free GEMINI_API_KEY in .env for Phase 5 conversational AI, "
            "or type 'help' to inspect active commands."
        )


class GeminiProviderStub(AIProvider):
    """Placeholder adapter for optional Gemini Free Tier integration (Phase 5)."""

    name = "gemini"

    def __init__(self, api_key: str, model: str) -> None:
        self._api_key = api_key.strip()
        self._model = model

    def is_connected(self) -> bool:
        return False  # Phase 5 will enable live Gemini verification.

    def generate_reply(self, prompt: str, context: str = "") -> str:
        if not self._api_key:
            return "Gemini API key is not configured. Add GEMINI_API_KEY to .env to enable Phase 5 cloud AI."
        return (
            f"Gemini provider ({self._model}) key detected, but live cloud calls are scheduled for Phase 5. "
            "No external request was sent."
        )


class OllamaProviderStub(AIProvider):
    """Placeholder adapter for optional local Ollama integration (Phase 5)."""

    name = "ollama"

    def __init__(self, base_url: str, model: str) -> None:
        self._base_url = base_url
        self._model = model

    def is_connected(self) -> bool:
        return False

    def generate_reply(self, prompt: str, context: str = "") -> str:
        return (
            f"Ollama local adapter ({self._model} @ {self._base_url}) is prepared for Phase 5 "
            "and is not connected. On 4 GB RAM, Offline Mode or optional cloud AI is recommended."
        )


def build_ai_provider(settings: Settings) -> AIProvider:
    """Create the configured AI provider without crashing when keys are missing."""
    if settings.ai_provider == "gemini" and settings.has_cloud_key:
        return GeminiProviderStub(settings.gemini_api_key, settings.gemini_model)
    if settings.ai_provider == "ollama":
        return OllamaProviderStub(settings.ollama_base_url, settings.ollama_model)
    return OfflineRuleProvider()
