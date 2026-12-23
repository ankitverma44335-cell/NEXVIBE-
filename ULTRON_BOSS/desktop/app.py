"""Lightweight futuristic desktop interface for ULTRON BOSS (Tkinter, ~30 MB RAM)."""
from __future__ import annotations

import math
import tkinter as tk
from datetime import datetime
from tkinter import scrolledtext

from core.master_agent import UltronMasterAgent
from core.models import AgentResult, RiskLevel
from desktop import theme


class UltronDesktopApp:
    """Main Tkinter desktop window for ULTRON BOSS."""

    def __init__(self, master_agent: UltronMasterAgent | None = None) -> None:
        self.master_agent = master_agent or UltronMasterAgent()
        self.root = tk.Tk()
        self.root.title("ULTRON BOSS — Personal Desktop AI Assistant")
        self.root.geometry("1120x700")
        self.root.minsize(880, 560)
        self.root.configure(bg=theme.BG_ROOT)

        self._pulse_phase = 0.0
        self._listening_preview = False
        self._anim_job: str | None = None

        self._agent_status_labels: dict[str, tk.Label] = {}
        self._agent_task_labels: dict[str, tk.Label] = {}

        self._build_header()
        self._build_body()
        self._build_welcome()
        self._refresh_sidebar()
        self._animate_core()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=theme.BG_PANEL, height=74, highlightbackground=theme.BORDER, highlightthickness=1)
        header.pack(fill=tk.X, padx=10, pady=(10, 6))
        header.pack_propagate(False)

        # Left: Animated Logo & Name
        left = tk.Frame(header, bg=theme.BG_PANEL)
        left.pack(side=tk.LEFT, padx=14, pady=8)

        self.logo_canvas = tk.Canvas(left, width=54, height=54, bg=theme.BG_PANEL, highlightthickness=0)
        self.logo_canvas.pack(side=tk.LEFT, padx=(0, 12))

        title_box = tk.Frame(left, bg=theme.BG_PANEL)
        title_box.pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text="ULTRON BOSS",
            font=theme.FONT_TITLE,
            fg=theme.TEXT_PRIMARY,
            bg=theme.BG_PANEL,
        ).pack(anchor="w")

        self.subtitle_label = tk.Label(
            title_box,
            text="MASTER AI  •  PHASE 1  •  LOCAL-FIRST (₹0)",
            font=theme.FONT_SMALL,
            fg=theme.ACCENT_BLUE,
            bg=theme.BG_PANEL,
        )
        self.subtitle_label.pack(anchor="w")

        # Right: Animated Listening Indicator & Quick Status
        right = tk.Frame(header, bg=theme.BG_PANEL)
        right.pack(side=tk.RIGHT, padx=16)

        self.indicator_label = tk.Label(
            right,
            text="● CORE ONLINE  |  MIC OFF",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_GREEN,
            bg=theme.BG_PANEL,
        )
        self.indicator_label.pack(anchor="e")

        self.provider_badge = tk.Label(
            right,
            text=f"AI: {self.master_agent.ai_provider.name.upper()} MODE",
            font=theme.FONT_SMALL,
            fg=theme.TEXT_SECONDARY,
            bg=theme.BG_PANEL,
        )
        self.provider_badge.pack(anchor="e", pady=(2, 0))

    def _build_body(self) -> None:
        container = tk.Frame(self.root, bg=theme.BG_ROOT)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # Left column: Chat + Input
        chat_col = tk.Frame(container, bg=theme.BG_PANEL, highlightbackground=theme.BORDER, highlightthickness=1)
        chat_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        chat_header = tk.Frame(chat_col, bg=theme.BG_CARD, height=34)
        chat_header.pack(fill=tk.X)
        chat_header.pack_propagate(False)
        tk.Label(
            chat_header,
            text="COMMAND CONSOLE  //  MULTI-AGENT CHAT",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_BLUE,
            bg=theme.BG_CARD,
        ).pack(side=tk.LEFT, padx=12)

        tk.Button(
            chat_header,
            text="STOP TASK",
            font=theme.FONT_SMALL,
            bg=theme.ACCENT_RED_DIM,
            fg=theme.TEXT_PRIMARY,
            activebackground=theme.ACCENT_RED,
            activeforeground=theme.TEXT_PRIMARY,
            relief=tk.FLAT,
            padx=8,
            pady=2,
            cursor="hand2",
            command=self._on_stop_task,
        ).pack(side=tk.RIGHT, padx=10, pady=4)

        self.chat_area = scrolledtext.ScrolledText(
            chat_col,
            wrap=tk.WORD,
            bg=theme.BG_ROOT,
            fg=theme.TEXT_PRIMARY,
            insertbackground=theme.ACCENT_BLUE,
            font=theme.FONT_BODY,
            relief=tk.FLAT,
            padx=12,
            pady=10,
            state=tk.DISABLED,
        )
        self.chat_area.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # Configure message tags
        self.chat_area.tag_configure("meta", foreground=theme.TEXT_MUTED, font=theme.FONT_SMALL)
        self.chat_area.tag_configure("user", foreground=theme.ACCENT_BLUE, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("ultron", foreground=theme.ACCENT_RED, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("agent", foreground=theme.ACCENT_GREEN, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("warn", foreground=theme.ACCENT_WARN, font=theme.FONT_BODY_BOLD)
        self.chat_area.tag_configure("body", foreground=theme.TEXT_PRIMARY, font=theme.FONT_BODY)

        # Input Bar
        input_bar = tk.Frame(chat_col, bg=theme.BG_CARD, pady=8, padx=8)
        input_bar.pack(fill=tk.X)

        self.mic_btn = tk.Button(
            input_bar,
            text="🎙 MIC",
            font=theme.FONT_SUBTITLE,
            bg=theme.BG_INPUT,
            fg=theme.ACCENT_BLUE,
            activebackground=theme.ACCENT_BLUE_DIM,
            activeforeground=theme.TEXT_PRIMARY,
            relief=tk.FLAT,
            padx=12,
            pady=6,
            cursor="hand2",
            command=self._on_mic_click,
        )
        self.mic_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.input_entry = tk.Entry(
            input_bar,
            bg=theme.BG_INPUT,
            fg=theme.TEXT_PRIMARY,
            insertbackground=theme.ACCENT_BLUE,
            font=theme.FONT_BODY,
            relief=tk.FLAT,
            highlightbackground=theme.BORDER,
            highlightcolor=theme.ACCENT_BLUE,
            highlightthickness=1,
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        self.input_entry.bind("<Return>", lambda _e: self._on_send())
        self.input_entry.focus_set()

        tk.Button(
            input_bar,
            text="SEND  ➤",
            font=theme.FONT_SUBTITLE,
            bg=theme.ACCENT_RED,
            fg=theme.TEXT_PRIMARY,
            activebackground="#ff4d6a",
            activeforeground=theme.TEXT_PRIMARY,
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
            command=self._on_send,
        ).pack(side=tk.RIGHT)

        # Right column: Agent Activity, System Status, Task History
        sidebar = tk.Frame(container, bg=theme.BG_ROOT, width=320)
        sidebar.pack(side=tk.RIGHT, fill=tk.Y)
        sidebar.pack_propagate(False)

        self._build_agents_panel(sidebar)
        self._build_system_panel(sidebar)
        self._build_history_panel(sidebar)

    def _build_agents_panel(self, parent: tk.Frame) -> None:
        panel = tk.Frame(parent, bg=theme.BG_PANEL, highlightbackground=theme.BORDER, highlightthickness=1)
        panel.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            panel,
            text="SPECIALIST AGENTS (6)",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_RED,
            bg=theme.BG_CARD,
            anchor="w",
            padx=10,
            pady=6,
        ).pack(fill=tk.X)

        for info in self.master_agent.list_agents():
            row = tk.Frame(panel, bg=theme.BG_PANEL, padx=10, pady=4)
            row.pack(fill=tk.X)

            top = tk.Frame(row, bg=theme.BG_PANEL)
            top.pack(fill=tk.X)

            tk.Label(
                top,
                text=info["display_name"],
                font=theme.FONT_SMALL,
                fg=theme.TEXT_PRIMARY,
                bg=theme.BG_PANEL,
            ).pack(side=tk.LEFT)

            status_lbl = tk.Label(
                top,
                text=f"● {info['status'].upper()}",
                font=theme.FONT_SMALL,
                fg=theme.ACCENT_GREEN,
                bg=theme.BG_PANEL,
            )
            status_lbl.pack(side=tk.RIGHT)

            task_lbl = tk.Label(
                row,
                text=f"{info['phase_ready']} • {info['last_task']}",
                font=theme.FONT_SMALL,
                fg=theme.TEXT_MUTED,
                bg=theme.BG_PANEL,
                anchor="w",
            )
            task_lbl.pack(fill=tk.X)

            self._agent_status_labels[info["name"]] = status_lbl
            self._agent_task_labels[info["name"]] = task_lbl

    def _build_system_panel(self, parent: tk.Frame) -> None:
        panel = tk.Frame(parent, bg=theme.BG_PANEL, highlightbackground=theme.BORDER, highlightthickness=1)
        panel.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            panel,
            text="SYSTEM STATUS",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_BLUE,
            bg=theme.BG_CARD,
            anchor="w",
            padx=10,
            pady=6,
        ).pack(fill=tk.X)

        self.system_text = tk.Label(
            panel,
            text="",
            justify=tk.LEFT,
            anchor="w",
            font=theme.FONT_MONO,
            fg=theme.TEXT_SECONDARY,
            bg=theme.BG_PANEL,
            padx=10,
            pady=8,
        )
        self.system_text.pack(fill=tk.X)

    def _build_history_panel(self, parent: tk.Frame) -> None:
        panel = tk.Frame(parent, bg=theme.BG_PANEL, highlightbackground=theme.BORDER, highlightthickness=1)
        panel.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            panel,
            text="RECENT TASK HISTORY (SQLite)",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_BLUE,
            bg=theme.BG_CARD,
            anchor="w",
            padx=10,
            pady=6,
        ).pack(fill=tk.X)

        self.history_list = tk.Listbox(
            panel,
            bg=theme.BG_ROOT,
            fg=theme.TEXT_SECONDARY,
            selectbackground=theme.ACCENT_BLUE_DIM,
            selectforeground=theme.TEXT_PRIMARY,
            font=theme.FONT_MONO,
            relief=tk.FLAT,
            highlightthickness=0,
            activestyle="none",
        )
        self.history_list.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

    def _build_welcome(self) -> None:
        self._append_chat(
            "ULTRON BOSS",
            "System online. Running in lightweight Offline Local Mode (₹0 cost, no API key required).\n"
            "All 6 specialist agents are registered. Type 'help' to see Phase 1 commands.",
            tag="ultron",
        )

    def _append_chat(self, sender: str, message: str, tag: str = "ultron") -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.chat_area.configure(state=tk.NORMAL)
        self.chat_area.insert(tk.END, f"[{timestamp}] ", "meta")
        self.chat_area.insert(tk.END, f"{sender}: ", tag)
        self.chat_area.insert(tk.END, f"{message}\n\n", "body")
        self.chat_area.see(tk.END)
        self.chat_area.configure(state=tk.DISABLED)

    def _refresh_sidebar(self) -> None:
        # Update agents
        for info in self.master_agent.list_agents():
            name = info["name"]
            if name in self._agent_status_labels:
                self._agent_status_labels[name].configure(text=f"● {info['status'].upper()}")
            if name in self._agent_task_labels:
                self._agent_task_labels[name].configure(text=f"{info['phase_ready']} • {info['last_task']}")

        # Update system snapshot
        snap = self.master_agent.get_system_snapshot()
        sys_lines = [
            f"OS       : {snap['os']}",
            f"Python   : {snap['python']}",
            f"AI Brain : {snap['ai_provider']}",
            f"Budget   : {snap['budget_mode']}",
            f"Wake Word: {snap['wake_word']}",
        ]
        self.system_text.configure(text="\n".join(sys_lines))

        # Update SQLite history
        self.history_list.delete(0, tk.END)
        rows = self.master_agent.get_history(limit=15)
        if not rows:
            self.history_list.insert(tk.END, "  (No tasks recorded yet)")
        else:
            for r in rows:
                cmd = r["user_command"]
                if len(cmd) > 28:
                    cmd = cmd[:25] + "..."
                self.history_list.insert(tk.END, f"[{r['agent_name'][:3].upper()}] {cmd}")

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

        self._append_chat("YOU", text, tag="user")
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
        self._refresh_sidebar()

    def _on_mic_click(self) -> None:
        self._listening_preview = not self._listening_preview
        if self._listening_preview:
            self.mic_btn.configure(bg=theme.ACCENT_RED, fg=theme.TEXT_PRIMARY)
            self.indicator_label.configure(text="● MIC PREVIEW  |  NO AUDIO RECORDED", fg=theme.ACCENT_RED)
            self._append_chat(
                "VOICE AGENT",
                "Microphone indicator preview enabled. Real speech-to-text (Hindi & English) "
                "and offline TTS will be activated in Phase 4. No audio is being captured.",
                tag="agent",
            )
        else:
            self.mic_btn.configure(bg=theme.BG_INPUT, fg=theme.ACCENT_BLUE)
            self.indicator_label.configure(text="● CORE ONLINE  |  MIC OFF", fg=theme.ACCENT_GREEN)

    def _on_stop_task(self) -> None:
        self.master_agent.stop_current_task()
        self._append_chat("ULTRON BOSS", "Stop signal sent. No long-running background task is active.", tag="warn")

    def _animate_core(self) -> None:
        """Draw glowing ULTRON core ring using lightweight Canvas math."""
        self.logo_canvas.delete("all")
        self._pulse_phase += 0.14
        pulse = (math.sin(self._pulse_phase) + 1.0) / 2.0  # 0..1

        cx, cy = 27, 27
        outer_r = 20 + pulse * 4
        inner_r = 9 + pulse * 2

        ring_color = theme.ACCENT_RED if self._listening_preview else theme.ACCENT_BLUE
        core_color = theme.ACCENT_BLUE if self._listening_preview else theme.ACCENT_RED

        self.logo_canvas.create_oval(
            cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r,
            outline=ring_color, width=2,
        )
        self.logo_canvas.create_oval(
            cx - 15, cy - 15, cx + 15, cy + 15,
            outline=theme.BORDER, width=1,
        )
        self.logo_canvas.create_oval(
            cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
            fill=core_color, outline="",
        )
        self._anim_job = self.root.after(90, self._animate_core)

    def on_close(self) -> None:
        if self._anim_job is not None:
            try:
                self.root.after_cancel(self._anim_job)
            except tk.TclError:
                pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()
