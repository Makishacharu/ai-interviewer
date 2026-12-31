from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from av.error import FFmpegError
from faster_whisper import WhisperModel


MODEL_NAME = "base.en"
_model: WhisperModel | None = None
_model_lock = Lock()
_inference_lock = Lock()


class TranscriptionModelUnavailable(Exception):
    pass


class InvalidAudio(Exception):
    pass


def _get_model() -> WhisperModel:
    global _model
    if _model is not None:
        return _model
    with _model_lock:
        if _model is not None:
            return _model
        try:
            _model = WhisperModel(
                MODEL_NAME,
                device="cpu",
                compute_type="int8",
                cpu_threads=4,
                local_files_only=True,
            )
        except (OSError, RuntimeError, ValueError) as error:
            raise TranscriptionModelUnavailable(
                "The offline Whisper Base English model is not available locally. "
                "Run WhisperModel('base.en', device='cpu', compute_type='int8') once "
                "while online, then transcription works offline."
            ) from error
    return _model


def transcribe_audio(audio: bytes, suffix: str) -> str:
    if not audio:
        raise InvalidAudio("The recording is empty.")
    if suffix not in {".webm", ".ogg", ".wav", ".mp4", ".m4a"}:
        raise InvalidAudio("Unsupported microphone recording format.")

    try:
        with _inference_lock:
            model = _get_model()
            with TemporaryDirectory(prefix="interview-audio-") as temp_dir:
                audio_path = Path(temp_dir) / f"answer{suffix}"
                audio_path.write_bytes(audio)
                segments, _ = model.transcribe(
                    str(audio_path),
                    language="en",
                    beam_size=5,
                    vad_filter=True,
                )
                transcript = " ".join(
                    segment.text.strip() for segment in segments if segment.text.strip()
                )
    except (FFmpegError, OSError, RuntimeError, ValueError) as error:
        raise InvalidAudio(
            "The microphone recording could not be decoded. Record your answer again."
        ) from error
    return transcript.strip()
