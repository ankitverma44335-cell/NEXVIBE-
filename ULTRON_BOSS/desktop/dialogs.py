"""Lightweight crimson hologram Toplevel dialogs for approvals and SQLite task history."""
from __future__ import annotations

import tkinter as tk
from tkinter import scrolledtext, ttk
from typing import Callable

from database.db import UltronDatabase
from desktop import theme


def show_approval_dialog(
    parent: tk.Tk,
    approval_id: str,
    command: str,
    risk_level: str,
    reason: str,
    on_decide: Callable[[bool], None],
) -> None:
    """Open a modal hologram approval prompt requiring explicit Boss confirmation."""
    win = tk.Toplevel(parent)
    win.title(f"ULTRON BOSS — Approval Required (#{approval_id})")
    win.geometry("480x250")
    win.configure(bg=theme.BG_PANEL)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    header = tk.Frame(win, bg=theme.ACCENT_RED_DIM, height=38)
    header.pack(fill=tk.X)
    header.pack_propagate(False)
    tk.Label(
        header,
        text=f"⚠ BOSS AUTHORIZATION REQUIRED  //  #{approval_id}",
        font=theme.FONT_SUBTITLE,
        fg=theme.ACCENT_CORE,
        bg=theme.ACCENT_RED_DIM,
    ).pack(side=tk.LEFT, padx=12)

    body = tk.Frame(win, bg=theme.BG_PANEL, padx=16, pady=12)
    body.pack(fill=tk.BOTH, expand=True)

    tk.Label(
        body,
        text=f"RISK LEVEL: {risk_level.upper()}",
        font=theme.FONT_SUBTITLE,
        fg=theme.ACCENT_WARN,
        bg=theme.BG_PANEL,
        anchor="w",
    ).pack(fill=tk.X)

    tk.Label(
        body,
        text=f"Command: {command}",
        font=theme.FONT_BODY_BOLD,
        fg=theme.TEXT_PRIMARY,
        bg=theme.BG_PANEL,
        wraplength=440,
        justify=tk.LEFT,
        anchor="w",
    ).pack(fill=tk.X, pady=(6, 4))

    tk.Label(
        body,
        text=reason,
        font=theme.FONT_SMALL,
        fg=theme.TEXT_SECONDARY,
        bg=theme.BG_PANEL,
        wraplength=440,
        justify=tk.LEFT,
        anchor="w",
    ).pack(fill=tk.X, pady=(0, 12))

    btn_row = tk.Frame(win, bg=theme.BG_CARD, pady=10, padx=14)
    btn_row.pack(fill=tk.X, side=tk.BOTTOM)

    def _finish(approved: bool) -> None:
        win.destroy()
        on_decide(approved)

    tk.Button(
        btn_row,
        text="✕ DENY & CANCEL",
        font=theme.FONT_SUBTITLE,
        bg=theme.BG_INPUT,
        fg=theme.ACCENT_RED_BRIGHT,
        relief=tk.FLAT,
        highlightbackground=theme.BORDER,
        highlightthickness=1,
        padx=14,
        pady=6,
        cursor="hand2",
        command=lambda: _finish(False),
    ).pack(side=tk.LEFT)

    tk.Button(
        btn_row,
        text="✓ APPROVE (BOSS)",
        font=theme.FONT_SUBTITLE,
        bg=theme.ACCENT_BLUE_DIM,
        fg=theme.ACCENT_BLUE,
        relief=tk.FLAT,
        highlightbackground=theme.ACCENT_BLUE,
        highlightthickness=1,
        padx=14,
        pady=6,
        cursor="hand2",
        command=lambda: _finish(True),
    ).pack(side=tk.RIGHT)

    win.protocol("WM_DELETE_WINDOW", lambda: _finish(False))


def show_history_dialog(parent: tk.Tk, db: UltronDatabase) -> None:
    """Open a searchable SQLite task history viewer dialog."""
    win = tk.Toplevel(parent)
    win.title("ULTRON BOSS — Full Task History (SQLite)")
    win.geometry("760x480")
    win.minsize(600, 360)
    win.configure(bg=theme.BG_ROOT)
    win.transient(parent)

    top = tk.Frame(win, bg=theme.BG_CARD, pady=8, padx=10)
    top.pack(fill=tk.X)

    tk.Label(top, text="Search:", font=theme.FONT_SMALL, fg=theme.TEXT_SECONDARY, bg=theme.BG_CARD).pack(side=tk.LEFT)
    search_var = tk.StringVar()
    search_entry = tk.Entry(
        top, textvariable=search_var, bg=theme.BG_INPUT, fg=theme.TEXT_PRIMARY,
        insertbackground=theme.ACCENT_BLUE, relief=tk.FLAT, width=28,
        highlightbackground=theme.BORDER, highlightthickness=1,
    )
    search_entry.pack(side=tk.LEFT, padx=(6, 12), ipady=3)

    tk.Label(top, text="Agent:", font=theme.FONT_SMALL, fg=theme.TEXT_SECONDARY, bg=theme.BG_CARD).pack(side=tk.LEFT)
    agent_var = tk.StringVar(value="ALL")
    combo = ttk.Combobox(
        top,
        textvariable=agent_var,
        values=["ALL", "master", "coding", "file", "research", "security", "system", "voice"],
        width=12,
        state="readonly",
    )
    combo.pack(side=tk.LEFT, padx=(6, 10))

    stats_lbl = tk.Label(top, text="", font=theme.FONT_SMALL, fg=theme.ACCENT_BLUE, bg=theme.BG_CARD)
    stats_lbl.pack(side=tk.RIGHT)

    output = scrolledtext.ScrolledText(
        win, wrap=tk.WORD, bg=theme.BG_PANEL, fg=theme.TEXT_PRIMARY,
        font=theme.FONT_MONO, relief=tk.FLAT, padx=10, pady=8, state=tk.DISABLED,
    )
    output.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

    def _reload(*_args) -> None:
        stats = db.get_task_stats()
        stats_lbl.configure(
            text=f"Total: {stats['total']} | Blocked: {stats['blocked']} | Waiting: {stats['waiting_approval']}"
        )
        rows = db.search_tasks(query=search_var.get(), agent_filter=agent_var.get(), limit=80)
        output.configure(state=tk.NORMAL)
        output.delete("1.0", tk.END)
        if not rows:
            output.insert(tk.END, "No matching tasks found.\n")
        else:
            for r in rows:
                ts = str(r["created_at"])[:19].replace("T", " ")
                output.insert(
                    tk.END,
                    f"[{ts}] [{r['agent_name'].upper()} | {r['status'].upper()}] #{r['task_id']}\n"
                    f"  CMD: {r['user_command']}\n"
                    f"  OUT: {str(r['response']).splitlines()[0][:110]}\n\n",
                )
        output.configure(state=tk.DISABLED)

    tk.Button(
        top, text="FILTER", font=theme.FONT_SMALL, bg=theme.ACCENT_RED_DIM,
        fg=theme.ACCENT_CORE, relief=tk.FLAT, padx=10, pady=3, cursor="hand2", command=_reload,
    ).pack(side=tk.LEFT, padx=4)

    search_entry.bind("<Return>", _reload)
    combo.bind("<<ComboboxSelected>>", _reload)
    _reload()
