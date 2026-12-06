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

        model_name = settings.transcription_model.strip()
        model_path = Path(model_name)
        if model_path.is_absolute():
            local_path = model_path
        else:
            candidates = [settings.models_dir / model_path, settings.models_dir / "transcription" / model_path]
            local_path = next((candidate for candidate in candidates if candidate.exists()), candidates[-1])
        # A directory uses a fully offline local model. A named model such as
        # "small" is fetched once into the faster-whisper cache, then reused
        # offline on subsequent runs.
        local = local_path.exists()
        key = str(local_path) if local else model_name
        with self._lock:
            if self._model is None or self._model_key != key:
                try:
                    self._model = WhisperModel(
                        key, device="cpu", compute_type="int8", local_files_only=local,
                        cpu_threads=settings.transcription_cpu_threads, num_workers=1
                    )
                except Exception as exc:
                    if local:
                        raise RuntimeError(
                            f"Transcription model at {local_path} could not be loaded: {exc}"
                        ) from exc
                    raise RuntimeError(
                        f"Transcription model '{model_name}' is not installed. Connect once to download it, "
                        "or set NELSON_TRANSCRIPTION_MODEL to a local faster-whisper model directory."
                    ) from exc
                self._model_key = key
            try:
                segments, info = self._model.transcribe(
                    str(audio_path), language=language or None, vad_filter=True,
                    beam_size=1, best_of=1, patience=1, condition_on_previous_text=False,
                    temperature=0.0
                )
                text = " ".join(segment.text.strip() for segment in segments).strip()
            except Exception as exc:
                raise RuntimeError(f"Audio could not be decoded or transcribed: {exc}") from exc
            return {"text": text, "language": info.language, "duration": info.duration}


transcription_runtime = TranscriptionRuntime()
