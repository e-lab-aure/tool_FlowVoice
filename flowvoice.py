import threading
import tkinter as tk

import win32gui

import settings as _settings
from api_client import TranscriptionError, transcribe
from config import load_config
from hotkey_listener import HotkeyListener
from overlay import Overlay, OverlayState
from paste_helper import paste_to_window
from recorder import Recorder
from shortcut_dialog import ShortcutCaptureDialog
from tray import Tray


class _State:
    IDLE = "idle"
    RECORDING = "recording"
    PROCESSING = "processing"


class FlowVoice:
    def __init__(self):
        self._config = load_config()
        self._s = _settings.load()
        self._state = _State.IDLE
        self._state_lock = threading.Lock()
        self._captured_hwnd: int = 0

        self._root = tk.Tk()
        self._root.withdraw()

        self._overlay = Overlay(self._root)
        self._recorder = Recorder(self._config.max_duration)
        self._listener: HotkeyListener | None = None

        self._tray = Tray(
            get_settings=lambda: self._s,
            on_toggle_enabled=lambda: self._root.after(0, self._toggle_enabled),
            on_set_language=lambda lang: self._root.after(0, lambda: self._set_language(lang)),
            on_change_shortcut=lambda: self._root.after(0, self._show_shortcut_dialog),
            on_toggle_startup=lambda: self._root.after(0, self._toggle_startup),
            on_quit=lambda: self._root.after(0, self._quit),
        )

        threading.Thread(target=self._warmup, daemon=True).start()

    def _warmup(self):
        import requests
        try:
            requests.get(
                f"http://{self._config.host}:{self._config.port}/languages",
                timeout=5,
            )
        except Exception:
            pass

    def run(self):
        if self._s["enabled"]:
            self._start_listener()
        self._tray.start()
        self._root.mainloop()
        self._stop_listener()
        self._tray.stop()

    # --- Listener lifecycle ---

    def _start_listener(self):
        self._listener = HotkeyListener(
            self._s["hotkey"],
            on_press=self._on_hotkey_press,
            on_release=self._on_hotkey_release,
        )
        self._listener.start()

    def _stop_listener(self):
        if self._listener:
            self._listener.stop()
            self._listener = None

    # --- Tray actions (always called on main thread via root.after) ---

    def _toggle_enabled(self):
        self._s["enabled"] = not self._s["enabled"]
        _settings.save(self._s)
        if self._s["enabled"]:
            self._start_listener()
        else:
            self._stop_listener()
            self._overlay.hide()
            with self._state_lock:
                self._state = _State.IDLE
        self._tray.refresh()

    def _set_language(self, language: str):
        self._s["language"] = language
        _settings.save(self._s)

    def _show_shortcut_dialog(self):
        # Pause listener so it doesn't intercept keystrokes during capture
        self._stop_listener()
        ShortcutCaptureDialog(
            self._root,
            current_hotkey=self._s["hotkey"],
            on_confirm=self._apply_hotkey,
            on_cancel=self._restore_listener,
        )

    def _apply_hotkey(self, hotkey: str):
        self._s["hotkey"] = hotkey
        _settings.save(self._s)
        self._restore_listener()

    def _restore_listener(self):
        if self._s["enabled"]:
            self._start_listener()

    def _toggle_startup(self):
        _settings.set_startup_enabled(not _settings.get_startup_enabled())

    def _quit(self):
        self._stop_listener()
        self._overlay.hide()
        self._root.after(100, self._root.quit)

    # --- Hotkey callbacks (called on pynput thread) ---

    def _on_hotkey_press(self):
        with self._state_lock:
            if self._state != _State.IDLE:
                return
            self._captured_hwnd = win32gui.GetForegroundWindow()
            self._state = _State.RECORDING
        self._recorder.start()
        self._root.after(0, lambda: self._overlay.show(OverlayState.RECORDING))

    def _on_hotkey_release(self):
        with self._state_lock:
            if self._state != _State.RECORDING:
                return
            self._state = _State.PROCESSING
        self._root.after(0, lambda: self._overlay.show(OverlayState.PROCESSING))
        threading.Thread(target=self._process_audio, daemon=True).start()

    # --- Audio processing ---

    def _process_audio(self):
        wav_bytes = self._recorder.stop()
        try:
            transcript = transcribe(
                wav_bytes,
                self._config.api_url,
                self._s["language"],
                self._config.preprocess,
            )
            if transcript:
                self._root.after(0, lambda t=transcript: self._on_success(t))
            else:
                self._root.after(0, lambda: self._on_error("Aucune parole detectee."))
        except TranscriptionError as exc:
            self._root.after(0, lambda msg=str(exc): self._on_error(msg))

    def _on_success(self, transcript: str):
        preview = transcript[:36] + "..." if len(transcript) > 36 else transcript
        self._overlay.show(OverlayState.DONE, preview)
        hwnd = self._captured_hwnd
        threading.Thread(
            target=paste_to_window, args=(hwnd, transcript), daemon=True
        ).start()
        with self._state_lock:
            self._state = _State.IDLE
        self._root.after(1500, self._overlay.hide)

    def _on_error(self, message: str):
        self._overlay.show(OverlayState.ERROR, message)
        with self._state_lock:
            self._state = _State.IDLE
        self._root.after(3000, self._overlay.hide)


if __name__ == "__main__":
    FlowVoice().run()
