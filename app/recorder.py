"""Microphone capture via sounddevice. Produces in-memory WAV bytes."""
import io
import threading

import numpy as np
import sounddevice as sd
import soundfile as sf

SAMPLE_RATE = 16000
CHANNELS = 1


class Recorder:
    """Records mic audio into an in-memory buffer. Thread-safe start/stop."""

    def __init__(self):
        self._stream = None
        self._frames = []
        self._lock = threading.Lock()
        self._is_recording = False

    @property
    def is_recording(self) -> bool:
        return self._is_recording

    def start(self) -> None:
        with self._lock:
            if self._is_recording:
                return
            self._frames = []
            self._is_recording = True
            self._stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                dtype="int16",
                callback=self._callback,
            )
            self._stream.start()

    def _callback(self, indata, frames, time_info, status):  # noqa: ARG002
        with self._lock:
            if self._is_recording:
                self._frames.append(indata.copy())

    def stop(self):
        """Stop recording and return WAV bytes, or None if there's no audio."""
        with self._lock:
            if not self._is_recording:
                return None
            self._is_recording = False
            stream = self._stream
            self._stream = None
            frames = self._frames
            self._frames = []
        # Stop the stream outside the lock to avoid callbacks blocking.
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
        if not frames:
            return None
        audio = np.concatenate(frames, axis=0)
        buf = io.BytesIO()
        sf.write(buf, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
        buf.seek(0)
        return buf.getvalue()
