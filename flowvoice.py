import logging
import threading
import tkinter as tk

import win32gui

import log_setup
import settings as _settings
from api_client import TranscriptionError, transcribe
from config import load_config
from hotkey_listener import HotkeyListener
from log_viewer import LogViewer
from overlay import Overlay, OverlayState
from paste_helper import paste_to_window
from recorder import Recorder
from server_dialog import ServerDialog
from shortcut_dialog import ShortcutCaptureDialog
from tray import Tray

log_setup.setup()
_log = logging.getLogger(__name__)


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
        self._log_viewer = LogViewer(self._root)

        self._tray = Tray(
            get_settings=lambda: self._s,
            on_toggle_enabled=lambda: self._root.after(0, self._toggle_enabled),
            on_set_language=lambda lang: self._root.after(0, lambda: self._set_language(lang)),
            on_change_shortcut=lambda: self._root.after(0, self._show_shortcut_dialog),
            on_toggle_startup=lambda: self._root.after(0, self._toggle_startup),
            on_show_logs=lambda: self._root.after(0, self._log_viewer.show),
            on_show_server=lambda: self._root.after(0, self._show_server_dialog),
            on_quit=lambda: self._root.after(0, self._quit),
        )

        _log.info("FlowVoice started - hotkey=%r language=%r enabled=%s",
                  self._s["hotkey"], self._s["language"], self._s["enabled"])

        threading.Thread(target=self._warmup, daemon=True).start()

    def _warmup(self):
        import requests
        try:
            requests.get(
                f"http://{self._s['host']}:{self._s['port']}/languages",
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
        # A listener left running would keep firing even once FlowVoice is disabled
        self._stop_listener()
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
        # The key release will never be seen: drop the recording and free the microphone
        with self._state_lock:
            if self._state != _State.RECORDING:
                return
            self._state = _State.IDLE
        self._overlay.hide()
        self._recorder.stop()

    # --- Tray actions (always called on main thread via root.after) ---

    def _toggle_enabled(self):
        self._s["enabled"] = not self._s["enabled"]
        _settings.save(self._s)
        _log.info("enabled toggled -> %s", self._s["enabled"])
        if self._s["enabled"]:
            self._start_listener()
        else:
            self._stop_listener()
        self._tray.refresh()

    def _set_language(self, language: str):
        _log.info("language changed -> %r", language)
        self._s["language"] = language
        _settings.save(self._s)

    def _show_shortcut_dialog(self):
        _log.info("opening shortcut dialog (listener paused)")
        self._stop_listener()
        ShortcutCaptureDialog(
            self._root,
            current_hotkey=self._s["hotkey"],
            on_confirm=self._apply_hotkey,
            on_cancel=self._restore_listener,
        )

    def _apply_hotkey(self, hotkey: str):
        _log.info("hotkey updated -> %r", hotkey)
        self._s["hotkey"] = hotkey
        _settings.save(self._s)
        self._restore_listener()

    def _restore_listener(self):
        _log.debug("restoring listener (enabled=%s)", self._s["enabled"])
        if self._s["enabled"]:
            self._start_listener()

    def _show_server_dialog(self):
        _log.info("opening server dialog")
        ServerDialog(
            self._root,
            current_host=self._s["host"],
            current_port=self._s["port"],
            on_save=self._apply_server,
            on_cancel=lambda: None,
        )

    def _apply_server(self, host: str, port: int):
        _log.info("server updated -> %s:%s", host, port)
        self._s["host"] = host
        self._s["port"] = port
        _settings.save(self._s)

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
                _log.debug("hotkey press ignored - state=%s", self._state)
                return
            self._captured_hwnd = win32gui.GetForegroundWindow()
            self._state = _State.RECORDING
        _log.info("recording started (hwnd=%s)", self._captured_hwnd)
        try:
            self._recorder.start()
        except Exception:
            _log.exception("could not start recording")
            self._root.after(0, lambda: self._on_error("Micro indisponible"))
            return
        self._root.after(0, lambda: self._overlay.show(OverlayState.RECORDING))

    def _on_hotkey_release(self):
        with self._state_lock:
            if self._state != _State.RECORDING:
                _log.debug("hotkey release ignored - state=%s", self._state)
                return
            self._state = _State.PROCESSING
        _log.info("recording stopped - starting transcription")
        self._root.after(0, lambda: self._overlay.show(OverlayState.PROCESSING))
        threading.Thread(target=self._process_audio, daemon=True).start()

    # --- Audio processing ---

    def _process_audio(self):
        api_url = f"http://{self._s['host']}:{self._s['port']}/api/transcribe-live"
        try:
            wav_bytes = self._recorder.stop()
            truncated = self._recorder.truncated
            _log.debug("audio encoded - size=%d bytes", len(wav_bytes))
            transcript = transcribe(
                wav_bytes,
                api_url,
                self._s["language"],
                self._config.preprocess,
            )
            if transcript:
                _log.info("transcription success - %d chars", len(transcript))
                self._root.after(
                    0, lambda t=transcript: self._on_success(t, truncated)
                )
            else:
                _log.warning("transcription returned empty result")
                self._root.after(0, lambda: self._on_error("Aucune parole detectee."))
        except TranscriptionError as exc:
            _log.error("transcription error: %s", exc)
            self._root.after(0, lambda msg=str(exc): self._on_error(msg))
        except Exception:
            # Without this the state would stay PROCESSING and block every later dictation
            _log.exception("unexpected error while processing audio")
            self._root.after(0, lambda: self._on_error("Erreur - voir les journaux"))

    def _on_success(self, transcript: str, truncated: bool = False):
        if truncated:
            # The tail of the dictation was dropped - say so rather than showing
            # a normal preview that hides the loss.
            self._overlay.show(
                OverlayState.ERROR,
                f"Coupe a {self._config.max_duration}s - fin perdue",
                hide_after_ms=3000,
            )
        else:
            preview = transcript[:36] + "..." if len(transcript) > 36 else transcript
            self._overlay.show(OverlayState.DONE, preview, hide_after_ms=1500)
        hwnd = self._captured_hwnd
        threading.Thread(
            target=self._paste, args=(hwnd, transcript), daemon=True
        ).start()
        with self._state_lock:
            self._state = _State.IDLE

    def _paste(self, hwnd: int, transcript: str):
        try:
            paste_to_window(hwnd, transcript)
        except Exception:
            _log.exception("paste failed (hwnd=%s)", hwnd)
            self._root.after(0, lambda: self._overlay.show(
                OverlayState.ERROR, "Echec - collez avec Ctrl+V", hide_after_ms=3000,
            ))

    def _on_error(self, message: str):
        self._overlay.show(OverlayState.ERROR, message, hide_after_ms=3000)
        with self._state_lock:
            self._state = _State.IDLE


if __name__ == "__main__":
    FlowVoice().run()
