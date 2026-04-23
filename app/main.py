"""Speech-to-Text — Phase 2 main entry point.

Architecture:
  Main thread  — tkinter event loop (required for Indicator + Settings windows)
  bg thread    — pynput keyboard listener
  bg thread    — pystray tray icon (run_detached)
  daemon thread — transcription + paste (one at a time, via lock)

On Windows, --noconsole PyInstaller flag hides the terminal.
All errors are written to speech_to_text.log next to the .exe.
Fatal startup errors show a tkinter messagebox instead of dying silently.
"""
from __future__ import annotations

import sys
import threading
import time
import traceback
import tkinter as tk
from tkinter import messagebox

from pynput import keyboard as kb

from app.config import load_config, save_config, log_path, config_path
from app.recorder import Recorder
from app.groq_api import transcribe, cleanup
from app.clipboard import paste_text
from app.dictionary import apply_dictionary
from app.tray import TrayIcon
from app.indicator import RecordingIndicator
from app.settings_ui import SettingsWindow

# Optional Windows beeps for audio feedback.
try:
    import winsound  # type: ignore

    def beep_start():
        try:
            winsound.Beep(800, 80)
        except Exception:
            pass

    def beep_stop():
        try:
            winsound.Beep(1100, 80)
        except Exception:
            pass

    def beep_error():
        try:
            winsound.Beep(300, 250)
        except Exception:
            pass

except ImportError:
    def beep_start(): pass
    def beep_stop(): pass
    def beep_error(): pass


_LOG_LOCK = threading.Lock()


def log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    with _LOG_LOCK:
        try:
            print(line, flush=True)
        except Exception:
            pass
        try:
            with open(log_path(), "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


# Pynput key-name → Key enum for hold-to-talk
_HOLD_KEY_MAP = {
    "ctrl_r":      kb.Key.ctrl_r,
    "ctrl_l":      kb.Key.ctrl_l,
    "alt_r":       kb.Key.alt_r,
    "alt_l":       kb.Key.alt_l,
    "caps_lock":   kb.Key.caps_lock,
    "f9":          kb.Key.f9,
    "f10":         kb.Key.f10,
    "f11":         kb.Key.f11,
    "f12":         kb.Key.f12,
    "pause":       kb.Key.pause,
    "scroll_lock": kb.Key.scroll_lock,
}


def _parse_hold_key(name: str):
    key = _HOLD_KEY_MAP.get(name.lower())
    if key is None:
        log(f"Unknown hold_hotkey '{name}', defaulting to right ctrl.")
        return kb.Key.ctrl_r
    return key


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root     = root
        self.config   = load_config()

        if not self.config.get("api_key"):
            log("ERROR: no Groq API key found in config.json or Key.txt.")
            messagebox.showerror(
                "Missing API Key",
                "No Groq API key found.\n\n"
                "Place your key in Key.txt next to the .exe\n"
                "(format: one line starting with 'gsk_')\n"
                "or open Settings from the tray icon.",
            )
            # Don't exit — allow user to set key via Settings

        self.recorder        = Recorder()
        self._hold_key       = _parse_hold_key(self.config.get("hold_hotkey", "ctrl_r"))
        self._toggle_combo   = self._parse_toggle(self.config.get("toggle_hotkey",
                                                                   "<ctrl>+<alt>+d"))
        self._current_keys   = set()
        self._toggle_armed   = False
        self._record_mode    = None
        self._record_start   = None
        self._process_lock   = threading.Lock()
        self._paused         = False
        self._listener: kb.Listener | None = None

        self.indicator = RecordingIndicator(root)
        self.tray      = TrayIcon(
            on_settings     = self._open_settings,
            on_dictionary   = self._open_dictionary,
            on_quit         = self._quit,
            on_toggle_pause = self._set_paused,
        )

    # ------------------------------------------------------------------
    # Hotkey helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_toggle(spec: str) -> set:
        try:
            return set(kb.HotKey.parse(spec))
        except Exception as e:
            log(f"Could not parse toggle_hotkey ({e}); falling back to <ctrl>+<alt>+d.")
            return set(kb.HotKey.parse("<ctrl>+<alt>+d"))

    def _reload_hotkeys(self) -> None:
        """Called after Settings save — update hold key and toggle combo."""
        self._hold_key     = _parse_hold_key(self.config.get("hold_hotkey", "ctrl_r"))
        self._toggle_combo = self._parse_toggle(self.config.get("toggle_hotkey",
                                                                 "<ctrl>+<alt>+d"))
        log(f"Hotkeys reloaded — hold: {self.config['hold_hotkey']}, "
            f"toggle: {self.config['toggle_hotkey']}")

    # ------------------------------------------------------------------
    # Recording
    # ------------------------------------------------------------------

    def _start_recording(self, mode: str) -> None:
        if self._paused or self.recorder.is_recording:
            return
        self._record_mode  = mode
        self._record_start = time.time()
        try:
            self.recorder.start()
        except Exception as e:
            beep_error()
            log(f"ERROR starting recording: {e}")
            self._record_mode = None
            return
        beep_start()
        log(f"Recording ({mode})")
        self.indicator.show()
        self.tray.set_recording(True)

    def _stop_recording_async(self) -> None:
        if not self.recorder.is_recording:
            return
        duration_ms = (time.time() - (self._record_start or time.time())) * 1000
        audio = self.recorder.stop()
        beep_stop()
        self.indicator.hide()
        self.tray.set_recording(False)
        mode              = self._record_mode
        self._record_mode = None
        self._record_start = None
        if audio is None:
            log("Recording stopped — no audio captured.")
            return
        if duration_ms < self.config.get("min_recording_ms", 300):
            log(f"Recording too short ({duration_ms:.0f} ms); discarded.")
            return
        log(f"Recording stopped ({duration_ms:.0f} ms, {mode}); processing…")
        t = threading.Thread(target=self._process, args=(audio,), daemon=True)
        t.start()

    def _process(self, audio_bytes: bytes) -> None:
        with self._process_lock:
            try:
                text = transcribe(
                    audio_bytes,
                    self.config["api_key"],
                    model=self.config.get("whisper_model", "whisper-large-v3"),
                )
                if not text:
                    log("Empty transcription; nothing to paste.")
                    return
                log(f"Transcribed: {text[:100]}" + ("…" if len(text) > 100 else ""))

                if self.config.get("use_cleanup", True):
                    style  = self.config.get("style", "casual")
                    prompt = self.config["prompts"].get(
                        style, self.config["prompts"]["casual"]
                    )
                    text = cleanup(
                        text,
                        self.config["api_key"],
                        prompt,
                        model=self.config.get("llm_model", "llama-3.3-70b-versatile"),
                    )
                    log(f"Cleaned:     {text[:100]}" + ("…" if len(text) > 100 else ""))

                # Apply word-replacement dictionary
                dictionary = self.config.get("dictionary", {})
                if dictionary:
                    text = apply_dictionary(text, dictionary)
                    log(f"After dict:  {text[:100]}" + ("…" if len(text) > 100 else ""))

                paste_text(
                    text,
                    restore_delay_ms=self.config.get("restore_clipboard_delay_ms", 400),
                )
                log("Pasted.")
            except Exception as e:
                beep_error()
                log(f"ERROR during processing: {e}")
                traceback.print_exc()

    # ------------------------------------------------------------------
    # Keyboard listener callbacks
    # ------------------------------------------------------------------

    def _on_press(self, key) -> None:
        try:
            if key == self._hold_key and not self.recorder.is_recording:
                self._start_recording("hold")

            try:
                canonical = self._listener.canonical(key)
            except Exception:
                canonical = key
            self._current_keys.add(canonical)

            if (not self._toggle_armed
                    and self._toggle_combo.issubset(self._current_keys)):
                self._toggle_armed = True
                if self.recorder.is_recording:
                    if self._record_mode == "toggle":
                        self._stop_recording_async()
                else:
                    self._start_recording("toggle")
        except Exception as e:
            log(f"on_press error: {e}")
            traceback.print_exc()

    def _on_release(self, key) -> None:
        try:
            if key == self._hold_key:
                if self.recorder.is_recording and self._record_mode == "hold":
                    self._stop_recording_async()

            try:
                canonical = self._listener.canonical(key)
            except Exception:
                canonical = key
            self._current_keys.discard(canonical)

            if self._toggle_armed and not self._toggle_combo.issubset(self._current_keys):
                self._toggle_armed = False
        except Exception as e:
            log(f"on_release error: {e}")
            traceback.print_exc()

    # ------------------------------------------------------------------
    # Tray callbacks (always marshalled to main thread)
    # ------------------------------------------------------------------

    def _set_paused(self, paused: bool) -> None:
        self._paused = paused
        log(f"{'Paused' if paused else 'Resumed'}.")
        if paused and self.recorder.is_recording:
            self._stop_recording_async()

    def _open_settings(self) -> None:
        self.root.after(0, lambda: SettingsWindow(
            self.root,
            self.config,
            on_save=self._on_settings_saved,
        ))

    def _open_dictionary(self) -> None:
        """Open Settings window pre-focused on the Dictionary tab."""
        # SettingsWindow opens on General by default; for now this is the
        # same call — user can click Dictionary tab.  A direct-tab shortcut
        # can be added in a future pass.
        self._open_settings()

    def _on_settings_saved(self, _config: dict) -> None:
        """Called by SettingsWindow after a successful save."""
        self._reload_hotkeys()

    def _quit(self) -> None:
        log("Quit requested.")
        self.root.after(0, self._do_quit)

    def _do_quit(self) -> None:
        if self._listener:
            try:
                self._listener.stop()
            except Exception:
                pass
        self.tray.stop()
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------

    def run(self) -> None:
        log(f"Config:       {config_path()}")
        log(f"Log:          {log_path()}")
        log(f"Hold-to-talk: {self.config.get('hold_hotkey')}")
        log(f"Toggle:       {self.config.get('toggle_hotkey')}")
        log(f"Style:        {self.config.get('style')}"
            f" (cleanup={'on' if self.config.get('use_cleanup') else 'off'})")
        log("Ready — tray icon active.")

        # Keyboard listener (background thread)
        self._listener = kb.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.start()

        # Tray icon (its own background thread)
        self.tray.start()

        # tkinter main loop — blocks until root.quit() is called
        self.root.mainloop()

        # Clean up after mainloop exits
        if self._listener and self._listener.is_alive():
            try:
                self._listener.stop()
            except Exception:
                pass
        log("Exited.")


def main() -> None:
    # Hidden root window — we don't show it; it just hosts the event loop
    root = tk.Tk()
    root.withdraw()
    root.title("Speech to Text")

    try:
        app = App(root)
    except Exception as e:
        log(f"Fatal during init: {e}")
        traceback.print_exc()
        try:
            messagebox.showerror("Fatal Error",
                                 f"Speech to Text failed to start:\n\n{e}\n\n"
                                 "Check speech_to_text.log for details.")
        except Exception:
            pass
        sys.exit(1)

    try:
        app.run()
    except Exception as e:
        log(f"Fatal: {e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
