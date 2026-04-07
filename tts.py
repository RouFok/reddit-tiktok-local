import subprocess
from pathlib import Path

MODEL_NAME = "tts_models/en/vctk/vits"


def _audio_duration_seconds(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except FileNotFoundError as exc:
        raise RuntimeError("ffprobe is not installed or not found in PATH.") from exc
    except Exception as exc:
        raise RuntimeError(f"Unable to measure audio duration: {exc}") from exc


def generate_voice(script: str, out_wav: str) -> float:
    out_path = Path(out_wav)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    coqui_error = None
    try:
        from TTS.api import TTS  # Lazy import so app can run without compiled Coqui package.

        tts = TTS(model_name=MODEL_NAME, progress_bar=False)
        # Use a deterministic speaker if available in vctk voice list.
        if getattr(tts, "speakers", None):
            speaker = "p225" if "p225" in tts.speakers else tts.speakers[0]
            tts.tts_to_file(text=script, speaker=speaker, file_path=str(out_path))
        else:
            tts.tts_to_file(text=script, file_path=str(out_path))
        return _audio_duration_seconds(out_path)
    except Exception as exc:
        coqui_error = str(exc)

    # Fallback: fully local Windows offline voice (SAPI) via pyttsx3.
    try:
        import pyttsx3

        engine = pyttsx3.init()
        engine.setProperty("rate", 165)
        engine.save_to_file(script, str(out_path))
        engine.runAndWait()
        return _audio_duration_seconds(out_path)
    except Exception as exc:
        if coqui_error:
            raise RuntimeError(
                f"TTS failed. Coqui error: {coqui_error}. Fallback pyttsx3 error: {exc}"
            ) from exc
        raise RuntimeError(f"TTS failed: {exc}") from exc
