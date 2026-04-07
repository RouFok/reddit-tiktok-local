# Reddit to TikTok Local Generator

Local microservice that generates TikTok-style videos from Reddit posts:

1. Fetch viral text posts from Reddit
2. Rewrite into short script using local Ollama (`llama3`)
3. Convert script to voice with Coqui TTS (or local pyttsx3 fallback on Windows)
4. Build timed subtitles (1-3 words per cue)
5. Render final video with FFmpeg
6. Preview and download in web panel (`http://localhost:8000`)

## Requirements

- Python 3.10+
- `ffmpeg` and `ffprobe` available in `PATH`
- Ollama running locally with `llama3` model:
  - `ollama pull llama3`
  - `ollama serve`
- Reddit API credentials (for PRAW)
- At least one background video file in `assets/` (`.mp4`, `.mov`, `.mkv`, `.webm`)

Optional for Coqui voice quality:
- `pip install TTS==0.22.0`
- On Windows this may require Microsoft C++ Build Tools.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create `.env` from `.env.example` and fill in Reddit credentials.

## Run

```bash
uvicorn main:app --reload
```

Open:

`http://localhost:8000`

## API

- `GET /` - Web panel
- `POST /generate` - Start generation
- `GET /status` - Poll status/logs
- `GET /latest` - Latest output metadata
- `GET /download/{filename}` - Download generated video

## Notes

- Single generation job at a time.
- Output files are saved in `output/`.
- Subtitles are burned into video with white text + black outline and positioned slightly below center.
- TTS tries Coqui first (if installed), then falls back to local `pyttsx3`.
