"""Provider-independent AI brain interface (Offline default, live optional Gemini & Ollama).

Uses Python's built-in urllib.request so zero extra HTTP packages are needed on 4 GB RAM.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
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
                "Greetings, Boss. I am ULTRON BOSS, operating in Offline Local Mode (₹0 cost). "
                "All 6 specialist agents are active. Type 'help' to see available commands."
            )
        if "help" in cleaned or "commands" in cleaned or "what can you do" in cleaned:
            return (
                "ULTRON BOSS Commands:\n"
                "• status — System, RAM, AI & agent summary\n"
                "• agents — List all 6 specialist agents\n"
                "• history — Recent tasks from SQLite\n"
                "• approvals / approve <ID> / deny <ID> — Boss approval queue\n"
                "• Create a Python calculator / create script demo.py / list projects\n"
                "• create file notes.txt with Hi / read file notes.txt / find file notes\n"
                "• open Notepad / open YouTube (allow-listed safe apps & sites)\n"
                "• search <topic> (local offline notes; never invents web links)\n"
                "• voice status / switch voice to hindi / switch voice to english\n"
                "• security audit log — Masked audit events\n"
                "• startup status — Opt-in Windows auto-start status\n"
                "• clear — Clear chat console"
            )
        if "who are you" in cleaned or "your name" in cleaned:
            return (
                "I am ULTRON BOSS — your lightweight, modular personal desktop AI assistant "
                "built for Windows 11 (4 GB RAM, local-first, ₹0 budget)."
            )
        return (
            "Received in Offline Local Mode (₹0, no API key required). "
            "Set ULTRON_AI_PROVIDER=gemini with a free GEMINI_API_KEY in .env for cloud replies, "
            "or type 'help' to view all active specialist commands."
        )


class GeminiProvider(AIProvider):
    """Optional Google Gemini Free Tier adapter using stdlib urllib (zero extra install)."""

    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash", timeout: int = 12) -> None:
        self._api_key = api_key.strip()
        self._model = model.strip() or "gemini-2.0-flash"
        self._timeout = timeout

    def is_connected(self) -> bool:
        return bool(self._api_key)

    def generate_reply(self, prompt: str, context: str = "") -> str:
        if not self._api_key:
            return "Gemini API key is not configured. Add GEMINI_API_KEY to your local .env file."

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._model}:generateContent?key={self._api_key}"
        )
        full_prompt = f"{context}\n\nUser: {prompt}".strip() if context else prompt
        payload = json.dumps(
            {"contents": [{"parts": [{"text": full_prompt}]}]}
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            candidates = data.get("candidates") or []
            if candidates:
                parts = candidates[0].get("content", {}).get("parts") or []
                if parts and "text" in parts[0]:
                    return str(parts[0]["text"]).strip()
            return "Gemini returned an empty response."
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                return (
                    "Gemini free-tier quota exhausted (HTTP 429). "
                    "Please wait and retry, or switch ULTRON_AI_PROVIDER=offline in .env."
                )
            if exc.code in (401, 403):
                return "Gemini API authentication failed. Check GEMINI_API_KEY in your local .env file."
            return f"Gemini HTTP error ({exc.code}). No response received."
        except urllib.error.URLError:
            return "Could not reach Gemini API (check internet connection). Falling back gracefully."
        except Exception as exc:
            return f"Gemini error: {exc}"


class OllamaProvider(AIProvider):
    """Optional local Ollama adapter using stdlib urllib (never required on 4 GB RAM)."""

    name = "ollama"

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2:1b", timeout: int = 8) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout

    def is_connected(self) -> bool:
        try:
            req = urllib.request.Request(f"{self._base_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=2) as resp:
                return resp.status == 200
        except Exception:
            return False

    def generate_reply(self, prompt: str, context: str = "") -> str:
        payload = json.dumps(
            {"model": self._model, "prompt": prompt, "stream": False}
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self._base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = str(data.get("response", "")).strip()
            return text or "Ollama returned an empty response."
        except Exception:
            return (
                f"Ollama is not reachable at {self._base_url} (model={self._model}). "
                "Start Ollama locally or switch ULTRON_AI_PROVIDER=offline."
            )


# Backward-compatible aliases from Phase 1 tests
GeminiProviderStub = GeminiProvider
OllamaProviderStub = OllamaProvider


def build_ai_provider(settings: Settings) -> AIProvider:
    """Create the configured AI provider without crashing when keys are missing."""
    if settings.ai_provider == "gemini" and settings.has_cloud_key:
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model)
    if settings.ai_provider == "ollama":
        return OllamaProvider(settings.ollama_base_url, settings.ollama_model)
    return OfflineRuleProvider()
