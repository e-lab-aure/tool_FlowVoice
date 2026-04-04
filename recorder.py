import io
import threading

import numpy as np
import sounddevice as sd
import soundfile as sf

SAMPLE_RATE = 16000
CHANNELS = 1
DTYPE = "float32"
MIN_DURATION_SECS = 0.5


class Recorder:
    """Captures audio from the default input device into WAV bytes in memory."""

    def __init__(self, max_duration: int):
        self._max_duration = max_duration
        self._frames: list = []
        self._stream: sd.InputStream | None = None
        self._lock = threading.Lock()
        self._recording = False

    def start(self):
        self._frames = []
        self._recording = True
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype=DTYPE,
            callback=self._audio_callback,
        )
        self._stream.start()

    def _audio_callback(self, indata, frames, time, status):
        if self._recording:
            with self._lock:
                self._frames.append(indata.copy())

    def stop(self) -> bytes:
        """Stop recording and return WAV bytes, or b'' if audio is too short."""
        self._recording = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        return self._encode_wav()

    def _encode_wav(self) -> bytes:
        if not self._frames:
            return b""

        with self._lock:
            audio = np.concatenate(self._frames, axis=0)

        duration = len(audio) / SAMPLE_RATE
        if duration < MIN_DURATION_SECS:
            return b""

        max_samples = self._max_duration * SAMPLE_RATE
        audio = audio[:max_samples]

        buf = io.BytesIO()
        sf.write(buf, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
        buf.seek(0)
        return buf.read()
