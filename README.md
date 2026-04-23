# Speech to Text — v0.2

Portable Windows dictation tool. Hold or tap a hotkey, speak, transcribed text is automatically pasted into whatever window you have focused. Built on Groq's Whisper + Llama APIs.

No install required. Runs from any folder or USB stick. No admin rights needed.

---

## What's new in v0.2

- **System tray icon** — microphone icon in the notification area. Right-click for Settings, Dictionary, Pause, and Quit. Icon turns red while recording.
- **Floating indicator** — a small pill near the bottom of your screen appears while recording, then disappears when done.
- **Settings window** — edit API key, hotkeys, cleanup style, and prompts from the tray menu. No need to edit JSON by hand.
- **Dictionary** — word-replacement rules (e.g. "groq → Groq"). Editable from Settings.
- **GitHub Actions** — every push to main builds a fresh `.exe` automatically via a Windows runner. Download from the Actions tab → Artifacts.

---

## Quick start

1. Put `SpeechToText.exe` and `Key.txt` (your Groq API key, one line starting with `gsk_`) in the same folder.
2. Double-click `SpeechToText.exe`.
3. A microphone icon appears in your system tray.
4. **Hold Right Ctrl** while speaking, release to paste.
5. Or **tap Ctrl+Alt+D** to start recording; tap again to stop and paste.
6. Right-click the tray icon → **Settings** to change anything.

---

## Hotkeys

| Action | Default |
|--------|---------|
| Hold-to-talk | Right Ctrl (hold) |
| Toggle on/off | Ctrl + Alt + D |

Both are editable in Settings → General.

---

## Settings

Open from the tray icon → **Settings**.

| Setting | Description |
|---------|-------------|
| Groq API Key | Your `gsk_…` key from console.groq.com |
| Hold-to-talk key | Right Ctrl, Left Alt, F9–F12, etc. |
| Toggle hotkey | Any pynput combo, e.g. `<ctrl>+<alt>+d` |
| Cleanup style | casual / formal / funny / custom |
| Enable LLM cleanup | Toggle filler-word removal on/off |
| Run on Windows startup | Adds/removes registry auto-start entry |

**Prompts tab** — view and edit the four style prompts sent to Llama.

**Dictionary tab** — add word replacements, one per line:
```
groq → Groq
pka → PKA
wispr → Wispr Flow
```

---

## Files

| File | Purpose |
|------|---------|
| `SpeechToText.exe` | The app — copy this to any PC |
| `Key.txt` | Your Groq API key (never committed to git) |
| `config.json` | Settings — auto-created on first run, editable in app |
| `speech_to_text.log` | Diagnostic log — check here if something goes wrong |
| `config.example.json` | Example config showing all options |

---

## Rebuilding from source

**Option A — GitHub Actions (recommended)**

1. Create a private GitHub repo and push this source folder.
2. Go to Actions → the build workflow runs automatically.
3. Download `SpeechToText.exe` from the workflow's Artifacts.

**Option B — Build locally on Windows**

Requires Python 3.11+ with "Add Python to PATH" ticked during install.

```
build.bat
```

The built `.exe` will be in `dist\SpeechToText.exe`.

---

## Troubleshooting

**App launches but nothing happens when I hold the hotkey**
- Check that `config.json` has a valid `api_key` (or that `Key.txt` is in the same folder).
- Check `speech_to_text.log` for error messages.

**SmartScreen warning on first launch**
- Expected — the `.exe` isn't code-signed. Click "More info" → "Run anyway".

**Pasted text appears in the wrong window**
- Make sure the target window has focus before releasing the hotkey. The app pastes into whatever was focused at the moment of release.

**Clipboard contents gone after paste**
- The app restores the clipboard ~400 ms after pasting. If the target app is slow, increase `restore_clipboard_delay_ms` in config.json (try 800).

**`pystray` tray icon doesn't appear**
- This is a Windows-only app; pystray requires a Windows message loop. If running in a VM, make sure the Windows shell is running normally.

---

## Known limits

- Windows only. Not tested on Windows 7 or 8.
- Images, RTF, and file-path clipboard contents are not preserved (only plain text and HTML are round-tripped).
- Hotkey changes in Settings take effect immediately without restart, but in-progress recordings use the old hotkey until they complete.
- The `.exe` is not code-signed — SmartScreen will warn on first run.
