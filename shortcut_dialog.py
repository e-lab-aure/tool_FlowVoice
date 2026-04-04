import logging
import tkinter as tk

from pynput import keyboard as kb

_log = logging.getLogger(__name__)

# Maps canonical pynput Key -> pynput hotkey token
_MOD_KEYS = {
    kb.Key.ctrl:    "<ctrl>",
    kb.Key.ctrl_l:  "<ctrl>",
    kb.Key.ctrl_r:  "<ctrl>",
    kb.Key.alt:     "<alt>",
    kb.Key.alt_l:   "<alt>",
    kb.Key.alt_r:   "<alt>",
    kb.Key.alt_gr:  "<alt>",
    kb.Key.shift:   "<shift>",
    kb.Key.shift_l: "<shift>",
    kb.Key.shift_r: "<shift>",
    kb.Key.cmd:     "<cmd>",
    kb.Key.cmd_l:   "<cmd>",
    kb.Key.cmd_r:   "<cmd>",
}

# Canonical modifier order for display
_MOD_ORDER = ["<ctrl>", "<alt>", "<shift>", "<cmd>"]


def _key_to_str(key) -> str | None:
    """Convert a canonical pynput key to its hotkey string fragment."""
    # Named special key (Key.space, Key.f1, ...)
    if isinstance(key, kb.Key):
        return f"<{key.name}>"
    if isinstance(key, kb.KeyCode):
        # Normal printable key (no modifier held)
        if key.char:
            return key.char.lower()
        # When a modifier is held, .char is None but .vk holds the virtual key code.
        # Letter keys: VK 65-90 (A-Z), digit keys: VK 48-57 (0-9)
        if key.vk is not None:
            vk = key.vk
            if 65 <= vk <= 90:
                return chr(vk).lower()
            if 48 <= vk <= 57:
                return chr(vk)
    return None


def _build_combo(mods: set, main: str) -> str | None:
    if not mods or not main:
        return None
    ordered = [t for t in _MOD_ORDER if t in mods]
    return "+".join(ordered + [main])


class ShortcutCaptureDialog:
    """
    Modal dialog that captures a keyboard shortcut.

    Uses a pynput low-level keyboard hook for capture - tkinter key bindings
    miss keys on Windows when Ctrl/Alt are held (AltGr interception, IME, etc.).
    The pynput listener is stopped as soon as the dialog closes.

    Calls on_confirm(hotkey_str) on OK with a valid combo.
    Calls on_cancel() otherwise.
    """

    def __init__(self, root: tk.Tk, current_hotkey: str, on_confirm, on_cancel):
        self._root = root
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._pending: str | None = None
        self._held_mods: set = set()
        self._capture_listener: kb.Listener | None = None

        win = tk.Toplevel(root)
        win.title("Changer le raccourci")
        win.resizable(False, False)
        win.grab_set()
        win.attributes("-topmost", True)
        win.configure(bg="#1E1E1E")
        win.protocol("WM_DELETE_WINDOW", self._cancel)
        self._win = win

        self._instruction = tk.Label(
            win,
            text="Cliquez sur le champ ci-dessous pour saisir un raccourci :",
            bg="#1E1E1E", fg="#BDBDBD",
            font=("Segoe UI", 10),
        )
        self._instruction.pack(pady=(18, 4), padx=24)

        # Secondary hint line - shown once listening starts
        self._hint = tk.Label(
            win,
            text="",
            bg="#1E1E1E", fg="#616161",
            font=("Segoe UI", 9, "italic"),
        )
        self._hint.pack(pady=(0, 4), padx=24)

        self._display = tk.Label(
            win,
            text=current_hotkey,
            bg="#2C2C2C", fg="#757575",
            font=("Segoe UI", 13, "bold"),
            width=28, pady=10, relief="flat",
            cursor="hand2",
        )
        self._display.pack(pady=(0, 14), padx=24)
        self._display.bind("<Button-1>", self._start_listening)

        btn_frame = tk.Frame(win, bg="#1E1E1E")
        btn_frame.pack(pady=(0, 18))
        self._ok_btn = tk.Button(
            btn_frame, text="OK", width=9,
            command=self._ok,
            bg="#424242", fg="#757575", relief="flat",
            font=("Segoe UI", 10),
            state=tk.DISABLED,
        )
        self._ok_btn.pack(side=tk.LEFT, padx=6)
        tk.Button(
            btn_frame, text="Annuler", width=9,
            command=self._cancel,
            bg="#616161", fg="white", relief="flat",
            font=("Segoe UI", 10), cursor="hand2",
        ).pack(side=tk.LEFT, padx=6)

        win.focus_force()

    # --- Listening ---

    def _start_listening(self, _event=None):
        self._pending = None
        self._held_mods.clear()
        self._instruction.config(text="Maintenez vos modificateurs (Ctrl, Alt...) :")
        self._hint.config(text="puis appuyez sur une touche principale - lettre, Espace, F1...")
        self._display.config(text="En attente...", fg="#FB8C00")
        self._ok_btn.config(state=tk.DISABLED, bg="#424242", fg="#757575", cursor="")
        self._stop_capture_listener()
        self._start_capture_listener()
        _log.debug("shortcut capture: pynput listener started")

    def _start_capture_listener(self):
        # These callbacks run on pynput's thread - use win.after() for UI access.
        dialog = self

        def on_press(key):
            try:
                try:
                    canonical = dialog._capture_listener.canonical(key)
                except Exception:
                    canonical = key

                _log.debug(
                    "shortcut capture: raw on_press - key=%r canonical=%r char=%r vk=%r",
                    key, canonical,
                    getattr(canonical, "char", None),
                    getattr(canonical, "vk", None),
                )

                mod = _MOD_KEYS.get(canonical)
                if mod:
                    dialog._held_mods.add(mod)
                    _log.debug("shortcut capture: modifier held - mods=%s", dialog._held_mods)
                    preview = "+".join(t.strip("<>").upper() for t in _MOD_ORDER if t in dialog._held_mods)
                    try:
                        dialog._win.after(0, lambda p=preview: (
                            dialog._display.config(text=f"{p} + ...", fg="#FB8C00"),
                            dialog._hint.config(text="appuyez maintenant sur une touche principale"),
                        ))
                    except Exception:
                        pass
                    return

                main = _key_to_str(canonical)
                _log.debug("shortcut capture: main key - canonical=%r str=%r mods=%s", canonical, main, dialog._held_mods)
                if main and dialog._held_mods:
                    combo = _build_combo(dialog._held_mods, main)
                    if combo:
                        _log.info("shortcut capture: combo ready - %r", combo)
                        dialog._pending = combo
                        try:
                            dialog._win.after(0, lambda c=combo: (
                                dialog._display.config(text=c, fg="#4FC3F7"),
                                dialog._hint.config(text="Raccourci capture - cliquez OK pour confirmer"),
                                dialog._ok_btn.config(state=tk.NORMAL, bg="#4CAF50", fg="white", cursor="hand2"),
                            ))
                        except Exception:
                            pass
                elif main and not dialog._held_mods:
                    _log.debug("shortcut capture: main key without modifiers - ignored (%r)", main)
                    try:
                        dialog._win.after(0, lambda: dialog._hint.config(
                            text="Maintenez d'abord un modificateur (Ctrl, Alt...)"
                        ))
                    except Exception:
                        pass
                elif not main:
                    _log.warning("shortcut capture: unrecognised key - canonical=%r (no str repr)", canonical)
            except Exception as exc:
                _log.error("shortcut capture: on_press unhandled error - %s", exc, exc_info=True)

        def on_release(key):
            try:
                try:
                    canonical = dialog._capture_listener.canonical(key)
                except Exception:
                    canonical = key
                mod = _MOD_KEYS.get(canonical)
                if mod:
                    dialog._held_mods.discard(mod)
            except Exception as exc:
                _log.error("shortcut capture: on_release error - %s", exc, exc_info=True)

        self._capture_listener = kb.Listener(on_press=on_press, on_release=on_release)
        self._capture_listener.start()

    def _stop_capture_listener(self):
        if self._capture_listener:
            try:
                self._capture_listener.stop()
            except Exception:
                pass
            self._capture_listener = None

    # --- Actions ---

    def _ok(self):
        self._stop_capture_listener()
        if self._pending:
            _log.info("shortcut capture: confirmed - %r", self._pending)
            self._on_confirm(self._pending)
        else:
            _log.info("shortcut capture: OK with no combo - cancelling")
            self._on_cancel()
        self._win.destroy()

    def _cancel(self):
        self._stop_capture_listener()
        _log.info("shortcut capture: cancelled")
        self._on_cancel()
        if self._win.winfo_exists():
            self._win.destroy()
