"""Settings window — tkinter + ttk.

Three tabs:
  General   — API key, hotkeys, cleanup style, auto-start
  Prompts   — view/edit the four style prompts
  Dictionary — word replacement pairs (heard → correct)

Must be opened on the tkinter main thread.  The caller passes:
  root      — tk.Tk (parent)
  config    — live config dict (will be mutated on Save)
  on_save   — callable(config) called after saving to disk
"""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable

from app.config import save_config

HOLD_KEY_OPTIONS   = ["ctrl_r", "ctrl_l", "alt_r", "alt_l",
                      "caps_lock", "f9", "f10", "f11", "f12",
                      "pause", "scroll_lock"]
STYLE_OPTIONS      = ["casual", "formal", "funny", "custom"]
WINDOW_TITLE       = "Speech to Text — Settings"
WIN_W, WIN_H       = 520, 440


# ---------------------------------------------------------------------------
# Windows auto-start helpers (registry, no admin needed)
# ---------------------------------------------------------------------------

def _get_autostart_key():
    try:
        import winreg  # type: ignore
        return winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ | winreg.KEY_SET_VALUE,
        )
    except Exception:
        return None


def _autostart_enabled() -> bool:
    try:
        import winreg  # type: ignore
        key = _get_autostart_key()
        if key is None:
            return False
        try:
            winreg.QueryValueEx(key, "SpeechToText")
            return True
        except FileNotFoundError:
            return False
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False


def _set_autostart(enabled: bool) -> None:
    try:
        import winreg  # type: ignore
        key = _get_autostart_key()
        if key is None:
            return
        try:
            exe_path = sys.executable  # works both frozen (.exe) and raw .py
            if enabled:
                winreg.SetValueEx(key, "SpeechToText", 0, winreg.REG_SZ, exe_path)
            else:
                try:
                    winreg.DeleteValue(key, "SpeechToText")
                except FileNotFoundError:
                    pass
        finally:
            winreg.CloseKey(key)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Settings window
# ---------------------------------------------------------------------------

class SettingsWindow:
    def __init__(
        self,
        root: tk.Tk,
        config: dict,
        on_save: Callable[[dict], None],
    ) -> None:
        self._root    = root
        self._config  = config
        self._on_save = on_save
        self._build()

    # ------------------------------------------------------------------
    # Window construction
    # ------------------------------------------------------------------

    def _build(self) -> None:
        win = tk.Toplevel(self._root)
        win.title(WINDOW_TITLE)
        win.resizable(False, False)
        win.grab_set()   # modal — focus stays here until closed

        # Centre on screen
        win.update_idletasks()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x  = (sw - WIN_W) // 2
        y  = (sh - WIN_H) // 2
        win.geometry(f"{WIN_W}x{WIN_H}+{x}+{y}")

        self._win = win

        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=12, pady=(12, 6))

        # Tab 1 — General
        gen_frame = ttk.Frame(nb)
        nb.add(gen_frame, text="  General  ")
        self._build_general(gen_frame)

        # Tab 2 — Prompts
        pmt_frame = ttk.Frame(nb)
        nb.add(pmt_frame, text="  Prompts  ")
        self._build_prompts(pmt_frame)

        # Tab 3 — Dictionary
        dict_frame = ttk.Frame(nb)
        nb.add(dict_frame, text="  Dictionary  ")
        self._build_dictionary(dict_frame)

        # Save / Cancel buttons
        btn_frame = ttk.Frame(win)
        btn_frame.pack(fill="x", padx=12, pady=(0, 10))
        ttk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side="right", padx=(4, 0))
        ttk.Button(btn_frame, text="Save",   command=self._save,  width=10).pack(side="right")

    # ------------------------------------------------------------------
    # Tab: General
    # ------------------------------------------------------------------

    def _build_general(self, frame: ttk.Frame) -> None:
        pad = {"padx": 14, "pady": 4}

        # API Key
        ttk.Label(frame, text="Groq API Key:").grid(row=0, column=0, sticky="w", **pad)
        self._api_var = tk.StringVar(value=self._config.get("api_key", ""))
        api_entry = ttk.Entry(frame, textvariable=self._api_var, width=38, show="*")
        api_entry.grid(row=0, column=1, sticky="ew", **pad)

        # Show/hide key toggle
        self._show_key = tk.BooleanVar(value=False)
        def _toggle_show():
            api_entry.config(show="" if self._show_key.get() else "*")
        ttk.Checkbutton(frame, text="Show", variable=self._show_key,
                        command=_toggle_show).grid(row=0, column=2, **pad)

        # Hold-to-talk hotkey
        ttk.Label(frame, text="Hold-to-talk key:").grid(row=1, column=0, sticky="w", **pad)
        self._hold_var = tk.StringVar(value=self._config.get("hold_hotkey", "ctrl_r"))
        ttk.Combobox(frame, textvariable=self._hold_var, values=HOLD_KEY_OPTIONS,
                     state="readonly", width=18).grid(row=1, column=1, sticky="w", **pad)

        # Toggle hotkey
        ttk.Label(frame, text="Toggle hotkey:").grid(row=2, column=0, sticky="w", **pad)
        self._toggle_var = tk.StringVar(value=self._config.get("toggle_hotkey", "<ctrl>+<alt>+d"))
        ttk.Entry(frame, textvariable=self._toggle_var, width=22).grid(row=2, column=1,
                                                                        sticky="w", **pad)
        ttk.Label(frame, text="(pynput format, e.g. <ctrl>+<alt>+d)",
                  foreground="grey").grid(row=3, column=1, sticky="w", padx=14, pady=0)

        # Active cleanup style
        ttk.Label(frame, text="Cleanup style:").grid(row=4, column=0, sticky="w", **pad)
        self._style_var = tk.StringVar(value=self._config.get("style", "casual"))
        ttk.Combobox(frame, textvariable=self._style_var, values=STYLE_OPTIONS,
                     state="readonly", width=12).grid(row=4, column=1, sticky="w", **pad)

        # Enable cleanup toggle
        self._cleanup_var = tk.BooleanVar(value=self._config.get("use_cleanup", True))
        ttk.Checkbutton(frame, text="Enable LLM cleanup",
                        variable=self._cleanup_var).grid(row=5, column=1, sticky="w", **pad)

        # Auto-start on Windows boot
        self._autostart_var = tk.BooleanVar(value=_autostart_enabled())
        ttk.Checkbutton(frame, text="Run on Windows startup",
                        variable=self._autostart_var).grid(row=6, column=1, sticky="w", **pad)

        frame.columnconfigure(1, weight=1)

    # ------------------------------------------------------------------
    # Tab: Prompts
    # ------------------------------------------------------------------

    def _build_prompts(self, frame: ttk.Frame) -> None:
        top = ttk.Frame(frame)
        top.pack(fill="x", padx=12, pady=(10, 4))

        ttk.Label(top, text="Style:").pack(side="left")
        self._prompt_style_var = tk.StringVar(value=self._config.get("style", "casual"))
        cb = ttk.Combobox(top, textvariable=self._prompt_style_var,
                          values=STYLE_OPTIONS, state="readonly", width=10)
        cb.pack(side="left", padx=(6, 0))

        ttk.Label(frame, text="Prompt sent to LLM for selected style:",
                  foreground="grey").pack(anchor="w", padx=12)

        self._prompt_text = tk.Text(frame, wrap="word", width=58, height=10,
                                    font=("Segoe UI", 9))
        self._prompt_text.pack(fill="both", expand=True, padx=12, pady=(4, 8))
        sb = ttk.Scrollbar(frame, orient="vertical", command=self._prompt_text.yview)
        self._prompt_text.configure(yscrollcommand=sb.set)

        def _load_prompt(*_):
            style = self._prompt_style_var.get()
            prompt = self._config.get("prompts", {}).get(style, "")
            self._prompt_text.delete("1.0", "end")
            self._prompt_text.insert("1.0", prompt)

        cb.bind("<<ComboboxSelected>>", _load_prompt)
        _load_prompt()   # populate on open

        # Store reference so _save can iterate all prompts
        self._prompt_style_cb = cb

    def _collect_prompts(self) -> dict:
        """Return prompts dict with any edits to the currently visible style."""
        prompts = dict(self._config.get("prompts", {}))
        style   = self._prompt_style_var.get()
        prompts[style] = self._prompt_text.get("1.0", "end").strip()
        return prompts

    # ------------------------------------------------------------------
    # Tab: Dictionary
    # ------------------------------------------------------------------

    def _build_dictionary(self, frame: ttk.Frame) -> None:
        ttk.Label(
            frame,
            text="One replacement per line.  Format:  heard word → correct word",
            foreground="grey",
        ).pack(anchor="w", padx=12, pady=(10, 2))

        self._dict_text = tk.Text(frame, wrap="word", width=50, height=12,
                                  font=("Courier New", 9))
        self._dict_text.pack(fill="both", expand=True, padx=12, pady=4)

        # Populate from config
        dictionary = self._config.get("dictionary", {})
        lines = "\n".join(f"{k} → {v}" for k, v in dictionary.items())
        self._dict_text.insert("1.0", lines)

        ttk.Label(frame, text="Example:  groq → Groq      pka → PKA",
                  foreground="grey").pack(anchor="w", padx=12, pady=(0, 8))

    def _parse_dictionary(self) -> dict:
        result = {}
        raw = self._dict_text.get("1.0", "end")
        for line in raw.splitlines():
            if "→" not in line:
                continue
            parts = line.split("→", 1)
            heard   = parts[0].strip()
            correct = parts[1].strip()
            if heard and correct:
                result[heard] = correct
        return result

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------

    def _save(self) -> None:
        api_key = self._api_var.get().strip()
        if not api_key:
            messagebox.showwarning("Missing API Key",
                                   "Please enter your Groq API key.",
                                   parent=self._win)
            return

        # Apply all fields back to config
        self._config["api_key"]      = api_key
        self._config["hold_hotkey"]  = self._hold_var.get()
        self._config["toggle_hotkey"] = self._toggle_var.get().strip()
        self._config["style"]        = self._style_var.get()
        self._config["use_cleanup"]  = self._cleanup_var.get()
        self._config["prompts"]      = self._collect_prompts()
        self._config["dictionary"]   = self._parse_dictionary()

        # Persist to disk
        save_config(self._config)

        # Windows auto-start
        _set_autostart(self._autostart_var.get())

        # Notify App so it can reload hotkeys
        try:
            self._on_save(self._config)
        except Exception:
            pass

        self._win.destroy()
        messagebox.showinfo("Saved", "Settings saved.  Hotkey changes take effect immediately.",
                            parent=self._root)
