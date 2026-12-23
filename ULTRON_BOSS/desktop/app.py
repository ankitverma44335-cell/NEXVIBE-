"""Lightweight holographic HUD desktop interface for ULTRON BOSS (Tkinter, ~30 MB RAM)."""
from __future__ import annotations

import math
import tkinter as tk
from datetime import datetime
from tkinter import scrolledtext

from core.master_agent import UltronMasterAgent
from core.models import AgentResult, RiskLevel
from desktop import theme


class UltronDesktopApp:
    """Main Tkinter desktop window styled as a lightweight holographic HUD."""

    def __init__(self, master_agent: UltronMasterAgent | None = None) -> None:
        self.master_agent = master_agent or UltronMasterAgent()
        self.root = tk.Tk()
        self.root.title("ULTRON BOSS — Holographic AI HUD")
        self.root.geometry("1160x720")
        self.root.minsize(900, 580)
        self.root.configure(bg=theme.BG_ROOT)

        self._angle = 0.0
        self._pulse_phase = 0.0
        self._scan_y = 0
        self._listening_preview = False
        self._anim_job: str | None = None

        self._agent_status_labels: dict[str, tk.Label] = {}
        self._agent_task_labels: dict[str, tk.Label] = {}

        self._build_header()
        self._build_body()
        self._build_welcome()
        self._refresh_sidebar()
        self._animate_hologram()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _draw_corner_brackets(self, canvas: tk.Canvas, w: int, h: int, color: str, size: int = 12) -> None:
        """Draw crisp holographic L-shaped targeting brackets in panel corners."""
        # Top-left
        canvas.create_line(2, size, 2, 2, size, 2, fill=color, width=2)
        # Top-right
        canvas.create_line(w - size, 2, w - 2, 2, w - 2, size, fill=color, width=2)
        # Bottom-left
        canvas.create_line(2, h - size, 2, h - 2, size, h - 2, fill=color, width=2)
        # Bottom-right
        canvas.create_line(w - size, h - 2, w - 2, h - 2, w - 2, h - size, fill=color, width=2)

    def _build_header(self) -> None:
        header = tk.Frame(
            self.root,
            bg=theme.BG_PANEL,
            height=96,
            highlightbackground=theme.BORDER_GLOW,
            highlightthickness=1,
        )
        header.pack(fill=tk.X, padx=10, pady=(10, 6))
        header.pack_propagate(False)

        # Left: Holographic Rotating Core Canvas
        left = tk.Frame(header, bg=theme.BG_PANEL)
        left.pack(side=tk.LEFT, padx=14, pady=6)

        self.logo_canvas = tk.Canvas(
            left, width=82, height=82, bg=theme.BG_PANEL, highlightthickness=0
        )
        self.logo_canvas.pack(side=tk.LEFT, padx=(0, 14))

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
            text="HOLOGRAPHIC HUD  //  MULTI-AGENT CORE  //  PHASE 2",
            font=theme.FONT_SMALL,
            fg=theme.ACCENT_BLUE,
            bg=theme.BG_PANEL,
        )
        self.subtitle_label.pack(anchor="w")

        self.holo_telemetry = tk.Label(
            title_box,
            text="◈ GRID: SYNCED   ◈ SHIELD: ACTIVE   ◈ MODE: LOCAL (₹0)",
            font=theme.FONT_MONO,
            fg=theme.TEXT_SECONDARY,
            bg=theme.BG_PANEL,
        )
        self.holo_telemetry.pack(anchor="w", pady=(4, 0))

        # Right: Animated Waveform + Status
        right = tk.Frame(header, bg=theme.BG_PANEL)
        right.pack(side=tk.RIGHT, padx=16, pady=8)

        self.indicator_label = tk.Label(
            right,
            text="● HOLO CORE ONLINE  |  MIC OFF",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_GREEN,
            bg=theme.BG_PANEL,
        )
        self.indicator_label.pack(anchor="e")

        self.wave_canvas = tk.Canvas(
            right, width=180, height=28, bg=theme.BG_INPUT,
            highlightbackground=theme.BORDER, highlightthickness=1,
        )
        self.wave_canvas.pack(anchor="e", pady=(4, 2))

        self.provider_badge = tk.Label(
            right,
            text=f"AI BRAIN: {self.master_agent.ai_provider.name.upper()} MODE",
            font=theme.FONT_SMALL,
            fg=theme.TEXT_SECONDARY,
            bg=theme.BG_PANEL,
        )
        self.provider_badge.pack(anchor="e")

    def _build_body(self) -> None:
        container = tk.Frame(self.root, bg=theme.BG_ROOT)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # Left column: Holographic Command Console
        chat_col = tk.Frame(
            container,
            bg=theme.BG_PANEL,
            highlightbackground=theme.BORDER_GLOW,
            highlightthickness=1,
        )
        chat_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        chat_header = tk.Frame(chat_col, bg=theme.BG_CARD, height=34)
        chat_header.pack(fill=tk.X)
        chat_header.pack_propagate(False)
        tk.Label(
            chat_header,
            text="◈ HOLOGRAPHIC COMMAND CONSOLE  //  MULTI-AGENT LINK",
            font=theme.FONT_SUBTITLE,
            fg=theme.ACCENT_BLUE,
            bg=theme.BG_CARD,
        ).pack(side=tk.LEFT, padx=12)

        tk.Button(
            chat_header,
            text="■ STOP TASK",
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

        # Thin glowing scan bar under console header
        self.scan_canvas = tk.Canvas(chat_col, height=3, bg=theme.BG_ROOT, highlightthickness=0)
        self.scan_canvas.pack(fill=tk.X)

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
            text="◉ MIC",
            font=theme.FONT_SUBTITLE,
            bg=theme.BG_INPUT,
            fg=theme.ACCENT_BLUE,
            activebackground=theme.ACCENT_BLUE_DIM,
            activeforeground=theme.TEXT_PRIMARY,
            relief=tk.FLAT,
            highlightbackground=theme.BORDER_GLOW,
            highlightthickness=1,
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
            highlightbackground=theme.BORDER_GLOW,
            highlightcolor=theme.ACCENT_BLUE,
            highlightthickness=1,
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        self.input_entry.bind("<Return>", lambda _e: self._on_send())
        self.input_entry.focus_set()

        tk.Button(
            input_bar,
            text="TRANSMIT ➤",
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

        # Right column: Holographic Telemetry Sidebar
        sidebar = tk.Frame(container, bg=theme.BG_ROOT, width=330)
        sidebar.pack(side=tk.RIGHT, fill=tk.Y)
        sidebar.pack_propagate(False)

        self._build_agents_panel(sidebar)
        self._build_system_panel(sidebar)
        self._build_history_panel(sidebar)

    def _build_agents_panel(self, parent: tk.Frame) -> None:
        panel = tk.Frame(
            parent, bg=theme.BG_PANEL, highlightbackground=theme.BORDER, highlightthickness=1
        )
        panel.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            panel,
            text="◈ SPECIALIST AGENTS (6)",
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
        panel = tk.Frame(
            parent, bg=theme.BG_PANEL, highlightbackground=theme.BORDER, highlightthickness=1
        )
        panel.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            panel,
            text="◈ SYSTEM TELEMETRY",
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
        panel = tk.Frame(
            parent, bg=theme.BG_PANEL, highlightbackground=theme.BORDER, highlightthickness=1
        )
        panel.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            panel,
            text="◈ TASK HISTORY (SQLite)",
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
            "Holographic HUD initialized. Running lightweight local mode (₹0, no API key needed).\n"
            "Try: 'Create a Python calculator', 'create file notes.txt with Hello', 'security audit log', or 'help'.",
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
        for info in self.master_agent.list_agents():
            name = info["name"]
            if name in self._agent_status_labels:
                self._agent_status_labels[name].configure(text=f"● {info['status'].upper()}")
            if name in self._agent_task_labels:
                self._agent_task_labels[name].configure(text=f"{info['phase_ready']} • {info['last_task']}")

        snap = self.master_agent.get_system_snapshot()
        sys_lines = [
            f"OS       : {snap['os']}",
            f"Python   : {snap['python']}",
            f"AI Brain : {snap['ai_provider']}",
            f"Budget   : {snap['budget_mode']}",
            f"Wake Word: {snap['wake_word']}",
        ]
        self.system_text.configure(text="\n".join(sys_lines))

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
            self.indicator_label.configure(
                text="● MIC PREVIEW  |  NO AUDIO RECORDED", fg=theme.ACCENT_RED
            )
            self._append_chat(
                "VOICE AGENT",
                "Holographic listening animation enabled (preview only). "
                "Real Hindi/English STT & TTS activates in Phase 4. No audio is captured.",
                tag="agent",
            )
        else:
            self.mic_btn.configure(bg=theme.BG_INPUT, fg=theme.ACCENT_BLUE)
            self.indicator_label.configure(
                text="● HOLO CORE ONLINE  |  MIC OFF", fg=theme.ACCENT_GREEN
            )

    def _on_stop_task(self) -> None:
        self.master_agent.stop_current_task()
        self._append_chat("ULTRON BOSS", "Stop signal sent. No background task is active.", tag="warn")

    def _animate_hologram(self) -> None:
        """Render lightweight rotating holographic core, HUD ticks, scan bar & waveform."""
        self._angle = (self._angle + 3.2) % 360
        self._pulse_phase += 0.16
        pulse = (math.sin(self._pulse_phase) + 1.0) / 2.0

        # 1. Holographic Core Reactor Canvas
        c = self.logo_canvas
        c.delete("all")
        self._draw_corner_brackets(c, 82, 82, theme.ACCENT_BLUE_MID, size=10)
        cx, cy = 41, 41

        primary = theme.ACCENT_RED if self._listening_preview else theme.ACCENT_BLUE
        secondary = theme.ACCENT_BLUE if self._listening_preview else theme.ACCENT_RED

        # Outer rotating HUD arcs
        c.create_arc(
            cx - 34, cy - 34, cx + 34, cy + 34,
            start=self._angle, extent=75, style=tk.ARC, outline=primary, width=2,
        )
        c.create_arc(
            cx - 34, cy - 34, cx + 34, cy + 34,
            start=self._angle + 180, extent=75, style=tk.ARC, outline=primary, width=2,
        )
        # Counter-rotating inner telemetry ring
        c.create_arc(
            cx - 26, cy - 26, cx + 26, cy + 26,
            start=-self._angle * 1.4, extent=110, style=tk.ARC, outline=theme.ACCENT_BLUE_MID, width=2,
        )
        c.create_arc(
            cx - 26, cy - 26, cx + 26, cy + 26,
            start=-self._angle * 1.4 + 180, extent=110, style=tk.ARC, outline=secondary, width=2,
        )

        # Glowing core + crosshairs
        r = 10 + pulse * 3
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=secondary, outline=primary, width=1)
        c.create_line(cx - 18, cy, cx - 12, cy, fill=primary, width=1)
        c.create_line(cx + 12, cy, cx + 18, cy, fill=primary, width=1)
        c.create_line(cx, cy - 18, cx, cy - 12, fill=primary, width=1)
        c.create_line(cx, cy + 12, cx, cy + 18, fill=primary, width=1)

        # 2. Mini Hologram Waveform Bars
        w = self.wave_canvas
        w.delete("all")
        bars = 18
        for i in range(bars):
            amp = 0.25 + 0.75 * abs(math.sin(self._pulse_phase * 1.3 + i * 0.55))
            if not self._listening_preview:
                amp *= 0.45
            bh = max(3, int(amp * 22))
            x = 8 + i * 9
            y1 = 14 - bh // 2
            y2 = 14 + bh // 2
            w.create_line(x, y1, x, y2, fill=primary, width=3)

        # 3. Sweeping Scan Bar under console header
        s = self.scan_canvas
        s.delete("all")
        sw = max(200, s.winfo_width())
        pos = int((math.sin(self._pulse_phase * 0.45) + 1.0) / 2.0 * (sw - 90))
        s.create_rectangle(pos, 0, pos + 90, 3, fill=primary, outline="")

        self._anim_job = self.root.after(80, self._animate_hologram)

    def on_close(self) -> None:
        if self._anim_job is not None:
            try:
                self.root.after_cancel(self._anim_job)
            except tk.TclError:
                pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()
