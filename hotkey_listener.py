import logging

from pynput import keyboard

_log = logging.getLogger(__name__)


class HotkeyListener:
    """
    Global hotkey listener with push-to-talk semantics.
    on_press fires when all keys in the combination are held down.
    on_release fires when any key of the combination is released while active.
    """

    def __init__(self, hotkey_str: str, on_press, on_release):
        self._required = set(keyboard.HotKey.parse(hotkey_str))
        self._held: set = set()
        self._active = False
        self._on_press_cb = on_press
        self._on_release_cb = on_release
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        _log.info("HotkeyListener created for %r (parsed: %s)", hotkey_str, self._required)

    def _canonical(self, key):
        return self._listener.canonical(key)

    def _on_press(self, key):
        try:
            canonical = self._canonical(key)
            self._held.add(canonical)
            if not self._active and self._required.issubset(self._held):
                self._active = True
                _log.debug("hotkey triggered: press")
                self._on_press_cb()
        except Exception as exc:
            _log.error("HotkeyListener._on_press error: %s", exc)

    def _on_release(self, key):
        try:
            canonical = self._canonical(key)
            if self._active and canonical in self._required:
                self._active = False
                _log.debug("hotkey triggered: release")
                self._on_release_cb()
            self._held.discard(canonical)
        except Exception as exc:
            _log.error("HotkeyListener._on_release error: %s", exc)

    def start(self):
        _log.info("HotkeyListener started")
        self._listener.start()

    def stop(self):
        _log.info("HotkeyListener stopped")
        self._listener.stop()
