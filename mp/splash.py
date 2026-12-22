"""Rootium startup splash and optional PyInstaller splash integration."""

from __future__ import annotations

import customtkinter as ctk
from math import sin
from time import monotonic
from tkinter import TclError


def close_packaged_splash() -> None:
    """Close PyInstaller's splash when the optional runtime is available."""
    try:
        import pyi_splash
    except ImportError:
        return

    try:
        pyi_splash.update_text("Loading Rootium…")
        pyi_splash.close()
    except (AttributeError, RuntimeError):
        # It may already have been closed by the bootloader or another caller.
        pass


class RootiumSplash(ctk.CTkFrame):
    """Compact, animated splash shown while the main UI is initialized."""

    def __init__(self, parent: ctk.CTk, version: str) -> None:
        super().__init__(parent)
        self._closed = False
        self._animation_id: str | None = None
        self._animation_started = monotonic()

        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.lift()
        self.configure(fg_color=("#F4F7FC", "#111722"))

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0, 1, 2, 3), weight=1)

        logo = ctk.CTkFrame(
            self,
            width=58,
            height=58,
            corner_radius=17,
            fg_color=("#1769E0", "#2878E8"),
        )
        self.logo = logo
        logo.grid(row=0, column=0, pady=(28, 3))
        logo.grid_propagate(False)
        self._logo_font = ctk.CTkFont(size=34, weight="bold")
        self.logo_label = ctk.CTkLabel(
            logo,
            text="R",
            font=self._logo_font,
            text_color="white",
        )
        self.logo_label.place(relx=0.5, rely=0.45, anchor="center")

        ctk.CTkLabel(
            self,
            text="ROOTIUM",
            font=ctk.CTkFont(size=25, weight="bold"),
            text_color=("#172338", "#F2F5FA"),
        ).grid(row=1, column=0, pady=(1, 0))
        ctk.CTkLabel(
            self,
            text=f"BOOT IMAGE PATCHER  ·  {version}",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=("#748096", "#8E9AAF"),
        ).grid(row=2, column=0, pady=(0, 8))

        loading = ctk.CTkFrame(self, fg_color="transparent")
        loading.grid(row=3, column=0, sticky="ew", padx=52, pady=(0, 22))
        loading.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            loading,
            text="Loading…",
            font=ctk.CTkFont(size=11),
            text_color=("#68758A", "#A4AEC0"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 7))
        self.progressbar = ctk.CTkProgressBar(
            loading,
            height=5,
            corner_radius=10,
            progress_color=("#1769E0", "#70A7FF"),
            fg_color=("#DDE5F0", "#293344"),
        )
        self.progressbar.grid(row=1, column=0, sticky="ew")
        self.progressbar.set(0.08)

        self._animate()

    def _animate(self) -> None:
        self._animation_id = None
        if self._closed or not self.winfo_exists():
            return
        phase = (monotonic() - self._animation_started) * 4
        wave = (sin(phase) + 1) / 2
        self.progressbar.set(0.12 + wave * 0.76)

        pulse = (sin(phase * 1.35) + 1) / 2
        logo_size = int(56 + pulse * 4)
        self.logo.configure(width=logo_size, height=logo_size, corner_radius=15 + pulse * 3)
        self._logo_font.configure(size=int(32 + pulse * 3))
        self._animation_id = self.after(30, self._animate)

    def destroy(self) -> None:
        self._closed = True
        if self._animation_id is not None:
            try:
                self.after_cancel(self._animation_id)
            except TclError:
                pass
            self._animation_id = None
        super().destroy()
