"""System tray icon — pystray + Pillow.

Creates a small coloured microphone icon in the Windows system tray.
Colour: grey (idle), red (recording), dark grey (paused).

The tray runs in its own thread via icon.run_detached() so the main
thread can stay on the tkinter event loop.
"""
from __future__ import annotations

import threading
from typing import Callable

try:
    from PIL import Image, ImageDraw
    import pystray
    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False

COLOUR_IDLE      = "#5a6878"
COLOUR_RECORDING = "#d93025"
COLOUR_PAUSED    = "#9e9e9e"

_ICON_SIZE = 64


def _make_icon(colour: str, size: int = _ICON_SIZE) -> "Image.Image":
    """Draw a filled circle with a white microphone outline."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background disc
    draw.ellipse([2, 2, size - 2, size - 2], fill=colour)

    cx = size // 2
    # Mic capsule body
    draw.rounded_rectangle([cx - 9, 10, cx + 9, 34], radius=7, fill="white")
    # Pickup arc under the capsule
    draw.arc([cx - 14, 20, cx + 14, 44], start=0, end=180, fill="white", width=3)
    # Stand pole
    draw.line([cx, 44, cx, 52], fill="white", width=3)
    # Stand base
    draw.line([cx - 9, 52, cx + 9, 52], fill="white", width=3)

    return img


class TrayIcon:
    """Thin wrapper around a pystray Icon with recording-state awareness."""

    def __init__(
        self,
        on_settings: Callable[[], None],
        on_dictionary: Callable[[], None],
        on_quit: Callable[[], None],
        on_toggle_pause: Callable[[bool], None],
    ) -> None:
        self._on_settings     = on_settings
        self._on_dictionary   = on_dictionary
        self._on_quit         = on_quit
        self._on_toggle_pause = on_toggle_pause
        self._paused          = False
        self._icon: "pystray.Icon | None" = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_menu(self) -> "pystray.Menu":
        pause_label = "Resume" if self._paused else "Pause"
        return pystray.Menu(
            pystray.MenuItem("Settings",    lambda icon, item: self._on_settings()),
            pystray.MenuItem("Dictionary",  lambda icon, item: self._on_dictionary()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(pause_label,   lambda icon, item: self._toggle_pause()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit",        lambda icon, item: self._do_quit()),
        )

    def _toggle_pause(self) -> None:
        self._paused = not self._paused
        self._on_toggle_pause(self._paused)
        colour = COLOUR_PAUSED if self._paused else COLOUR_IDLE
        self._update_icon(colour)
        if self._icon:
            self._icon.menu = self._build_menu()
            self._icon.update_menu()

    def _do_quit(self) -> None:
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
        self._on_quit()

    def _update_icon(self, colour: str) -> None:
        if self._icon:
            try:
                self._icon.icon = _make_icon(colour)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_recording(self, recording: bool) -> None:
        """Switch icon colour to red (recording) or grey (idle/paused)."""
        if self._paused:
            return
        colour = COLOUR_RECORDING if recording else COLOUR_IDLE
        self._update_icon(colour)

    def start(self) -> None:
        """Launch tray icon in a detached background thread."""
        if not _AVAILABLE:
            return
        self._icon = pystray.Icon(
            name="SpeechToText",
            icon=_make_icon(COLOUR_IDLE),
            title="Speech to Text",
            menu=self._build_menu(),
        )
        self._icon.run_detached()

    def stop(self) -> None:
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
            self._icon = None
