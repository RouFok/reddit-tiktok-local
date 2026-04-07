import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
from starlette.requests import Request

import ai
import reddit
import subtitles
import tts
import video


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("tiktok_service")

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
ASSETS_DIR = BASE_DIR / "assets"
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

for folder in [OUTPUT_DIR, ASSETS_DIR, STATIC_DIR, TEMPLATES_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

load_dotenv()

app = FastAPI(title="Reddit TikTok Generator", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/output", StaticFiles(directory=str(OUTPUT_DIR)), name="output")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

job_lock = threading.Lock()
state_lock = threading.Lock()


class JobState:
    def __init__(self) -> None:
        self.status: str = "idle"
        self.step: str = "waiting"
        self.logs: List[str] = []
        self.video_filename: Optional[str] = None
        self.error: Optional[str] = None
        self.started_at: Optional[str] = None
        self.finished_at: Optional[str] = None

    def reset(self) -> None:
        self.status = "idle"
        self.step = "waiting"
        self.logs = []
        self.video_filename = None
        self.error = None
        self.started_at = None
        self.finished_at = None


job_state = JobState()


def append_log(message: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {message}"
    logger.info(message)
    with state_lock:
        job_state.logs.append(line)
        # Keep latest 300 lines.
        if len(job_state.logs) > 300:
            job_state.logs = job_state.logs[-300:]


def set_step(step: str) -> None:
    with state_lock:
        job_state.step = step


def run_pipeline() -> None:
    with state_lock:
        job_state.status = "running"
        job_state.error = None
        job_state.video_filename = None
        job_state.started_at = datetime.now().isoformat()
        job_state.finished_at = None
        job_state.logs = []
        job_state.step = "initializing"

    try:
        set_step("fetching_reddit")
        append_log("Fetching viral Reddit post...")
        post = reddit.fetch_viral_post()
        story = f"{post['title']}\n\n{post['text']}"
        append_log(f"Selected r/{post['subreddit']} post (score={post['score']}).")

        set_step("processing_llm")
        append_log("Sending story to local LLM (Ollama llama3)...")
        script = ai.generate_tiktok_script(story)
        append_log(f"Script generated ({len(script.split())} words).")

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        voice_path = OUTPUT_DIR / f"voice_{stamp}.wav"
        srt_path = OUTPUT_DIR / f"subtitles_{stamp}.srt"
        out_path = OUTPUT_DIR / f"output_{stamp}.mp4"

        set_step("generating_tts")
        append_log("Generating narration with Coqui TTS...")
        duration = tts.generate_voice(script, str(voice_path))
        append_log(f"Voice audio created ({duration:.2f}s).")

        set_step("building_subtitles")
        append_log("Creating timed subtitles...")
        subtitles.create_srt(script, duration, str(srt_path))
        append_log("Subtitles created.")

        set_step("rendering_video")
        append_log("Rendering final video with FFmpeg...")
        bg_path = video.pick_background_video(str(ASSETS_DIR))
        append_log(f"Background selected: {bg_path.name}")
        video.render_video(str(bg_path), str(voice_path), str(srt_path), str(out_path))
        append_log("Video rendering complete.")

        with state_lock:
            job_state.status = "done"
            job_state.step = "completed"
            job_state.video_filename = out_path.name
            job_state.finished_at = datetime.now().isoformat()
        append_log(f"Done: {out_path.name}")
    except Exception as exc:
        err = str(exc)
        with state_lock:
            job_state.status = "error"
            job_state.step = "failed"
            job_state.error = err
            job_state.finished_at = datetime.now().isoformat()
        append_log(f"Error: {err}")
    finally:
        job_lock.release()


def _status_payload() -> Dict[str, Any]:
    with state_lock:
        filename = job_state.video_filename
        video_url = f"/output/{filename}" if filename else None
        download_url = f"/download/{filename}" if filename else None
        return {
            "status": job_state.status,
            "step": job_state.step,
            "logs": list(job_state.logs),
            "video_url": video_url,
            "download_url": download_url,
            "error": job_state.error,
        }


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/generate")
def generate() -> JSONResponse:
    if not job_lock.acquire(blocking=False):
        return JSONResponse(
            status_code=409,
            content={"ok": False, "error": "A generation job is already running."},
        )

    thread = threading.Thread(target=run_pipeline, daemon=True)
    thread.start()
    return JSONResponse({"ok": True, "status": "running"})


@app.get("/status")
def status() -> Dict[str, Any]:
    return _status_payload()


@app.get("/latest")
def latest() -> Dict[str, Any]:
    return _status_payload()


@app.get("/download/{filename}")
def download(filename: str):
    safe_name = Path(filename).name
    path = OUTPUT_DIR / safe_name
    if not path.exists() or not path.is_file():
        return JSONResponse(status_code=404, content={"ok": False, "error": "File not found."})
    return FileResponse(path=str(path), media_type="video/mp4", filename=safe_name)
