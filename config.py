import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    preprocess: bool
    max_duration: int


def load_config() -> Config:
    preprocess = os.environ.get("FLOWVOICE_PREPROCESS", "false").lower() == "true"
    max_duration = int(os.environ.get("FLOWVOICE_MAX_DURATION", "600"))
    return Config(preprocess, max_duration)
