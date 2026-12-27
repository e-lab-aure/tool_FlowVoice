"""Regression tests. Run with: .venv\\Scripts\\python -m unittest"""
import logging
import queue
import threading
import time
import tkinter as tk
import unittest
from unittest import mock

import flowvoice
import log_setup
import paste_helper
from log_viewer import LogViewer
from overlay import Overlay, OverlayState


class PasteTest(unittest.TestCase):
    def _paste(self, iconic: bool, foreground: int):
        with mock.patch.object(paste_helper, "win32gui") as gui, \
                mock.patch.object(paste_helper, "win32api") as api, \
                mock.patch.object(paste_helper, "_write_clipboard"), \
                mock.patch.object(paste_helper.time, "sleep"):
            gui.IsIconic.return_value = iconic
            gui.GetForegroundWindow.return_value = foreground
            paste_helper.paste_to_window(42, "texte")
        return gui, [c.args[0] for c in api.keybd_event.call_args_list]

    def test_visible_window_keeps_its_size(self):
        gui, keys = self._paste(iconic=False, foreground=42)
        gui.ShowWindow.assert_not_called()
        gui.SetForegroundWindow.assert_not_called()
        self.assertEqual(keys, [0x11, 0x56, 0x56, 0x11])

    def test_minimized_window_is_restored(self):
        gui, keys = self._paste(iconic=True, foreground=7)
        gui.ShowWindow.assert_called_once()
        gui.SetForegroundWindow.assert_called_once_with(42)
        self.assertEqual(keys, [0xE8, 0xE8, 0x11, 0x56, 0x56, 0x11])


class TkTest(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def _pump(self, secs: float):
        end = time.time() + secs
        while time.time() < end:
            self.root.update()
            time.sleep(0.01)

    def test_old_hide_timer_does_not_close_next_recording(self):
        overlay = Overlay(self.root)
        overlay.show(OverlayState.DONE, "ok", hide_after_ms=50)
        overlay.show(OverlayState.RECORDING)
        self._pump(0.2)
        self.assertIsNotNone(overlay._win)
        overlay.show(OverlayState.DONE, "ok", hide_after_ms=50)
        self._pump(0.2)
        self.assertIsNone(overlay._win)

    def test_log_viewer_does_not_repeat_file_content(self):
        with mock.patch.object(log_setup, "live_queue", queue.Queue()) as live:
            live.put(logging.makeLogRecord({"msg": "queued before opening"}))
            viewer = LogViewer(self.root)
            viewer.show()
            self.addCleanup(viewer._on_close)
            self.assertNotIn("queued before opening", viewer._text.get("1.0", tk.END))


class StateTest(unittest.TestCase):
    def setUp(self):
        # Bypass __init__: it opens the tray icon and the real settings.
        app = flowvoice.FlowVoice.__new__(flowvoice.FlowVoice)
        app._s = {"host": "h", "port": 1, "language": "fr", "hotkey": "<alt>+x"}
        app._config = mock.Mock(max_duration=600, preprocess=False)
        app._state_lock = threading.Lock()
        app._root = mock.Mock()
        app._root.after.side_effect = lambda _ms, fn: fn()
        app._overlay = mock.Mock()
        app._recorder = mock.Mock(truncated=False)
        app._listener = mock.Mock()
        self.app = app

    def test_unexpected_error_does_not_block_next_dictation(self):
        self.app._state = flowvoice._State.PROCESSING
        self.app._recorder.stop.side_effect = RuntimeError("device lost")
        self.app._process_audio()
        self.assertEqual(self.app._state, flowvoice._State.IDLE)

    def test_missing_microphone_does_not_block_next_dictation(self):
        self.app._recorder.start.side_effect = RuntimeError("device -1")
        self.app._state = flowvoice._State.IDLE
        self.app._on_hotkey_press()
        self.assertEqual(self.app._state, flowvoice._State.IDLE)

    def test_stopping_listener_mid_recording_releases_microphone(self):
        self.app._state = flowvoice._State.RECORDING
        self.app._stop_listener()
        self.app._recorder.stop.assert_called_once()
        self.assertEqual(self.app._state, flowvoice._State.IDLE)

    def test_starting_listener_stops_previous_one(self):
        self.app._state = flowvoice._State.IDLE
        previous = self.app._listener
        with mock.patch.object(flowvoice, "HotkeyListener"):
            self.app._start_listener()
        previous.stop.assert_called_once()

    def test_failed_paste_is_reported(self):
        with mock.patch.object(flowvoice, "paste_to_window", side_effect=OSError):
            self.app._paste(42, "texte")
        self.assertEqual(self.app._overlay.show.call_args.args[0], OverlayState.ERROR)


if __name__ == "__main__":
    unittest.main()
