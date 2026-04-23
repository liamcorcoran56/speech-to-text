"""Config load/save with first-run bootstrap from Key.txt."""
import json
import sys
from pathlib import Path

DEFAULT_CONFIG = {
    "api_key": "",
    "hold_hotkey": "ctrl_r",
    "toggle_hotkey": "<ctrl>+<alt>+d",
    "style": "casual",
    "prompts": {
        "casual": (
            "Clean up this transcription by removing filler words (um, uh, like, you know) "
            "and false starts. Add punctuation and keep the tone conversational and natural. "
            "Respond with ONLY the cleaned transcription, no preamble, no quotes."
        ),
        "formal": (
            "Convert this transcription into formal, professional text. Remove all filler "
            "words, false starts, and repetitions. Add proper punctuation and capitalization. "
            "Maintain the original meaning while making it sound polished and professional. "
            "Respond with ONLY the cleaned transcription, no preamble, no quotes."
        ),
        "funny": (
            "Take this transcription and clean it up by removing filler words. Add punctuation "
            "and inject some humor while maintaining the core message. Make it entertaining! "
            "Respond with ONLY the cleaned transcription, no preamble, no quotes."
        ),
        "custom": (
            "Clean up this transcription by removing filler words, false starts, and adding "
            "proper punctuation. Respond with ONLY the cleaned transcription, no preamble, "
            "no quotes."
        ),
    },
    "dictionary": {},           # Phase 2 — word replacement map
    "min_recording_ms": 300,
    "llm_model": "llama-3.3-70b-versatile",
    "whisper_model": "whisper-large-v3",
    "use_cleanup": True,
    "restore_clipboard_delay_ms": 400,
}


def get_base_dir() -> Path:
    """Directory where the app lives — whether a frozen .exe or a .py script."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    # app/config.py -> project root is two levels up
    return Path(__file__).resolve().parent.parent


def config_path() -> Path:
    return get_base_dir() / "config.json"


def key_file_path() -> Path:
    return get_base_dir() / "Key.txt"


def log_path() -> Path:
    return get_base_dir() / "speech_to_text.log"


def _bootstrap_from_key_file(config: dict) -> bool:
    """If Key.txt exists next to the app, extract a gsk_* key from it."""
    kp = key_file_path()
    if not kp.exists():
        return False
    try:
        content = kp.read_text(encoding="utf-8")
    except Exception:
        return False
    for line in content.splitlines():
        line = line.strip()
        if line.startswith("gsk_"):
            config["api_key"] = line
            return True
    return False


def load_config() -> dict:
    """Load config.json, merging with defaults. Bootstrap from Key.txt on first run."""
    path = config_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[config] Error parsing config.json: {e}; using defaults.")
            data = {}
        merged = {**DEFAULT_CONFIG, **data}
        # Deep-merge prompts so new styles don't disappear if user's config is old
        merged["prompts"] = {**DEFAULT_CONFIG["prompts"], **data.get("prompts", {})}
        # Deep-merge dictionary
        merged["dictionary"] = {**DEFAULT_CONFIG["dictionary"], **data.get("dictionary", {})}
        # If api_key still empty, try Key.txt as a fallback
        if not merged.get("api_key"):
            if _bootstrap_from_key_file(merged):
                save_config(merged)
        return merged

    # First run — no config.json yet
    config = dict(DEFAULT_CONFIG)
    config["prompts"]    = dict(DEFAULT_CONFIG["prompts"])
    config["dictionary"] = dict(DEFAULT_CONFIG["dictionary"])
    if _bootstrap_from_key_file(config):
        save_config(config)
    else:
        save_config(config)
    return config


def save_config(config: dict) -> None:
    path = config_path()
    path.write_text(json.dumps(config, indent=2), encoding="utf-8")
