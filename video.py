import random
import subprocess
from pathlib import Path


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}


def pick_background_video(assets_dir: str = "assets") -> Path:
    root = Path(assets_dir)
    if not root.exists():
        raise RuntimeError("assets directory not found.")

    candidates = [p for p in root.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS]
    if not candidates:
        raise RuntimeError("No background videos found in /assets. Add at least one video file.")
    return random.choice(candidates)


def render_video(background_path: str, audio_path: str, srt_path: str, out_mp4: str) -> None:
    bg = Path(background_path)
    audio = Path(audio_path)
    srt = Path(srt_path)
    out = Path(out_mp4)
    out.parent.mkdir(parents=True, exist_ok=True)

    if not bg.exists():
        raise RuntimeError(f"Background video not found: {bg}")
    if not audio.exists():
        raise RuntimeError(f"Audio file not found: {audio}")
    if not srt.exists():
        raise RuntimeError(f"Subtitle file not found: {srt}")

    subtitle_filter = (
        f"subtitles='{srt.as_posix()}':"
        "force_style='Alignment=2,FontName=Arial,FontSize=24,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=0,MarginV=420'"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        str(bg),
        "-i",
        str(audio),
        "-vf",
        subtitle_filter,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-pix_fmt",
        "yuv420p",
        str(out),
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise RuntimeError("ffmpeg is not installed or not found in PATH.") from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr[-2500:] if exc.stderr else "Unknown FFmpeg error"
        raise RuntimeError(f"FFmpeg failed: {stderr}") from exc
