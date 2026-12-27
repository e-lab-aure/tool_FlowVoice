import tkinter as tk
from enum import Enum, auto

import win32api
import win32con


class OverlayState(Enum):
    RECORDING = auto()
    PROCESSING = auto()
    DONE = auto()
    ERROR = auto()


_COLORS = {
    OverlayState.RECORDING:  "#E53935",
    OverlayState.PROCESSING: "#FB8C00",
    OverlayState.DONE:       "#43A047",
    OverlayState.ERROR:      "#B71C1C",
}

_LABELS = {
    OverlayState.RECORDING:  "Recording...",
    OverlayState.PROCESSING: "Transcribing...",
    OverlayState.DONE:       "Done",
    OverlayState.ERROR:      "Error",
}

_WIN_W = 240
_WIN_H = 56


def _get_work_area():
    """Return (x, y, right, bottom) of the work area on the monitor under the cursor."""
    try:
        cursor_pos = win32api.GetCursorPos()
        monitor = win32api.MonitorFromPoint(cursor_pos, win32con.MONITOR_DEFAULTTONEAREST)
        info = win32api.GetMonitorInfo(monitor)
        return info["Work"]
    except Exception:
        return (0, 0, 1920, 1040)


class Overlay:
    """Frameless always-on-top floating window driven by state. Main-thread only."""

    def __init__(self, root: tk.Tk):
        self._root = root
        self._win: tk.Toplevel | None = None
        self._anim_job = None
        self._hide_job = None

    def show(self, state: OverlayState, message: str = "", hide_after_ms: int | None = None):
        """Create or update the overlay. Must be called from the main thread."""
        self._cancel_hide()
        if self._win is None:
            self._build_window()
        self._apply_state(state, message)
        if hide_after_ms is not None:
            self._hide_job = self._root.after(hide_after_ms, self.hide)

    def hide(self):
        """Destroy the overlay. Must be called from the main thread."""
        self._cancel_hide()
        self._cancel_animation()
        if self._win:
            self._win.destroy()
            self._win = None

    def _build_window(self):
        win = tk.Toplevel(self._root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-alpha", 0.93)
        win.configure(bg="#1E1E1E")

        work = _get_work_area()
        x = work[2] - _WIN_W - 20
        y = work[3] - _WIN_H - 20
        win.geometry(f"{_WIN_W}x{_WIN_H}+{x}+{y}")

        self._canvas = tk.Canvas(
            win, width=22, height=22, bg="#1E1E1E", highlightthickness=0
        )
        self._canvas.pack(side=tk.LEFT, padx=(14, 6), pady=17)

        self._label = tk.Label(
            win, text="", fg="white", bg="#1E1E1E",
            font=("Segoe UI", 11), anchor="w",
        )
        self._label.pack(side=tk.LEFT, pady=17, fill=tk.X, expand=True)

        self._win = win

    def _apply_state(self, state: OverlayState, message: str):
        self._cancel_animation()
        color = _COLORS[state]
        text = message if message else _LABELS[state]
        self._label.config(text=text)

        if state == OverlayState.RECORDING:
            self._animate_pulse(color, phase=True)
        elif state == OverlayState.PROCESSING:
            self._canvas.delete("all")
            self._canvas.create_oval(2, 2, 20, 20, fill=color, outline="")
            self._animate_dots(0)
        else:
            self._canvas.delete("all")
            self._canvas.create_oval(2, 2, 20, 20, fill=color, outline="")

    def _animate_pulse(self, color: str, phase: bool):
        self._canvas.delete("all")
        if phase:
            self._canvas.create_oval(2, 2, 20, 20, fill=color, outline="")
        else:
            self._canvas.create_oval(6, 6, 16, 16, fill=color, outline="")
        self._anim_job = self._root.after(
            500, lambda: self._animate_pulse(color, not phase)
        )

    def _animate_dots(self, count: int):
        dots = "." * ((count % 3) + 1)
        self._label.config(text=f"Transcribing{dots}")
        self._anim_job = self._root.after(
            400, lambda: self._animate_dots(count + 1)
        )

    def _cancel_hide(self):
        if self._hide_job:
            self._root.after_cancel(self._hide_job)
            self._hide_job = None

    def _cancel_animation(self):
        if self._anim_job:
            self._root.after_cancel(self._anim_job)
            self._anim_job = None
