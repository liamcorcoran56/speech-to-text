"""Groq API clients — Whisper transcription and Llama cleanup."""
import time

import requests

GROQ_BASE = "https://api.groq.com/openai/v1"


def transcribe(audio_bytes: bytes, api_key: str,
               model: str = "whisper-large-v3", timeout: int = 60) -> str:
    """Send WAV bytes to Groq Whisper. Retries once on 429/5xx."""
    files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
    data = {"model": model, "response_format": "json"}
    headers = {"Authorization": f"Bearer {api_key}"}

    for attempt in (1, 2):
        r = requests.post(
            f"{GROQ_BASE}/audio/transcriptions",
            headers=headers,
            files=files,
            data=data,
            timeout=timeout,
        )
        if r.status_code < 400:
            return (r.json().get("text") or "").strip()
        if r.status_code in (429,) or 500 <= r.status_code < 600:
            if attempt == 1:
                time.sleep(1.0)
                continue
        raise RuntimeError(f"Groq transcribe error {r.status_code}: {r.text[:200]}")
    return ""


def cleanup(text: str, api_key: str, prompt: str,
            model: str = "llama-3.3-70b-versatile", timeout: int = 30) -> str:
    """Send raw transcription to Groq Llama for filler-word cleanup."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": text},
        ],
        "temperature": 0.2,
    }
    for attempt in (1, 2):
        r = requests.post(
            f"{GROQ_BASE}/chat/completions",
            headers=headers,
            json=body,
            timeout=timeout,
        )
        if r.status_code < 400:
            return r.json()["choices"][0]["message"]["content"].strip()
        if r.status_code in (429,) or 500 <= r.status_code < 600:
            if attempt == 1:
                time.sleep(1.0)
                continue
        raise RuntimeError(f"Groq cleanup error {r.status_code}: {r.text[:200]}")
    return text
