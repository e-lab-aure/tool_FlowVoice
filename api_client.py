import requests
from requests.exceptions import RequestException


class TranscriptionError(Exception):
    pass


def transcribe(wav_bytes: bytes, api_url: str, language: str, preprocess: bool) -> str:
    """
    Send WAV bytes to /api/transcribe-live.
    Returns transcript string.
    Raises TranscriptionError on any failure.
    """
    if not wav_bytes:
        raise TranscriptionError("No audio data recorded.")

    files = {"audio": ("recording.wav", wav_bytes, "audio/wav")}
    data = {
        "language": language,
        "preprocess": "true" if preprocess else "false",
    }

    try:
        response = requests.post(api_url, files=files, data=data, timeout=60)
    except RequestException as exc:
        raise TranscriptionError(f"Network error: {exc}") from exc

    if response.status_code != 200:
        try:
            error_msg = response.json().get("error", "Unknown server error")
        except Exception:
            error_msg = f"HTTP {response.status_code}"
        raise TranscriptionError(error_msg)

    try:
        payload = response.json()
        return payload.get("transcript", "")
    except Exception as exc:
        raise TranscriptionError(f"Invalid response from server: {exc}") from exc
