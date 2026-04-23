"""Floating always-on-top recording indicator.

A slim pill-shaped window that appears near the bottom-centre of the
primary screen while recording is active.  Hidden the rest of the time.

Must be created on the tkinter main thread.  show() / hide() are safe
to call from any thread (they use root.after()).
"""
from __future__ import annotations

import tkinter as tk

_BG   = "#d93025"   # red pill
_FG   = "#ffffff"   # white text
_FONT = ("Segoe UI", 11, "bold")


class RecordingIndicator:
    def __init__(self, root: tk.Tk) -> None:
        self._root = root
        self._win: tk.Toplevel | None = None

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _ensure_window(self) -> None:
        """Create the pill window the first time it's needed."""
        if self._win is not None:
            return

        win = tk.Toplevel(self._root)
        win.overrideredirect(True)          # no title bar / border
        win.attributes("-topmost", True)    # always on top
        win.attributes("-alpha", 0.88)
        win.configure(bg=_BG)

        # Rounded appearance via a labelled frame
        lbl = tk.Label(
            win,
            text="  ● Recording…  ",
            fg=_FG,
            bg=_BG,
            font=_FONT,
            padx=12,
            pady=6,
        )
        lbl.pack()

        # Measure and position bottom-centre of primary screen
        win.update_idletasks()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        w  = win.winfo_reqwidth()
        h  = win.winfo_reqheight()
        x  = (sw - w) // 2
        y  = sh - h - 80        # 80 px above bottom edge (above taskbar)
        win.geometry(f"+{x}+{y}")

        win.withdraw()          # start hidden
        self._win = win

    # ------------------------------------------------------------------
    # Public API — thread-safe via root.after()
    # ------------------------------------------------------------------

    def show(self) -> None:
        def _show() -> None:
            self._ensure_window()
            if self._win:
                self._win.deiconify()
                self._win.lift()
        self._root.after(0, _show)

    def hide(self) -> None:
        def _hide() -> None:
            if self._win:
                self._win.withdraw()
        self._root.after(0, _hide)
