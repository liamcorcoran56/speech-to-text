# DEV → LAR — Phase 2 Delivery Note
*2026-04-23 | SpeechToText v0.2*

---

## What's in this folder

Full source for Speech-to-Text v0.2, ready to push to GitHub and build.

```
.gitignore                  ← keeps secrets + build artefacts out of git
.github/
  workflows/
    build.yml               ← GitHub Actions: auto-builds .exe on every push to main
app/
  __init__.py
  clipboard.py              ← unchanged from v0.1
  config.py                 ← updated: dictionary key added to defaults
  dictionary.py             ← NEW: word-replacement logic
  groq_api.py               ← unchanged from v0.1
  indicator.py              ← NEW: floating recording pill (tkinter)
  main.py                   ← REWRITTEN: tkinter main loop + tray + indicator integration
  recorder.py               ← unchanged from v0.1
  settings_ui.py            ← NEW: 3-tab Settings window (General / Prompts / Dictionary)
  tray.py                   ← NEW: pystray tray icon with coloured mic
build.bat                   ← updated: --noconsole flag, new hidden imports
config.example.json         ← example with dictionary entries
README.md                   ← updated: covers all v0.2 features
requirements.txt            ← updated: pystray>=0.19.5 and Pillow>=9.0 added
```

---

## GitHub setup — steps for Liam

1. Go to **github.com** → **New repository**
2. Name it (e.g. `speech-to-text`), set to **Private**, tick **"Add a README"** — then immediately delete it so the repo is empty.
3. On your PC, open a terminal in this folder and run:
   ```
   git init
   git remote add origin https://github.com/YOUR_USERNAME/speech-to-text.git
   git add .
   git commit -m "Phase 2 — tray, indicator, settings, GitHub Actions"
   git push -u origin main
   ```
4. GitHub will immediately kick off the build workflow (`Actions` tab → `Build Windows .exe`). Takes ~3–4 minutes on the Windows runner.
5. When it finishes, click the workflow run → **Artifacts** → download `SpeechToText-[sha].zip` → extract the `.exe`.

> **Key.txt and config.json are in `.gitignore`** — they will never be committed. Keep Key.txt local only.

---

## What changed in the code

### New architecture (main.py)
Phase 1 blocked the main thread on `pynput`'s listener. Phase 2 moves to tkinter's event loop on the main thread (required for the indicator and settings windows), with pynput and pystray each running their own background threads. All UI updates from those threads go through `root.after(0, ...)` for thread safety.

### Tray icon (tray.py)
Uses `pystray.Icon.run_detached()` — spawns its own thread. Icon is a PIL-drawn microphone disc: grey at idle, red while recording, dark grey when paused. Right-click menu: Settings, Dictionary, Pause/Resume, Quit.

### Floating indicator (indicator.py)
Borderless always-on-top tkinter Toplevel. Shows/hides via `root.after()`. Positioned bottom-centre, 80 px above the taskbar.

### Settings window (settings_ui.py)
Modal tkinter Toplevel with three tabs. Saving writes to config.json immediately and calls back into App to reload hotkeys — no restart needed.

### Dictionary (dictionary.py)
Regex substitution, case-insensitive on the heard side, case-exact on the correct side. Longer entries match first to avoid partial shadowing.

---

## Flags for Liam

- **Phase 1 console window removed** — v0.2 uses `--noconsole` in PyInstaller. If you need to debug, check `speech_to_text.log` next to the `.exe`.
- **SmartScreen warning** — still expected on first run. Click "More info" → "Run anyway". Unchanged from Phase 1.
- **GitHub Actions build is the canonical path** — the `build.bat` on your laptop is still there as a fallback, but every push to `main` will now produce a fresh `.exe` automatically.
