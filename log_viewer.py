import logging
import tkinter as tk
from tkinter import scrolledtext

import log_setup

_FMT = logging.Formatter(
    "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

_LEVEL_COLORS = {
    "DEBUG":    "#9E9E9E",
    "INFO":     "#E0E0E0",
    "WARNING":  "#FFB300",
    "ERROR":    "#EF5350",
    "CRITICAL": "#FF1744",
}


class LogViewer:
    """Floating log window. Only one instance can be visible at a time."""

    def __init__(self, root: tk.Tk):
        self._root = root
        self._win: tk.Toplevel | None = None
        self._text: tk.Text | None = None
        self._poll_job = None
        self._auto_scroll = True

    def show(self):
        if self._win and self._win.winfo_exists():
            self._win.lift()
            self._win.focus_force()
            return
        self._build()
        # Queued records are already in the file - drop them to avoid showing them twice
        with log_setup.live_queue.mutex:
            log_setup.live_queue.queue.clear()
        self._load_file()
        self._poll()

    # --- Build ---

    def _build(self):
        win = tk.Toplevel(self._root)
        win.title("FlowVoice - Journaux")
        win.geometry("860x440")
        win.minsize(600, 300)
        win.configure(bg="#1E1E1E")
        win.protocol("WM_DELETE_WINDOW", self._on_close)
        self._win = win

        toolbar = tk.Frame(win, bg="#1E1E1E")
        toolbar.pack(fill=tk.X, padx=8, pady=6)

        tk.Label(
            toolbar, text="Journaux de l'application",
            bg="#1E1E1E", fg="#BDBDBD",
            font=("Segoe UI", 10),
        ).pack(side=tk.LEFT)

        tk.Button(
            toolbar, text="Effacer l'affichage",
            command=self._clear,
            bg="#424242", fg="white", relief="flat",
            font=("Segoe UI", 9), cursor="hand2", padx=8,
        ).pack(side=tk.RIGHT, padx=(4, 0))

        self._scroll_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            toolbar, text="Defiler automatiquement",
            variable=self._scroll_var, bg="#1E1E1E", fg="#BDBDBD",
            selectcolor="#424242", activebackground="#1E1E1E",
            font=("Segoe UI", 9),
        ).pack(side=tk.RIGHT, padx=8)

        # Text + scrollbars
        frame = tk.Frame(win, bg="#1E1E1E")
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        vsb = tk.Scrollbar(frame)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb = tk.Scrollbar(frame, orient=tk.HORIZONTAL)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)

        text = tk.Text(
            frame,
            bg="#121212", fg="#E0E0E0",
            font=("Consolas", 9), relief="flat",
            state=tk.DISABLED, wrap=tk.NONE,
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set,
        )
        text.pack(fill=tk.BOTH, expand=True)
        vsb.config(command=text.yview)
        hsb.config(command=text.xview)
        self._text = text

        for level, color in _LEVEL_COLORS.items():
            text.tag_config(level, foreground=color)

    # --- Content ---

    def _load_file(self):
        """Load existing file content as plain text (no live coloring - file may span restarts)."""
        try:
            with open(log_setup.get_log_file(), encoding="utf-8", errors="replace") as f:
                content = f.read()
        except FileNotFoundError:
            return
        if not content:
            return
        self._text.configure(state=tk.NORMAL)
        self._text.insert(tk.END, content, "INFO")
        self._text.configure(state=tk.DISABLED)
        if self._scroll_var.get():
            self._text.see(tk.END)

    def _poll(self):
        """Drain the live queue and append new records with colors."""
        if not (self._win and self._win.winfo_exists()):
            return
        try:
            while True:
                record = log_setup.live_queue.get_nowait()
                line = _FMT.format(record) + "\n"
                level = record.levelname if record.levelname in _LEVEL_COLORS else "INFO"
                self._text.configure(state=tk.NORMAL)
                self._text.insert(tk.END, line, level)
                self._text.configure(state=tk.DISABLED)
        except Exception:
            pass
        if self._scroll_var.get():
            self._text.see(tk.END)
        self._poll_job = self._win.after(250, self._poll)

    def _clear(self):
        self._text.configure(state=tk.NORMAL)
        self._text.delete("1.0", tk.END)
        self._text.configure(state=tk.DISABLED)

    def _on_close(self):
        if self._poll_job:
            self._win.after_cancel(self._poll_job)
            self._poll_job = None
        self._win.destroy()
        self._win = None
        self._text = None
