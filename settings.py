import json
import os
import winreg

from dotenv import load_dotenv

load_dotenv()

_DIR = os.path.dirname(os.path.abspath(__file__))
_SETTINGS_FILE = os.path.join(_DIR, "settings.json")
_APP_NAME = "FlowVoice"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

_DEFAULTS = {
    "enabled": True,
    # Fall back to env vars so existing .env setups keep working
    "language": os.environ.get("FLOWVOICE_LANGUAGE", "auto"),
    "hotkey": os.environ.get("FLOWVOICE_HOTKEY", "<ctrl>+<space>"),
    "host": os.environ.get("FLOWVOICE_HOST", "localhost"),
    "port": int(os.environ.get("FLOWVOICE_PORT", "5000")),
}


def load() -> dict:
    if os.path.exists(_SETTINGS_FILE):
        try:
            with open(_SETTINGS_FILE, encoding="utf-8") as f:
                return {**_DEFAULTS, **json.load(f)}
        except Exception:
            pass
    return dict(_DEFAULTS)


def save(data: dict) -> None:
    with open(_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_startup_enabled() -> bool:
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY)
        winreg.QueryValueEx(key, _APP_NAME)
        winreg.CloseKey(key)
        return True
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> None:
    key = winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
    )
    if enabled:
        pythonw = os.path.join(_DIR, ".venv", "Scripts", "pythonw.exe")
        script = os.path.join(_DIR, "flowvoice.py")
        winreg.SetValueEx(key, _APP_NAME, 0, winreg.REG_SZ, f'"{pythonw}" "{script}"')
    else:
        try:
            winreg.DeleteValue(key, _APP_NAME)
        except OSError:
            pass
    winreg.CloseKey(key)
