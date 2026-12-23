# ULTRON BOSS — Personal Desktop AI Assistant

A lightweight, modular, local-first personal desktop AI assistant built for **Windows 11 (64-bit), 4 GB RAM, ₹0 budget**.

> **Design Principle:** Zero mandatory paid APIs. Works out of the box using Python's built-in standard library (`tkinter`, `sqlite3`, `logging`, `threading`). Cloud AI (Google Gemini free tier) and local LLMs (Ollama) are optional plug-ins.

---

## Architecture Overview

```text
ULTRON_BOSS/
├── main.py                  # Application entry point (--headless flag supported)
├── requirements.txt         # Minimal free/optional dependencies
├── .env.example             # Optional API keys & settings template
├── .gitignore               # Protects .env, logs, and local DB
├── README.md                # Setup, usage, and phase checklist
├── config/
│   └── settings.py          # Environment & runtime configuration
├── core/
│   ├── models.py            # Shared dataclasses (Task, AgentResult, Message)
│   ├── llm_provider.py      # Provider-independent AI interface (Offline / Gemini / Ollama)
│   ├── permission_manager.py# Security gate for risky actions
│   ├── agent_manager.py     # Specialist agent registry & lifecycle
│   ├── task_router.py       # Command intent routing
│   └── master_agent.py      # ULTRON BOSS central brain
├── agents/
│   ├── base_agent.py        # Abstract base class for all agents
│   ├── coding_agent.py      # Code generation, testing, file edits
│   ├── voice_agent.py       # STT/TTS (Hindi & English) + future wake word
│   ├── system_agent.py      # Safe Windows app & system controls
│   ├── research_agent.py    # Approved search provider summaries
│   ├── file_agent.py        # File organization with safety checks
│   └── security_agent.py    # Permission checks, secret protection, audit log
├── voice/                   # Voice engine adapters (Phase 4 & 7)
├── desktop/
│   ├── theme.py             # Dark futuristic color & font palette
│   └── app.py               # Lightweight Tkinter desktop UI (~30 MB RAM)
├── database/
│   └── db.py                # Local SQLite task history & activity log
├── logs/                    # Rotating local application logs
└── tests/
    └── test_phase1.py       # Automated unit tests
```

---

## Why Tkinter Instead of PySide6?

On a **4 GB RAM Windows 11** PC:
- **Tkinter** ships with Python (**0 MB** extra download, **~25–40 MB** idle RAM, instant launch).
- **PySide6** downloads **~250–300 MB** and uses **~120–180 MB** idle RAM.

The UI is decoupled from `core/`, so a PySide6 or web frontend can be added later without changing agent logic.

---

## Quick Start (Windows 11)

1. Install **Python 3.11 or 3.12 (64-bit)** from python.org (check *"Add Python to PATH"*).
2. Open PowerShell inside the `ULTRON_BOSS` folder:
   ```powershell
   copy .env.example .env
   python main.py
   ```
   *(No extra `pip install` is required for Phase 1!)*
3. **Phone + Laptop Web HUD (3D Hologram PWA — works on Android/iPhone & Windows!):**
   ```powershell
   python main.py --web --host 0.0.0.0
   ```
   Open `http://127.0.0.1:8765` on your laptop, or `http://<YOUR-LAPTOP-WIFI-IP>:8765` on your phone (then tap **"Add to Home Screen"** in Chrome/Safari to install like an app!).
4. Optional — run in headless CLI mode (no GUI required):
   ```powershell
   python main.py --cli
   ```
5. Run automated tests:
   ```powershell
   python -m unittest discover -s tests -v
   ```

---

## Optional Free Dependencies

Only install when you enable later phases:
- **Phase 4 (Voice):** `SpeechRecognition`, `pyttsx3` (offline Windows SAPI5 TTS — free), `PyAudio` (or `sounddevice` as a simpler Windows alternative).
- **Phase 5 (Optional Cloud AI):** `google-genai` with a free-tier Gemini API key in `.env`.
- **Phase 6 (System stats):** `psutil` (lightweight RAM/CPU monitoring).

---

## Free Alternatives Notice

- **Speech-to-Text offline:** Google Web Speech API via `SpeechRecognition` is free for light use (needs internet). For 100% offline Hindi/English STT on 4 GB RAM, **Vosk** tiny models (`vosk-model-small-en-in-0.4`, `vosk-model-small-hi-0.22`) are free and open-source.
- **Text-to-Speech offline:** `pyttsx3` uses built-in Windows 11 voices (SAPI5) at ₹0 cost.
- **Wake word ("Hey ULTRON"):** `openWakeWord` or lightweight Vosk keyword spotting (free, open-source — avoids paid Picovoice Porcupine keys).

---

## Development Progress Checklist

- [x] **PHASE 1:** Project structure, futuristic desktop UI, Master Agent, basic chat, SQLite history foundation, and automated tests.
- [x] **PHASE 2:** Full implementation of Agent Manager, all six specialist agents, and 3D Crimson Hologram Sphere HUD with Boss→ULTRON→Agents hierarchy.
- [x] **PHASE 3:** Advanced task routing (confidence scoring + Hinglish support), interactive Boss approval queue & hologram modal popup (`approve`/`deny`), and searchable SQLite task history viewer dialog.
- [x] **PHASE 4:** Voice input (STT) and offline speech output (TTS) engine (`voice/speech_engine.py`) for Hindi (`hi-IN`) & English (`en-IN`).
- [x] **PHASE 5:** Live optional Gemini Free Tier API integration (with HTTP 429 quota handling) & Ollama local adapter using stdlib `urllib.request`.
- [x] **PHASE 6:** Safe Windows 11 system controls (allow-listed `Popen` with `shell=False`) & zero-dependency RAM monitor (`core/system_monitor.py`).
- [x] **PHASE 7:** Wake word detector (`"Hey ULTRON"`, opt-in/privacy-first) and opt-in Windows 11 startup manager (`core/startup_manager.py`).
- [x] **PHASE 8:** Complete automated test coverage across all phases, verification, and final GitHub push.
