import re

import requests


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3"


def _normalize_script(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    words = cleaned.split()
    if len(words) > 100:
        cleaned = " ".join(words[:100]).strip()
    return cleaned


def generate_tiktok_script(text: str) -> str:
    prompt = (
        "Turn this Reddit story into a short viral TikTok script. "
        "Start with a strong hook. Make it emotional and engaging. "
        "Keep it under 100 words.\n\n"
        f"Reddit story:\n{text}"
    )

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=180)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Ollama request failed: {exc}") from exc

    data = response.json()
    generated = data.get("response", "")
    script = _normalize_script(generated)
    if not script:
        raise RuntimeError("Ollama returned an empty script.")
    return script
