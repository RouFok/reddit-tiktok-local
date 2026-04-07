import math
import random
from pathlib import Path
from typing import List


def _to_srt_timestamp(seconds: float) -> str:
    total_ms = int(round(seconds * 1000))
    hours = total_ms // 3_600_000
    total_ms %= 3_600_000
    minutes = total_ms // 60_000
    total_ms %= 60_000
    secs = total_ms // 1000
    ms = total_ms % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _chunk_words(words: List[str]) -> List[List[str]]:
    chunks: List[List[str]] = []
    idx = 0
    while idx < len(words):
        # 1-3 words, slightly weighted to 2 words for readability.
        size = random.choices([1, 2, 3], weights=[1, 2, 1], k=1)[0]
        chunk = words[idx : idx + size]
        if chunk:
            chunks.append(chunk)
        idx += size
    return chunks


def create_srt(script: str, audio_duration: float, out_srt: str) -> None:
    words = script.split()
    if not words:
        raise RuntimeError("Cannot create subtitles from empty script.")
    if audio_duration <= 0:
        raise RuntimeError("Audio duration must be positive for subtitle timing.")

    chunks = _chunk_words(words)
    total_words = sum(len(chunk) for chunk in chunks)

    lines: List[str] = []
    cursor = 0.0
    min_duration = 0.18

    for i, chunk in enumerate(chunks, start=1):
        proportion = len(chunk) / total_words
        duration = max(min_duration, audio_duration * proportion)
        start_time = cursor
        end_time = min(audio_duration, start_time + duration)

        lines.append(str(i))
        lines.append(f"{_to_srt_timestamp(start_time)} --> {_to_srt_timestamp(end_time)}")
        lines.append(" ".join(chunk))
        lines.append("")

        cursor = end_time

    # Ensure the last subtitle reaches the full audio duration.
    if lines:
        # Replace end timestamp of the last cue with exact audio duration.
        for idx in range(len(lines) - 1, -1, -1):
            if "-->" in lines[idx]:
                start_ts = lines[idx].split(" --> ")[0]
                lines[idx] = f"{start_ts} --> {_to_srt_timestamp(audio_duration)}"
                break

    out_path = Path(out_srt)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
