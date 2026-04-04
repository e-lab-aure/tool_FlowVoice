import tkinter as tk

_MODIFIER_KEYSYMS = {
    "control_l", "control_r",
    "alt_l", "alt_r",
    "shift_l", "shift_r",
    "super_l", "super_r",
    "caps_lock", "num_lock", "scroll_lock",
}

# Maps tkinter keysym -> pynput modifier token (deduplicated by value)
_MODIFIER_TO_PYNPUT = {
    "control_l": "<ctrl>",
    "control_r": "<ctrl>",
    "alt_l": "<alt>",
    "alt_r": "<alt>",
    "shift_l": "<shift>",
    "shift_r": "<shift>",
    "super_l": "<cmd>",
    "super_r": "<cmd>",
}

_SPECIAL_TO_PYNPUT = {
    "space": "<space>",
    "return": "<enter>",
    "tab": "<tab>",
    "escape": "<esc>",
    "backspace": "<backspace>",
    "delete": "<delete>",
    "home": "<home>",
    "end": "<end>",
    "prior": "<page_up>",
    "next": "<page_down>",
    "up": "<up>",
    "down": "<down>",
    "left": "<left>",
    "right": "<right>",
    **{f"f{i}": f"<f{i}>" for i in range(1, 13)},
}

# Canonical modifier order for display
_MOD_ORDER = ["<ctrl>", "<alt>", "<shift>", "<cmd>"]


def _build_combo(modifiers: set, main_key: str) -> str | None:
    if not modifiers or not main_key:
        return None
    seen = []
    for token in _MOD_ORDER:
        if token in modifiers and token not in seen:
            seen.append(token)
    key = _SPECIAL_TO_PYNPUT.get(main_key, main_key)
    return "+".join(seen + [key])


class ShortcutCaptureDialog:
    """
    Modal dialog that captures a keyboard shortcut combination.
    Calls on_confirm(hotkey_str) when OK is pressed with a valid combo.
    Calls on_cancel() when dismissed without confirming.
    """

    def __init__(self, root: tk.Tk, current_hotkey: str, on_confirm, on_cancel):
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._held_mods: set = set()
        self._pending: str | None = None

        win = tk.Toplevel(root)
        win.title("Changer le raccourci")
        win.resizable(False, False)
        win.grab_set()
        win.attributes("-topmost", True)
        win.configure(bg="#1E1E1E")
        win.protocol("WM_DELETE_WINDOW", self._cancel)
        self._win = win

        tk.Label(
            win,
            text="Appuyez sur votre combinaison de touches :",
            bg="#1E1E1E", fg="#BDBDBD",
            font=("Segoe UI", 10),
        ).pack(pady=(18, 6), padx=24)

        self._display = tk.Label(
            win,
            text=current_hotkey,
            bg="#2C2C2C", fg="#4FC3F7",
            font=("Segoe UI", 13, "bold"),
            width=28, pady=10, relief="flat",
        )
        self._display.pack(pady=(0, 14), padx=24)

        btn_frame = tk.Frame(win, bg="#1E1E1E")
        btn_frame.pack(pady=(0, 18))
        tk.Button(
            btn_frame, text="OK", width=9,
            command=self._ok,
            bg="#4CAF50", fg="white", relief="flat",
            font=("Segoe UI", 10), cursor="hand2",
        ).pack(side=tk.LEFT, padx=6)
        tk.Button(
            btn_frame, text="Annuler", width=9,
            command=self._cancel,
            bg="#616161", fg="white", relief="flat",
            font=("Segoe UI", 10), cursor="hand2",
        ).pack(side=tk.LEFT, padx=6)

        # Bind on every widget in the hierarchy - child widgets (Button, Label)
        # can steal focus and stop events from reaching the Toplevel alone.
        self._bind_keys_recursive(win)

        # focus_force() is required here: when opened from the system tray,
        # our process does not own the OS foreground window, so focus_set()
        # would be silently ignored by Windows.
        win.focus_force()
        # Second call after the event loop ticks, in case pystray's menu
        # teardown reclaims focus after our first request.
        win.after(80, lambda: win.focus_force() if win.winfo_exists() else None)

    def _bind_keys_recursive(self, widget):
        widget.bind("<KeyPress>", self._key_press, add=True)
        widget.bind("<KeyRelease>", self._key_release, add=True)
        for child in widget.winfo_children():
            self._bind_keys_recursive(child)

    def _key_press(self, event):
        sym = event.keysym.lower()
        if sym in _MODIFIER_TO_PYNPUT:
            self._held_mods.add(_MODIFIER_TO_PYNPUT[sym])
        elif sym not in _MODIFIER_KEYSYMS:
            combo = _build_combo(self._held_mods, sym)
            if combo:
                self._pending = combo
                self._display.config(text=combo, fg="#4FC3F7")

    def _key_release(self, event):
        sym = event.keysym.lower()
        token = _MODIFIER_TO_PYNPUT.get(sym)
        if token:
            self._held_mods.discard(token)

    def _ok(self):
        if self._pending:
            self._on_confirm(self._pending)
        else:
            self._on_cancel()
        self._win.destroy()

    def _cancel(self):
        self._on_cancel()
        if self._win.winfo_exists():
            self._win.destroy()
