import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    host: str
    port: int
    language: str
    hotkey: str
    preprocess: bool
    max_duration: int
    api_url: str


def load_config() -> Config:
    host = os.environ.get("FLOWVOICE_HOST", "localhost")
    port = int(os.environ.get("FLOWVOICE_PORT", "5000"))
    language = os.environ.get("FLOWVOICE_LANGUAGE", "auto")
    hotkey = os.environ.get("FLOWVOICE_HOTKEY", "<ctrl>+<space>")
    preprocess = os.environ.get("FLOWVOICE_PREPROCESS", "false").lower() == "true"
    max_duration = int(os.environ.get("FLOWVOICE_MAX_DURATION", "600"))
    api_url = f"http://{host}:{port}/api/transcribe-live"
    return Config(host, port, language, hotkey, preprocess, max_duration, api_url)
