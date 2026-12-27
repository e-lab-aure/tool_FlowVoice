import time

import win32api
import win32con
import win32gui

VK_CONTROL = 0x11
VK_V = 0x56
VK_UNASSIGNED = 0xE8
KEYEVENTF_KEYUP = 0x0002


def _write_clipboard(text: str) -> None:
    """Write text to clipboard, with fallback to win32clipboard."""
    try:
        import pyperclip
        pyperclip.copy(text)
    except Exception:
        import win32clipboard
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
        finally:
            win32clipboard.CloseClipboard()


def paste_to_window(hwnd: int, text: str) -> None:
    """
    Copy text to clipboard, restore focus to hwnd, simulate Ctrl+V.
    Runs in a worker thread - contains blocking sleeps.
    Raises if the window cannot be focused; the text then stays in the clipboard.
    """
    if not text:
        return

    _write_clipboard(text)

    # Let clipboard write propagate before focus switch
    time.sleep(0.05)

    # SW_RESTORE also un-maximizes, so only use it on a minimized window
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    if win32gui.GetForegroundWindow() != hwnd:
        # Windows refuses focus changes from a background process unless it sent
        # the last input, so send a key that no application reacts to
        win32api.keybd_event(VK_UNASSIGNED, 0, 0, 0)
        win32api.keybd_event(VK_UNASSIGNED, 0, KEYEVENTF_KEYUP, 0)
        win32gui.SetForegroundWindow(hwnd)

    # Let focus settle before sending keystrokes
    time.sleep(0.1)

    # Simulate Ctrl+V via raw win32 keybd_event - more reliable after SetForegroundWindow
    win32api.keybd_event(VK_CONTROL, 0, 0, 0)
    win32api.keybd_event(VK_V, 0, 0, 0)
    win32api.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
    win32api.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
