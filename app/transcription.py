"""Local, offline speech-to-text runtime.

The model is loaded lazily so installations that do not use voice input do not
pay the startup cost. faster-whisper downloads nothing during transcription;
the configured model must already exist in the local model cache.
"""
import threading
from pathlib import Path

from .config import settings


class TranscriptionRuntime:
    def __init__(self):
        self._lock = threading.Lock()
        self._model = None
        self._model_key = None

    def transcribe(self, audio_path: Path, language: str | None = None):
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Offline transcription is not installed. Install requirements-inference.txt."
            ) from exc

        model_name = settings.transcription_model
        model_path = Path(model_name)
        if not model_path.is_absolute():
            model_path = settings.models_dir / model_path
        key = str(model_path)
        with self._lock:
            if self._model is None or self._model_key != key:
                if not model_path.exists():
                    raise RuntimeError(
                        f"Offline transcription model is missing: {model_path}. "
                        "Place a faster-whisper model there or set NELSON_TRANSCRIPTION_MODEL."
                    )
                self._model = WhisperModel(key, device="cpu", compute_type="int8")
                self._model_key = key
            segments, info = self._model.transcribe(
                str(audio_path), language=language or None, vad_filter=True,
                beam_size=5, condition_on_previous_text=True
            )
            text = " ".join(segment.text.strip() for segment in segments).strip()
            return {"text": text, "language": info.language, "duration": info.duration}


transcription_runtime = TranscriptionRuntime()
