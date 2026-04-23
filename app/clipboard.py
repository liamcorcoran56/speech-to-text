"""Windows clipboard save / set / restore + auto-paste via Ctrl+V.

Uses pywin32 (win32clipboard). Saves UNICODETEXT + HTML format (the two most
common formatted-clipboard cases) and restores them after paste. Images, RTF,
and exotic formats are dropped — documented as a known Phase 1 limit.
"""
import time

import win32clipboard as _wc
import win32con
from pynput.keyboard import Controller, Key

_HTML_FORMAT_NAME = "HTML Format"


def _open_clipboard(retries: int = 5, delay: float = 0.05) -> bool:
    """OpenClipboard can fail if another app holds it; retry briefly."""
    for _ in range(retries):
        try:
            _wc.OpenClipboard()
            return True
        except Exception:
            time.sleep(delay)
    return False


def _close_clipboard() -> None:
    try:
        _wc.CloseClipboard()
    except Exception:
        pass


def _save_clipboard() -> dict:
    """Grab current clipboard contents for the formats we can round-trip."""
    saved = {}
    if not _open_clipboard():
        return saved
    try:
        html_fmt = _wc.RegisterClipboardFormat(_HTML_FORMAT_NAME)
        for fmt in (win32con.CF_UNICODETEXT, html_fmt):
            try:
                if _wc.IsClipboardFormatAvailable(fmt):
                    saved[fmt] = _wc.GetClipboardData(fmt)
            except Exception:
                pass
    finally:
        _close_clipboard()
    return saved


def _set_unicode_text(text: str) -> bool:
    if not _open_clipboard():
        return False
    try:
        _wc.EmptyClipboard()
        _wc.SetClipboardData(win32con.CF_UNICODETEXT, text)
        return True
    finally:
        _close_clipboard()


def _restore_clipboard(saved: dict) -> None:
    if not saved:
        return
    if not _open_clipboard():
        return
    try:
        _wc.EmptyClipboard()
        for fmt, data in saved.items():
            try:
                _wc.SetClipboardData(fmt, data)
            except Exception:
                pass
    finally:
        _close_clipboard()


def paste_text(text: str, restore_delay_ms: int = 400) -> None:
    """Save current clipboard, set new text, simulate Ctrl+V, restore."""
    if not text:
        return
    saved = _save_clipboard()
    if not _set_unicode_text(text):
        return
    # Simulate Ctrl+V into whichever window has focus
    kb = Controller()
    kb.press(Key.ctrl)
    kb.press("v")
    kb.release("v")
    kb.release(Key.ctrl)
    # Give the target app a moment to complete the paste, then restore.
    time.sleep(max(restore_delay_ms, 100) / 1000.0)
    _restore_clipboard(saved)
