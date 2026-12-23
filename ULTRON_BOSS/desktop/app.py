"""Holographic HUD desktop application for ULTRON BOSS.

Visual Hierarchy (top to bottom):
  1. YOU (Supreme Boss) — full command authority banner
  2. ULTRON BOSS — interactive 3D crimson neural-sphere hologram
     (Auto-Orbit + Mouse Drag/Zoom + Optional Webcam Hand Gesture Control)
  3. 6 Specialist Agents dock directly beneath the hologram
  4. Compact Command Console (Chat, Mic preview, Input, Stop, History)
"""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import scrolledtext

from core.master_agent import UltronMasterAgent
from core.models import AgentResult, RiskLevel
from desktop import theme
from desktop.dialogs import show_approval_dialog, show_history_dialog
from desktop.hand_tracker import HandGestureTracker
from desktop.hologram_widget import UltronHologramWidget


class UltronDesktopApp:
    """Main Tkinter desktop window featuring the interactive 3D ULTRON hologram."""

    def __init__(self, master_agent: UltronMasterAgent | None = None) -> None:
        self.master_agent = master_agent or UltronMasterAgent()
        self.hand_tracker = HandGestureTracker()

        self.root = tk.Tk()
        self.root.title("ULTRON BOSS — Interactive 3D Hologram HUD")
        self.root.geometry("1120x780")
        self.root.minsize(880, 640)
        self.root.configure(bg=theme.BG_ROOT)

        self._listening_preview = False
        self._anim_job: str | None = None
        self._agent_status_labels: dict[str, tk.Label] = {}
        self._agent_sub_labels: dict[str, tk.Label] = {}

        self._build_boss_banner()
        self._build_hologram_stage()
        self._build_agents_dock()
        self._build_console()
        self._build_welcome()
        self._refresh_agents_dock()
        self._animate()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------------------
    # 1. TOP BANNER — YOU (SUPREME BOSS)
    # ------------------------------------------------------------------
    def _build_boss_banner(self) -> None:
        bar = tk.Frame(
            self.root,
            bg=theme.BG_PANEL,
            height=46,
            highlightbackground=theme.ACCENT_BLUE,
            highlightthickness=1,
        )
        bar.pack(fill=tk.X, padx=10, pady=(10, 6))
        bar.pack_propagate(False)

        tk.Label(
            bar,
            text="★ SUPREME BOSS: YOU   //   FULL COMMAND AUTHORITY OVER ULTRON",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_BLUE,
            bg=theme.BG_PANEL,
        ).pack(side=tk.LEFT, padx=14)

        self.status_badge = tk.Label(
            bar,
            text=f"● AI: {self.master_agent.ai_provider.name.upper()}  |  MIC OFF  |  ₹0 LOCAL",
            font=theme.FONT_SMALL,
            fg=theme.ACCENT_GREEN,
            bg=theme.BG_PANEL,
        )
        self.status_badge.pack(side=tk.RIGHT, padx=14)

    # ------------------------------------------------------------------
    # 2. CENTER STAGE — INTERACTIVE 3D ULTRON BOSS HOLOGRAM
    # ------------------------------------------------------------------
    def _build_hologram_stage(self) -> None:
        stage = tk.Frame(self.root, bg=theme.BG_ROOT)
        stage.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 4))

        self.hologram = UltronHologramWidget(stage, height=340)
        self.hologram.canvas.pack(fill=tk.BOTH, expand=True)

        # Compact control strip right under the hologram sphere
        ctrl = tk.Frame(stage, bg=theme.BG_CARD, highlightbackground=theme.BORDER, highlightthickness=1)
        ctrl.pack(fill=tk.X, pady=(4, 0))

        self.auto_btn = tk.Button(
            ctrl, text="◈ AUTO: ON", font=theme.FONT_SMALL,
            bg=theme.ACCENT_RED_DIM, fg=theme.ACCENT_CORE, relief=tk.FLAT,
            padx=10, pady=4, cursor="hand2", command=self._toggle_auto,
        )
        self.auto_btn.pack(side=tk.LEFT, padx=6, pady=4)

        self.hand_btn = tk.Button(
            ctrl, text="✋ HAND CAM: OFF", font=theme.FONT_SMALL,
            bg=theme.BG_INPUT, fg=theme.ACCENT_BLUE, relief=tk.FLAT,
            highlightbackground=theme.BORDER, highlightthickness=1,
            padx=10, pady=4, cursor="hand2", command=self._toggle_hand_cam,
        )
        self.hand_btn.pack(side=tk.LEFT, padx=4, pady=4)

        tk.Button(
            ctrl, text="−", font=theme.FONT_SMALL,
            bg=theme.BG_INPUT, fg=theme.TEXT_PRIMARY, relief=tk.FLAT,
            padx=8, pady=4, cursor="hand2", command=lambda: self.hologram.adjust_zoom(-0.14),
        ).pack(side=tk.LEFT, padx=(10, 2), pady=4)

        tk.Button(
            ctrl, text="+", font=theme.FONT_SMALL,
            bg=theme.BG_INPUT, fg=theme.TEXT_PRIMARY, relief=tk.FLAT,
            padx=8, pady=4, cursor="hand2", command=lambda: self.hologram.adjust_zoom(0.14),
        ).pack(side=tk.LEFT, padx=2, pady=4)

        tk.Button(
            ctrl, text="↺ RESET", font=theme.FONT_SMALL,
            bg=theme.BG_INPUT, fg=theme.TEXT_SECONDARY, relief=tk.FLAT,
            padx=8, pady=4, cursor="hand2", command=self._reset_hologram,
        ).pack(side=tk.LEFT, padx=6, pady=4)

        self.gesture_hint = tk.Label(
            ctrl,
            text="Drag sphere to rotate • Scroll to zoom • Double-click to reset",
            font=theme.FONT_SMALL,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
        )
        self.gesture_hint.pack(side=tk.RIGHT, padx=10)

    # ------------------------------------------------------------------
    # 3. BENEATH ULTRON — 6 SPECIALIST AGENTS DOCK
    # ------------------------------------------------------------------
    def _build_agents_dock(self) -> None:
        # Thin hierarchy connector indicator
        tk.Label(
            self.root,
            text="▼   ULTRON BOSS  →  SPECIALIST AGENTS   ▼",
            font=theme.FONT_SMALL,
            fg=theme.ACCENT_RED_BRIGHT,
            bg=theme.BG_ROOT,
        ).pack(pady=(2, 2))

        dock = tk.Frame(self.root, bg=theme.BG_ROOT)
        dock.pack(fill=tk.X, padx=10, pady=(0, 6))

        for info in self.master_agent.list_agents():
            card = tk.Frame(
                dock,
                bg=theme.BG_PANEL,
                highlightbackground=theme.BORDER,
                highlightthickness=1,
                padx=8,
                pady=6,
            )
            card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=3)

            top = tk.Frame(card, bg=theme.BG_PANEL)
            top.pack(fill=tk.X)

            tk.Label(
                top,
                text=info["name"].upper(),
                font=theme.FONT_SUBTITLE,
                fg=theme.TEXT_PRIMARY,
                bg=theme.BG_PANEL,
            ).pack(side=tk.LEFT)

            status_lbl = tk.Label(
                top,
                text="●",
                font=theme.FONT_SMALL,
                fg=theme.ACCENT_GREEN,
                bg=theme.BG_PANEL,
            )
            status_lbl.pack(side=tk.RIGHT)

            sub_lbl = tk.Label(
                card,
                text=info["last_task"][:22],
                font=theme.FONT_SMALL,
                fg=theme.TEXT_MUTED,
                bg=theme.BG_PANEL,
                anchor="w",
            )
            sub_lbl.pack(fill=tk.X, pady=(2, 0))

            self._agent_status_labels[info["name"]] = status_lbl
            self._agent_sub_labels[info["name"]] = sub_lbl

    # ------------------------------------------------------------------
    # 4. BOTTOM — COMMAND CONSOLE
    # ------------------------------------------------------------------
    def _build_console(self) -> None:
        console = tk.Frame(
            self.root,
            bg=theme.BG_PANEL,
            highlightbackground=theme.BORDER,
            highlightthickness=1,
            height=220,
        )
        console.pack(fill=tk.X, padx=10, pady=(0, 10))
        console.pack_propagate(False)

        header = tk.Frame(console, bg=theme.BG_CARD, height=28)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text="◈ COMMAND CONSOLE  //  ULTRON RESPONSE & LOG",
            font=theme.FONT_SMALL,
            fg=theme.TEXT_SECONDARY,
            bg=theme.BG_CARD,
        ).pack(side=tk.LEFT, padx=10)

        self.history_count_lbl = tk.Label(
            header,
            text="SQLite History: 0",
            font=theme.FONT_SMALL,
            fg=theme.TEXT_MUTED,
            bg=theme.BG_CARD,
        )
        self.history_count_lbl.pack(side=tk.RIGHT, padx=(6, 10))

        tk.Button(
            header,
            text="■ STOP",
            font=theme.FONT_SMALL,
            bg=theme.ACCENT_RED_DIM,
            fg=theme.TEXT_PRIMARY,
            relief=tk.FLAT,
            padx=8,
            pady=1,
            cursor="hand2",
            command=self._on_stop_task,
        ).pack(side=tk.RIGHT, padx=4, pady=2)

        tk.Button(
            header,
            text="📜 HISTORY",
            font=theme.FONT_SMALL,
            bg=theme.BG_INPUT,
            fg=theme.ACCENT_BLUE,
            relief=tk.FLAT,
            padx=8,
            pady=1,
            cursor="hand2",
            command=lambda: show_history_dialog(self.root, self.master_agent.db),
        ).pack(side=tk.RIGHT, padx=4, pady=2)

        self.chat_area = scrolledtext.ScrolledText(
            console,
            wrap=tk.WORD,
            bg=theme.BG_ROOT,
            fg=theme.TEXT_PRIMARY,
            insertbackground=theme.ACCENT_RED_BRIGHT,
            font=theme.FONT_BODY,
            relief=tk.FLAT,
            padx=10,
            pady=6,
            height=7,
            state=tk.DISABLED,
        )
        self.chat_area.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)

        self.chat_area.tag_configure("meta", foreground=theme.TEXT_MUTED, font=theme.FONT_SMALL)
        self.chat_area.tag_configure("boss", foreground=theme.ACCENT_BLUE, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("ultron", foreground=theme.ACCENT_RED_BRIGHT, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("agent", foreground=theme.ACCENT_GREEN, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("warn", foreground=theme.ACCENT_WARN, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("body", foreground=theme.TEXT_PRIMARY, font=theme.FONT_BODY)

        input_bar = tk.Frame(console, bg=theme.BG_CARD, pady=6, padx=8)
        input_bar.pack(fill=tk.X)

        self.mic_btn = tk.Button(
            input_bar,
            text="◉ MIC",
            font=theme.FONT_SMALL,
            bg=theme.BG_INPUT,
            fg=theme.ACCENT_BLUE,
            relief=tk.FLAT,
            highlightbackground=theme.BORDER,
            highlightthickness=1,
            padx=10,
            pady=5,
            cursor="hand2",
            command=self._on_mic_click,
        )
        self.mic_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.input_entry = tk.Entry(
            input_bar,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_PRIMARY,
            insertbackground=theme.ACCENT_RED_BRIGHT,
            font=theme.FONT_BODY,
            relief=tk.FLAT,
            highlightbackground=theme.BORDER_GLOW,
            highlightcolor=theme.ACCENT_BLUE,
            highlightthickness=1,
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5, padx=(0, 8))
        self.input_entry.bind("<Return>", lambda _e: self._on_send())
        self.input_entry.focus_set()

        tk.Button(
            input_bar,
            text="COMMAND ➤",
            font=theme.FONT_SMALL,
            bg=theme.ACCENT_RED,
            fg=theme.TEXT_PRIMARY,
            activebackground=theme.ACCENT_RED_BRIGHT,
            relief=tk.FLAT,
            padx=14,
            pady=5,
            cursor="hand2",
            command=self._on_send,
        ).pack(side=tk.RIGHT)

    def _build_welcome(self) -> None:
        self._append_chat(
            "ULTRON BOSS",
            "Reporting for duty, Boss. 3D Hologram Core is online (drag to rotate, scroll to zoom, "
            "or enable HAND CAM for webcam gestures). All 6 agents are standing by beneath me.",
            tag="ultron",
        )

    def _append_chat(self, sender: str, message: str, tag: str = "ultron") -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.chat_area.configure(state=tk.NORMAL)
        self.chat_area.insert(tk.END, f"[{ts}] ", "meta")
        self.chat_area.insert(tk.END, f"{sender}: ", tag)
        self.chat_area.insert(tk.END, f"{message}\n\n", "body")
        self.chat_area.see(tk.END)
        self.chat_area.configure(state=tk.DISABLED)

    def _refresh_agents_dock(self) -> None:
        for info in self.master_agent.list_agents():
            name = info["name"]
            if name in self._agent_sub_labels:
                self._agent_sub_labels[name].configure(text=info["last_task"][:24])
            if name in self._agent_status_labels:
                color = theme.ACCENT_GREEN if info["status"] == "idle" else theme.ACCENT_WARN
                self._agent_status_labels[name].configure(fg=color)

        rows = self.master_agent.get_history(limit=50)
        self.history_count_lbl.configure(text=f"SQLite History: {len(rows)}")

    def _toggle_auto(self) -> None:
        self.hologram.auto_rotate = not self.hologram.auto_rotate
        label = "◈ AUTO: ON" if self.hologram.auto_rotate else "◈ AUTO: OFF"
        self.auto_btn.configure(text=label)

    def _reset_hologram(self) -> None:
        self.hologram.reset_view()
        self.auto_btn.configure(text="◈ AUTO: ON")

    def _toggle_hand_cam(self) -> None:
        if self.hand_tracker.is_running:
            self.hand_tracker.stop()
            self.hand_btn.configure(text="✋ HAND CAM: OFF", bg=theme.BG_INPUT, fg=theme.ACCENT_BLUE)
            self._append_chat("ULTRON BOSS", "Hand camera stopped. Privacy lock restored.", tag="ultron")
            return

        ok, msg = self.hand_tracker.start()
        if ok:
            self.hand_btn.configure(text="✋ HAND CAM: ON", bg=theme.ACCENT_RED, fg=theme.TEXT_PRIMARY)
            self._append_chat("ULTRON BOSS", msg, tag="agent")
        else:
            self._append_chat("ULTRON BOSS", msg, tag="warn")

    def _on_mic_click(self) -> None:
        self._listening_preview = not self._listening_preview
        if self._listening_preview:
            self.mic_btn.configure(bg=theme.ACCENT_RED, fg=theme.TEXT_PRIMARY)
            self.status_badge.configure(
                text=f"● AI: {self.master_agent.ai_provider.name.upper()}  |  MIC PREVIEW (NO AUDIO)  |  ₹0 LOCAL",
                fg=theme.ACCENT_RED_BRIGHT,
            )
            self._append_chat(
                "VOICE AGENT",
                "Listening animation preview active. Real Hindi/English STT & TTS arrives in Phase 4. "
                "No audio is recorded.",
                tag="agent",
            )
        else:
            self.mic_btn.configure(bg=theme.BG_INPUT, fg=theme.ACCENT_BLUE)
            self.status_badge.configure(
                text=f"● AI: {self.master_agent.ai_provider.name.upper()}  |  MIC OFF  |  ₹0 LOCAL",
                fg=theme.ACCENT_GREEN,
            )

    def _on_send(self) -> None:
        text = self.input_entry.get().strip()
        if not text:
            return
        self.input_entry.delete(0, tk.END)

        if text.lower() == "clear":
            self.chat_area.configure(state=tk.NORMAL)
            self.chat_area.delete("1.0", tk.END)
            self.chat_area.configure(state=tk.DISABLED)
            return

        self._append_chat("BOSS (YOU)", text, tag="boss")
        result: AgentResult = self.master_agent.process_command(text, source="text")

        if result.risk_level in {RiskLevel.HIGH, RiskLevel.BLOCKED}:
            tag = "warn"
            sender = f"ULTRON BOSS → {result.agent_name.upper()}"
        elif result.agent_name == "master":
            tag = "ultron"
            sender = "ULTRON BOSS"
        else:
            tag = "agent"
            sender = f"ULTRON BOSS → {result.agent_name.upper()} AGENT"

        self._append_chat(sender, result.message, tag=tag)
        self._refresh_agents_dock()

        # Phase 3: Open interactive hologram approval popup for HIGH-risk queued requests.
        approval_id = result.data.get("approval_id")
        if result.requires_approval and result.risk_level == RiskLevel.HIGH and approval_id and approval_id != "N/A":
            def _handle_decision(approved: bool, aid: str = str(approval_id)) -> None:
                res = self.master_agent.approve_request(aid) if approved else self.master_agent.deny_request(aid)
                self._append_chat("SECURITY", res.message, tag="agent" if approved else "warn")
                self._refresh_agents_dock()

            show_approval_dialog(
                self.root,
                approval_id=str(approval_id),
                command=text,
                risk_level=result.risk_level.value,
                reason=result.approval_reason,
                on_decide=_handle_decision,
            )

    def _on_stop_task(self) -> None:
        self.master_agent.stop_current_task()
        self._append_chat("ULTRON BOSS", "Stop signal acknowledged, Boss.", tag="warn")

    def _animate(self) -> None:
        state = self.hand_tracker.get_state()
        if state.active and state.hands_detected > 0:
            self.hologram.apply_hand_gesture(state.target_yaw, state.target_pitch, state.target_zoom)
            mode_label = f"HAND CONTROL ({state.hands_detected})"
        elif state.active:
            mode_label = "CAM ON — SHOW HAND"
        elif self.hologram.auto_rotate:
            mode_label = "AUTO ORBIT"
        else:
            mode_label = "MANUAL DRAG"

        self.hologram.step_and_draw(status_text=mode_label, mic_active=self._listening_preview)
        self._anim_job = self.root.after(65, self._animate)

    def on_close(self) -> None:
        self.hand_tracker.stop()
        if self._anim_job is not None:
            try:
                self.root.after_cancel(self._anim_job)
            except tk.TclError:
                pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()
