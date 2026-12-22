"""Desktop interface for Rootium's Magisk boot image patcher."""

from __future__ import annotations

import ctypes
import logging
import os
import os.path as op
import queue
import threading
import traceback
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path
from sys import argv, version as pyversion
from time import monotonic
from tkinter import filedialog, messagebox
from typing import Callable, Any

import customtkinter as ctk

from . import boot_patch, utils
from .lang import Language
from .splash import RootiumSplash, close_packaged_splash


VERSION = "Candidate-release v2"
AUTHOR = "deTOKC Group (Telegram -@ECEHEH)"
TITLE = f"Rootium {VERSION} by {AUTHOR}"
WIDTH = 1220
HEIGHT = 680
MIN_WIDTH = 980
MIN_HEIGHT = 650

OS, REL, ARCH = utils.retTypeAndMachine()
LICENSE = "GPLv3"
EXT = ".exe" if os.name == "nt" else ""
osname = os.name  # Kept for compatibility with magiskpatcher.py's legacy launcher.

if OS == "windows":
    PREBUILT_MAGISKBOOT = op.abspath(
        op.join(op.dirname(argv[0]), "bin", OS, ARCH, f"magiskboot{EXT}")
    )
elif OS == "macos":
    PREBUILT_MAGISKBOOT = op.abspath(
        op.join(op.dirname(argv[0]), "bin", OS, REL, ARCH, f"magiskboot{EXT}")
    )
else:
    PREBUILT_MAGISKBOOT = op.abspath(op.join(op.dirname(argv[0]), "bin", f"magiskboot{EXT}"))

INTRODUCE = """Native OS       : {os_name}
Native Arch     : {arch}
Version         : {version}
Author          : {author}
License         : {license}
Python          : {python_version}
Working folder  : {working_dir}

Rootium — desktop tool for patching Android boot images with Magisk.
Built around the official magiskboot utility.

Thanks to:
  • magiskboot on mingw32 — github.com/svoboda18/magiskboot
  • CustomTkinter — customtkinter.tomschimansky.com
  • affggh/Magisk_patcher — original project base
""".format(
    os_name=f"{OS} ({REL})" if REL else OS,
    arch=ARCH,
    version=VERSION,
    author=AUTHOR,
    license=LICENSE,
    python_version=pyversion.split()[0],
    working_dir=os.getcwd(),
)


UI_COPY = {
    "ru_RU": {
        "patch_subtitle": "Подготовьте образ и настройте параметры патча Magisk.",
        "file_hint": "Выберите исходный boot или recovery образ.",
        "options_hint": "Параметры, которые будут переданы Magisk при патчинге.",
        "selected_apk": "Выбранный Magisk APK",
        "log_file": "Файловый лог",
        "open_log": "Открыть лог",
        "download_subtitle": "Выберите локальный APK или загрузите релиз Magisk.",
        "download_hint": "Источники и параметры загрузки",
        "magisk_source": "Источник Magisk",
        "download_latest_source": "Скачать последнюю версию",
        "confirm_download_source": "Скачать последний APK из выбранного источника?",
        "list_hint": "Выберите версию, чтобы использовать её для патча.",
        "about_subtitle": "Информация о приложении и его окружении.",
        "ready": "Готово к работе",
        "working": "Выполняется задача…",
        "no_versions": "Список пуст. Обновите список или добавьте APK в папку prebuilt.",
        "local_only": "Локальный режим включён — APK берутся из папки prebuilt.",
        "download_failed": "Не удалось загрузить APK. Подробности — в файловом логе.",
        "patch_failed": "Патч не завершён. Подробности — в файловом логе.",
        "patch_done": "Патч успешно завершён",
        "patch_started": "Начинаю патчинг образа",
        "patch_success_title": "Готово!",
        "patch_success_message": "✓ Образ успешно пропатчен.\n\nФайл сохранён здесь:\n{path}",
        "apk_ready": "Magisk APK загружен и выбран",
        "versions_updated": "Список версий обновлён",
        "choose_boot": "Выбрать boot образ",
        "busy": "Дождитесь завершения текущей задачи.",
        "latest_started": "Загрузка последней версии Magisk…",
    },
    "en_US": {
        "patch_subtitle": "Choose an image and configure the Magisk patch options.",
        "file_hint": "Select the source boot or recovery image.",
        "options_hint": "Options passed to Magisk while patching the image.",
        "selected_apk": "Selected Magisk APK",
        "log_file": "Log file",
        "open_log": "Open log",
        "download_subtitle": "Choose a local APK or download a Magisk release.",
        "download_hint": "Download sources and preferences",
        "magisk_source": "Magisk source",
        "download_latest_source": "Download latest release",
        "confirm_download_source": "Download the latest APK from the selected source?",
        "list_hint": "Choose a version to use for patching.",
        "about_subtitle": "Application and environment information.",
        "ready": "Ready",
        "working": "Working…",
        "no_versions": "No versions found. Refresh the list or add an APK to prebuilt.",
        "local_only": "Local mode is on — APK files are read from prebuilt.",
        "download_failed": "APK download failed. See the log file for details.",
        "patch_failed": "Patching did not finish. See the log file for details.",
        "patch_done": "Patch completed successfully",
        "patch_started": "Starting image patch",
        "patch_success_title": "Done!",
        "patch_success_message": "✓ The image was patched successfully.\n\nSaved file:\n{path}",
        "apk_ready": "Magisk APK downloaded and selected",
        "versions_updated": "Version list updated",
        "choose_boot": "Choose boot image",
        "busy": "Wait for the current task to finish.",
        "latest_started": "Downloading the latest Magisk release…",
    },
}


class _ProgressProxy:
    """Thread-safe adapter for download and patch workers."""

    def __init__(self, app: "MagiskPatcherUI") -> None:
        self._app = app

    def set(self, value: float) -> None:
        self._app._post_ui_event("progress", value)


class MagiskPatcherUI(ctk.CTk):
    """A small, responsive CustomTkinter shell around the patching tools."""

    def __init__(self, *args: Any, show_splash: bool = False, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.title("Rootium Loading…" if show_splash else TITLE)
        self.geometry("460x260" if show_splash else f"{WIDTH}x{HEIGHT}")
        if show_splash:
            self.minsize(1, 1)
        else:
            self.minsize(MIN_WIDTH, MIN_HEIGHT)
        ctk.set_appearance_mode("system")

        self._ui_events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self._task_running = False
        self._closed = False
        self._active_page = "patcher"
        self._prebuilt_dir = Path.cwd() / "prebuilt"
        self._available_magisk: dict[str, str | None] = {}
        self._busy_widgets: list[ctk.CTkButton] = []
        self.magisk_list: list[ctk.CTkRadioButton] = []
        self._startup_splash: RootiumSplash | None = None
        self._startup_after_id: str | None = None
        self._page_animation_id: str | None = None
        self._page_animation_frame: ctk.CTkFrame | None = None

        self.lang = ctk.StringVar(value=Language.select)
        self.lang_dict = getattr(Language, self.lang.get(), Language.ru_RU)
        self.bootimg = ctk.StringVar()
        self.arch = ctk.StringVar(value="arm64")
        self.magisk_select = ctk.StringVar(value=self.langget("magisk is not select"))
        self.magisk_select_int = ctk.StringVar()
        self.keep_verity = ctk.BooleanVar(value=True)
        self.keep_forceencrypt = ctk.BooleanVar(value=True)
        self.patchvbmeta_flag = ctk.BooleanVar(value=False)
        self.recoverymode = ctk.BooleanVar(value=False)
        self.legacysar = ctk.BooleanVar(value=False)
        self.progress = ctk.DoubleVar(value=0)
        self.progress_text = ctk.StringVar(value="0%")
        self._progress_target = 0.0
        self._progress_animation_id: str | None = None
        self.status_text = ctk.StringVar(value=self.copy("ready"))
        self.loglevel = ctk.IntVar(value=logging.INFO)

        self.isproxy = ctk.BooleanVar(value=False)
        self.proxy = ctk.StringVar(value="127.0.0.1:7890")
        self.ismirror = ctk.BooleanVar(value=False)
        self.mirror = ctk.StringVar(value="")
        self.isjsdelivr = ctk.BooleanVar(value=True)
        self.uselocal = ctk.BooleanVar(value=True)
        self.magisk_source = ctk.StringVar(value="Magisk")

        self._progress_proxy = _ProgressProxy(self)
        self.log_path = Path.cwd() / "logs" / "rootium.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log = logging.getLogger(f"rootium.ui.{id(self)}")
        self.log.setLevel(logging.DEBUG)
        self.log.propagate = False
        self.loghandler = RotatingFileHandler(
            self.log_path, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
        )
        self.loghandler.setFormatter(
            logging.Formatter("%(asctime)s  %(levelname)s  %(message)s", datefmt="%H:%M:%S")
        )
        self.loghandler.setLevel(self.loglevel.get())
        self.log.addHandler(self.loghandler)

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._event_poll_id = self.after(40, self._drain_ui_events)
        if show_splash:
            self._startup_started = monotonic()
            self._startup_splash = RootiumSplash(self, VERSION)
            close_packaged_splash()
            self._startup_after_id = self.after(80, self._initialize_startup)
        else:
            self._build_widgets()
            self._log_environment()

    def _initialize_startup(self) -> None:
        """Build Tk widgets on the main thread while the splash is visible."""
        self._startup_after_id = None
        if self._closed:
            return
        try:
            self._build_widgets()
            self._log_environment()
        except Exception as error:
            self.log.exception("Interface initialization failed")
            if self._startup_splash is not None:
                self._startup_splash.destroy()
                self._startup_splash = None
            messagebox.showerror("Rootium", str(error), parent=self)
            self._on_close()
            return

        if self._startup_splash is not None:
            self._startup_splash.lift()
        # Keep the splash readable, without sleeping or blocking the event loop.
        elapsed_ms = int((monotonic() - self._startup_started) * 1000)
        self._startup_after_id = self.after(max(0, 900 - elapsed_ms), self._reveal_main_window)

    def _reveal_main_window(self) -> None:
        self._startup_after_id = None
        if self._closed:
            return
        if self._startup_splash is not None:
            self._startup_splash.destroy()
            self._startup_splash = None
        self.title(TITLE)
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        self.geometry(f"{WIDTH}x{HEIGHT}")
        centerWindow(self)
        self.lift()

    def copy(self, key: str) -> str:
        language_copy = UI_COPY.get(self.lang.get(), UI_COPY["ru_RU"])
        return language_copy.get(key, key)

    def langget(self, key: str) -> str:
        return self.lang_dict.get(key) or key

    def write(self, *args: Any) -> None:
        """File-like adapter: worker messages go straight to the file logger."""
        self._write_log(" ".join(str(arg) for arg in args))

    def flush(self) -> None:
        self.loghandler.flush()

    def _write_log(self, message: str) -> None:
        if message.strip() and not self._closed:
            # logging handlers serialize concurrent writes; no Tk calls are needed.
            self.log.info("%s", message.rstrip())

    def _notify_problem(self, message: str) -> None:
        self.log.warning("%s", message)
        self.status_text.set(message)
        messagebox.showwarning("Rootium", message, parent=self)

    def _post_ui_event(self, event: str, value: Any) -> None:
        if not self._closed:
            self._ui_events.put((event, value))

    def _drain_ui_events(self) -> None:
        if self._closed:
            return
        while True:
            try:
                event, value = self._ui_events.get_nowait()
            except queue.Empty:
                break

            if event == "progress":
                self._set_progress(value)
            elif event == "task_done":
                result, callback = value
                self._finish_task()
                if callback:
                    try:
                        callback(result)
                    except Exception:
                        self.log.exception("Task completion callback failed")
            elif event == "task_error":
                error, details = value
                self._finish_task()
                self._set_progress(0)
                self.log.error("Background task failed: %s\n%s", error, details.rstrip())
                messagebox.showerror(
                    "Rootium",
                    f"{error}\n\n{self.copy('log_file')}: {self.log_path}",
                    parent=self,
                )

        self._event_poll_id = self.after(40, self._drain_ui_events)

    def _run_background(
        self,
        label: str,
        operation: Callable[[], Any],
        on_success: Callable[[Any], None] | None = None,
    ) -> bool:
        if self._task_running:
            self.status_text.set(self.copy("busy"))
            self._write_log(self.copy("busy"))
            return False

        self._task_running = True
        self._set_progress(0)
        self._set_busy(True, label)

        def run() -> None:
            try:
                result = operation()
            except Exception as error:  # surfaced on the UI thread below
                self._post_ui_event("task_error", (error, traceback.format_exc()))
            else:
                self._post_ui_event("task_done", (result, on_success))

        threading.Thread(target=run, name="rootium-task", daemon=True).start()
        return True

    def _finish_task(self) -> None:
        self._task_running = False
        self._set_busy(False)

    def _set_busy(self, busy: bool, label: str | None = None) -> None:
        self.status_text.set(label or (self.copy("working") if busy else self.copy("ready")))
        for widget in self._busy_widgets:
            if widget.winfo_exists():
                widget.configure(state="disabled" if busy else "normal")

    def _set_progress(self, value: float) -> None:
        self._progress_target = max(0.0, min(100.0, float(value)))
        if self._progress_animation_id is None and not self._closed:
            self._progress_animation_id = self.after(16, self._animate_progress)

    def _animate_progress(self) -> None:
        self._progress_animation_id = None
        if self._closed:
            return

        current = self.progress.get()
        distance = self._progress_target - current
        if abs(distance) < 0.2:
            current = self._progress_target
        else:
            current += distance * 0.3

        self.progress.set(current)
        self.progress_text.set(f"{current:.0f}%")
        progressbar = getattr(self, "progressbar", None)
        if progressbar is not None and progressbar.winfo_exists():
            progressbar.set(current / 100)
        if current != self._progress_target:
            self._progress_animation_id = self.after(16, self._animate_progress)

    def _log_environment(self) -> None:
        print("— Rootium session", file=self)
        print(f"OS: {OS}{f' ({REL})' if REL else ''}  •  Arch: {ARCH}", file=self)
        print(f"Working folder: {Path.cwd()}", file=self)
        if OS in ("windows", "macos"):
            print(f"magiskboot: {PREBUILT_MAGISKBOOT}", file=self)
            if not op.isfile(PREBUILT_MAGISKBOOT):
                print("Warning: prebuilt magiskboot was not found.", file=self)
        elif OS == "linux":
            print("Linux uses magiskboot extracted from the selected Magisk APK.", file=self)

    def _build_widgets(self) -> None:
        self._cancel_page_animation()
        for child in self.winfo_children():
            if child is not self._startup_splash:
                child.destroy()

        self._busy_widgets = []
        self.grid_columnconfigure(0, weight=0, minsize=228)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        self._build_sidebar()
        self.content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=(18, 22), pady=(18, 10))
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        self.patcher_frame = ctk.CTkFrame(self.content_frame, corner_radius=0, fg_color="transparent")
        self.download_frame = ctk.CTkFrame(self.content_frame, corner_radius=0, fg_color="transparent")
        self.other_frame = ctk.CTkFrame(self.content_frame, corner_radius=0, fg_color="transparent")
        self._build_patcher_page()
        self._build_download_page()
        self._build_about_page()
        self._build_statusbar()
        self._show_page(self._active_page)

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=228, corner_radius=0, fg_color=("#F0F3F8", "#151A24"))
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(24, 26))
        ctk.CTkLabel(
            brand,
            text="ROOTIUM",
            font=ctk.CTkFont(size=25, weight="bold"),
            text_color=("#1769E0", "#70A7FF"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            brand,
            text=f"BOOT IMAGE PATCHER  ·  {VERSION}",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=("#788397", "#929DB0"),
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        nav_items = (
            ("patcher", "⌂", self.langget("Home")),
            ("download", "↓", self.langget("Select and Download")),
            ("other", "ⓘ", self.langget("Other")),
        )
        for page, icon, label in nav_items:
            button = ctk.CTkButton(
                sidebar,
                text=f"{icon}   {label}",
                height=44,
                corner_radius=10,
                anchor="w",
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color="transparent",
                text_color=("#384357", "#D2D9E5"),
                hover_color=("#E2E8F1", "#252D3B"),
                command=lambda name=page: self._show_page(name),
            )
            button.pack(fill="x", padx=12, pady=3)
            self.nav_buttons[page] = button

        ctk.CTkFrame(sidebar, height=1, fg_color=("#DDE3EC", "#293140")).pack(
            fill="x", padx=16, pady=(18, 12)
        )

        ctk.CTkLabel(
            sidebar,
            text=self.langget("scaling"),
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#788397", "#929DB0"),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 5))
        theme_menu = ctk.CTkSegmentedButton(
            sidebar,
            values=["system", "light", "dark"],
            command=self.change_theme,
            height=30,
        )
        theme_menu.set("system")
        theme_menu.pack(fill="x", padx=16, pady=(0, 17))

        language_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        language_row.pack(fill="x", padx=14, pady=(0, 8))
        ctk.CTkLabel(language_row, text="🌐", width=27).pack(side="left")
        ctk.CTkComboBox(
            language_row,
            values=Language.supports,
            variable=self.lang,
            width=112,
            height=32,
            corner_radius=8,
        ).pack(side="left", fill="x", expand=True, padx=(3, 5))
        ctk.CTkButton(
            language_row,
            text="OK",
            width=38,
            height=32,
            corner_radius=8,
            command=self.refresh_widgets,
        ).pack(side="right")

        ctk.CTkLabel(
            sidebar,
            text=f"{OS.capitalize()}  ·  {ARCH}",
            font=ctk.CTkFont(size=11),
            text_color=("#788397", "#929DB0"),
            anchor="w",
        ).pack(side="bottom", fill="x", padx=20, pady=(3, 18))
        source_link = ctk.CTkLabel(
            sidebar,
            text="CustomTkinter",
            font=ctk.CTkFont(size=11, underline=True),
            text_color=("#1769E0", "#70A7FF"),
            cursor="hand2",
            anchor="w",
        )
        source_link.pack(side="bottom", fill="x", padx=20, pady=(0, 5))
        source_link.bind("<Button-1>", lambda _event: self._open_url("https://customtkinter.tomschimansky.com"))

    def _build_statusbar(self) -> None:
        statusbar = ctk.CTkFrame(self, height=40, corner_radius=0, fg_color=("#F0F3F8", "#151A24"))
        statusbar.grid(row=1, column=0, columnspan=2, sticky="ew")
        statusbar.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(
            statusbar,
            textvariable=self.status_text,
            font=ctk.CTkFont(size=11),
            text_color=("#536176", "#A8B2C2"),
            anchor="w",
            width=220,
        ).grid(row=0, column=0, padx=(18, 12), pady=8, sticky="w")
        self.progressbar = ctk.CTkProgressBar(statusbar, height=7, corner_radius=10, progress_color=("#1769E0", "#70A7FF"))
        self.progressbar.grid(row=0, column=1, padx=8, pady=8, sticky="ew")
        self.progressbar.set(self.progress.get() / 100)
        ctk.CTkLabel(
            statusbar,
            textvariable=self.progress_text,
            width=45,
            anchor="e",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#536176", "#A8B2C2"),
        ).grid(row=0, column=2, padx=(8, 18), pady=8, sticky="e")

    def _page_heading(self, parent: ctk.CTkFrame, title: str, subtitle: str) -> None:
        heading = ctk.CTkFrame(parent, fg_color="transparent")
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(
            heading,
            text=title,
            font=ctk.CTkFont(size=25, weight="bold"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            heading,
            text=subtitle,
            font=ctk.CTkFont(size=12),
            text_color=("#748096", "#98A3B5"),
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

    def _card(
        self,
        parent: ctk.CTkFrame,
        title: str,
        description: str | None = None,
    ) -> tuple[ctk.CTkFrame, ctk.CTkFrame]:
        card = ctk.CTkFrame(
            parent,
            corner_radius=14,
            border_width=1,
            border_color=("#E2E7EF", "#2A3342"),
            fg_color=("#FFFFFF", "#1B222E"),
        )
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(13, 0))
        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).pack(fill="x")
        if description:
            ctk.CTkLabel(
                header,
                text=description,
                font=ctk.CTkFont(size=11),
                text_color=("#7A8699", "#98A3B5"),
                anchor="w",
                justify="left",
                wraplength=820,
            ).pack(fill="x", pady=(3, 0))
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(11, 15))
        return card, body

    def _build_patcher_page(self) -> None:
        page = self.patcher_frame
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(4, weight=1)
        self._page_heading(page, self.langget("Home"), self.copy("patch_subtitle"))

        file_card, file_body = self._card(
            page, self.langget("boot img"), self.copy("file_hint")
        )
        file_body.grid_columnconfigure(0, weight=1)
        self.boot_entry = ctk.CTkEntry(
            file_body,
            textvariable=self.bootimg,
            height=38,
            corner_radius=9,
            placeholder_text=self.copy("choose_boot"),
        )
        self.boot_entry.grid(row=0, column=0, sticky="ew", padx=(0, 9))
        ctk.CTkButton(
            file_body,
            text=self.langget("choose file"),
            height=38,
            corner_radius=9,
            command=self.file_choose_dialog,
        ).grid(row=0, column=1, sticky="e")
        file_card.grid(row=1, column=0, sticky="ew", pady=(0, 11))

        options_card, options_body = self._card(
            page, self.langget("settings"), self.copy("options_hint")
        )
        options_body.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(
            options_body,
            text=self.langget("arch"),
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=(0, 18), pady=(0, 10))
        ctk.CTkSegmentedButton(
            options_body,
            values=["arm64", "arm", "x86_64", "x86"],
            variable=self.arch,
            corner_radius=8,
        ).grid(row=0, column=1, sticky="w", pady=(0, 10))

        switch_specs = (
            (self.langget("keep verity"), self.keep_verity),
            (self.langget("keep encypt"), self.keep_forceencrypt),
            (self.langget("patch vbmeta flag"), self.patchvbmeta_flag),
            (self.langget("recovery"), self.recoverymode),
        )
        switch_frame = ctk.CTkFrame(options_body, fg_color="transparent")
        switch_frame.grid(row=1, column=0, columnspan=2, sticky="ew")
        switch_frame.grid_columnconfigure((0, 1), weight=1)
        for index, (label, variable) in enumerate(switch_specs):
            switch = ctk.CTkSwitch(switch_frame, text=label, variable=variable, font=ctk.CTkFont(size=12))
            switch.grid(row=index // 2, column=index % 2, sticky="w", padx=(0, 20), pady=5)
        ctk.CTkSwitch(
            switch_frame,
            text=self.langget("legacy sar"),
            variable=self.legacysar,
            font=ctk.CTkFont(size=12),
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(5, 0))
        options_card.grid(row=2, column=0, sticky="ew", pady=(0, 11))

        action_card, action_body = self._card(page, self.copy("selected_apk"))
        action_body.grid_columnconfigure(0, weight=1)
        self.magisk_status_label = ctk.CTkLabel(
            action_body,
            textvariable=self.magisk_select,
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
            wraplength=440,
        )
        self.magisk_status_label.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        open_log_button = ctk.CTkButton(
            action_body,
            text=self.copy("open_log"),
            width=110,
            height=38,
            corner_radius=9,
            fg_color=("#E8EDF4", "#2A3342"),
            text_color=("#354156", "#D2D9E5"),
            hover_color=("#DDE4EE", "#354155"),
            command=self.open_log,
        )
        open_log_button.grid(row=0, column=1, padx=(0, 8))
        self.start_patch_button = ctk.CTkButton(
            action_body,
            text=self.langget("start patch"),
            width=150,
            height=38,
            corner_radius=9,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#1769E0", "#2878E8"),
            hover_color=("#0F56BE", "#1769D1"),
            command=self.start_patch,
        )
        self.start_patch_button.grid(row=0, column=2)
        self._busy_widgets.append(self.start_patch_button)
        action_card.grid(row=3, column=0, sticky="ew", pady=(0, 11))

    def _build_download_page(self) -> None:
        page = self.download_frame
        page.grid_columnconfigure(0, weight=0, minsize=315)
        page.grid_columnconfigure(1, weight=1)
        page.grid_rowconfigure(1, weight=1)
        self._page_heading(page, self.langget("Select and Download"), self.copy("download_subtitle"))

        settings_card, settings_body = self._card(
            page, self.langget("settings"), self.copy("download_hint")
        )
        settings_body.grid_columnconfigure(0, weight=1)
        self.download_latest_button = ctk.CTkButton(
            settings_body,
            text=self.copy("download_latest_source"),
            height=40,
            corner_radius=9,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.download_latest_magisk,
        )
        self.download_latest_button.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._busy_widgets.append(self.download_latest_button)

        ctk.CTkLabel(
            settings_body,
            text=self.copy("magisk_source"),
            font=ctk.CTkFont(size=11, weight="bold"),
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(0, 5))
        self.source_menu = ctk.CTkOptionMenu(
            settings_body,
            variable=self.magisk_source,
            values=["Magisk", "KitsuneMagisk Next"],
            command=self._on_source_change,
            height=34,
            corner_radius=8,
            dynamic_resizing=False,
        )
        self.source_menu.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        self.proxy_switch = ctk.CTkSwitch(
            settings_body,
            text=self.langget("use proxy"),
            variable=self.isproxy,
            command=self._sync_download_options,
            font=ctk.CTkFont(size=12),
        )
        self.proxy_switch.grid(row=3, column=0, sticky="w", pady=(2, 5))
        self.download_proxy_url = ctk.CTkEntry(
            settings_body,
            textvariable=self.proxy,
            placeholder_text="127.0.0.1:7890",
            height=34,
            corner_radius=8,
        )
        self.download_proxy_url.grid(row=4, column=0, sticky="ew", pady=(0, 10))

        self.mirror_switch = ctk.CTkSwitch(
            settings_body,
            text=self.langget("github mirror"),
            variable=self.ismirror,
            command=self._sync_download_options,
            font=ctk.CTkFont(size=12),
        )
        self.mirror_switch.grid(row=5, column=0, sticky="w", pady=(2, 5))
        self.download_mirror_entry = ctk.CTkEntry(
            settings_body,
            textvariable=self.mirror,
            placeholder_text=self.langget("input your git mirror here"),
            height=34,
            corner_radius=8,
        )
        self.download_mirror_entry.grid(row=6, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkSwitch(
            settings_body,
            text=self.langget("use jsdelivr"),
            variable=self.isjsdelivr,
            font=ctk.CTkFont(size=12),
        ).grid(row=7, column=0, sticky="w", pady=5)
        self.local_switch = ctk.CTkSwitch(
            settings_body,
            text=self.langget("use local file"),
            variable=self.uselocal,
            command=self._sync_download_options,
            font=ctk.CTkFont(size=12),
        )
        self.local_switch.grid(row=8, column=0, sticky="w", pady=5)

        self.refresh_magisk_button = ctk.CTkButton(
            settings_body,
            text=self.langget("refresh list"),
            height=36,
            corner_radius=9,
            fg_color=("#E8EDF4", "#2A3342"),
            text_color=("#354156", "#D2D9E5"),
            hover_color=("#DDE4EE", "#354155"),
            command=self.refresh_magisk,
        )
        self.refresh_magisk_button.grid(row=9, column=0, sticky="ew", pady=(12, 0))
        self._busy_widgets.append(self.refresh_magisk_button)
        settings_card.grid(row=1, column=0, sticky="nsew", padx=(0, 12))

        versions_card, versions_body = self._card(
            page, self.langget("available magisk list"), self.copy("list_hint")
        )
        versions_body.grid_rowconfigure(0, weight=1)
        versions_body.grid_columnconfigure(0, weight=1)
        self.download_list_frame = ctk.CTkScrollableFrame(
            versions_body,
            corner_radius=9,
            fg_color=("#F7F9FC", "#151B25"),
        )
        self.download_list_frame.grid(row=0, column=0, sticky="nsew")
        versions_card.grid(row=1, column=1, sticky="nsew")
        self._sync_download_options()
        self._render_magisk_list()

    def _build_about_page(self) -> None:
        page = self.other_frame
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        self._page_heading(page, self.langget("Other"), self.copy("about_subtitle"))

        info_card, info_body = self._card(page, self.langget("introduce"))
        info_body.grid_columnconfigure(0, weight=1)
        info_body.grid_rowconfigure(0, weight=1)
        self.about_text = ctk.CTkTextbox(
            info_body,
            corner_radius=9,
            font=ctk.CTkFont(family="Consolas", size=11),
            wrap="word",
        )
        self.about_text.insert("1.0", INTRODUCE)
        self.about_text.configure(state="disabled")
        self.about_text.grid(row=0, column=0, sticky="nsew")
        info_card.grid(row=1, column=0, sticky="nsew", pady=(0, 12))

        tools_card, tools_body = self._card(page, self.langget("settings"))
        tools_body.grid_columnconfigure(2, weight=1)
        ctk.CTkButton(
            tools_body,
            text=self.langget("vist github"),
            height=36,
            corner_radius=9,
            command=lambda: self._open_url("https://github.com/DeathLegend-code/Rootium/"),
        ).grid(row=0, column=0, padx=(0, 14))
        ctk.CTkLabel(tools_body, text=self.langget("log level")).grid(row=0, column=1, sticky="w")
        level_slider = ctk.CTkSlider(
            tools_body,
            from_=logging.DEBUG,
            to=logging.CRITICAL,
            number_of_steps=4,
            variable=self.loglevel,
            command=self.set_log_level,
        )
        level_slider.grid(row=0, column=2, sticky="ew", padx=10)
        level_slider.set(self.loglevel.get())
        ctk.CTkLabel(tools_body, textvariable=self.loglevel, width=28).grid(row=0, column=3)
        ctk.CTkLabel(tools_body, text=self.langget("scaling") + ":").grid(
            row=0, column=4, padx=(18, 6)
        )
        scaling_menu = ctk.CTkOptionMenu(
            tools_body,
            values=["0.75", "0.8", "1.0", "1.25", "1.5", "2"],
            command=self.ui_scaling_event,
            width=82,
        )
        scaling_menu.set("1.0")
        scaling_menu.grid(row=0, column=5)
        tools_card.grid(row=2, column=0, sticky="ew")

    def _render_magisk_list(self) -> None:
        frame = getattr(self, "download_list_frame", None)
        if frame is None or not frame.winfo_exists():
            return
        for child in frame.winfo_children():
            child.destroy()
        self.magisk_list = []

        if not self._available_magisk:
            hint = self.copy("no_versions")
            if self.uselocal.get():
                hint = self.copy("local_only") + "\n" + hint
            ctk.CTkLabel(
                frame,
                text=hint,
                justify="left",
                wraplength=560,
                text_color=("#788397", "#98A3B5"),
                anchor="w",
            ).pack(fill="x", padx=13, pady=14)
            return

        for name in sorted(self._available_magisk, reverse=True):
            radio = ctk.CTkRadioButton(
                frame,
                text=name,
                value=name,
                variable=self.magisk_select_int,
                command=lambda selected=name: self._select_magisk(selected),
                font=ctk.CTkFont(size=12),
                corner_radius=8,
            )
            radio.pack(fill="x", padx=12, pady=7)
            self.magisk_list.append(radio)

    def _sync_download_options(self) -> None:
        if not hasattr(self, "download_proxy_url"):
            return
        if self.isproxy.get():
            self.download_proxy_url.grid()
        else:
            self.download_proxy_url.grid_remove()
        if self.ismirror.get() and not self.uselocal.get():
            self.download_mirror_entry.grid()
        else:
            self.download_mirror_entry.grid_remove()

    def _select_magisk(self, name: str) -> None:
        apk_path = self._prebuilt_dir / name
        if apk_path.is_file():
            self._set_magisk_selected(name)
            self._show_page("patcher")
            return
        if self.uselocal.get():
            self._notify_problem(f"APK not found: {apk_path}")
            return

        url = self._available_magisk.get(name)
        if not url:
            self._notify_problem(f"No download URL was returned for {name}.")
            return
        use_mirror = self.ismirror.get() and not self.isjsdelivr.get() and bool(self.mirror.get().strip())
        mirror_url = self.mirror.get().strip().rstrip("/")
        use_proxy = self.isproxy.get()
        proxy_address = self.proxy.get()
        download_error = self.copy("download_failed")

        def download() -> Path:
            self._prebuilt_dir.mkdir(parents=True, exist_ok=True)
            if apk_path.is_file():
                print(self.langget("file exist, no need download"), file=self)
                return apk_path
            if use_mirror:
                url_to_download = url.replace("https://github.com", mirror_url, 1)
            else:
                url_to_download = url
            success = utils.downloadFile(
                url_to_download,
                str(apk_path),
                use_proxy,
                proxy_address,
                self._progress_proxy,
                self,
            )
            if not success:
                raise RuntimeError(download_error)
            return apk_path

        def selected(path: Path) -> None:
            if path.is_file():
                self._set_magisk_selected(name)
                self._show_page("patcher")
                self.status_text.set(self.copy("apk_ready"))

        self._run_background(self.langget("start download"), download, selected)

    def _set_magisk_selected(self, name: str) -> None:
        self.magisk_select_int.set(name)
        self.magisk_select.set(f"{self.langget('current magisk')} [{name}]")

    def start_patch(self) -> None:
        boot_image = Path(self.bootimg.get()).expanduser()
        output_image = (Path.cwd() / "new-boot.img").resolve()
        magisk_name = self.magisk_select_int.get().strip()
        magisk_apk = self._prebuilt_dir / magisk_name

        if not boot_image.is_file():
            self._notify_problem(self.langget("please select a exist boot image"))
            return
        if not magisk_name or not magisk_apk.is_file():
            self._notify_problem(self.langget("please select a valid magisk apk"))
            return
        if OS != "linux" and not op.isfile(PREBUILT_MAGISKBOOT):
            self._notify_problem(f"magiskboot not found: {PREBUILT_MAGISKBOOT}")
            return
        patch_options = (
            self.arch.get(),
            self.keep_verity.get(),
            self.keep_forceencrypt.get(),
            self.patchvbmeta_flag.get(),
            self.recoverymode.get(),
            self.legacysar.get(),
        )

        def patch() -> bool:
            version = utils.getMagiskApkVersion(str(magisk_apk))
            if version:
                version_text = utils.convertVercode2Ver(version)
                if isinstance(version_text, bytes):
                    version_text = version_text.decode("utf-8", errors="replace")
                print(
                    f"{self.langget('detect select magisk version is')} "
                    f"[{version_text}]",
                    file=self,
                )
            payload_format = utils.parseMagiskApk(
                str(magisk_apk), arch=patch_options[0], log=self
            )
            patcher = boot_patch.BootPatcher(
                PREBUILT_MAGISKBOOT,
                patch_options[1],
                patch_options[2],
                patch_options[3],
                patch_options[4],
                patch_options[5],
                self._progress_proxy,
                self,
                payload_format=payload_format,
            )
            return patcher.patch(str(boot_image))

        def finished(success: bool) -> None:
            if success:
                self.status_text.set(self.copy("patch_done"))
                messagebox.showinfo(
                    self.copy("patch_success_title"),
                    self.copy("patch_success_message").format(path=output_image),
                    parent=self,
                )
            else:
                self._set_progress(0)
                self.status_text.set(self.copy("patch_failed"))

        print(f"— {self.copy('patch_started')}: {boot_image}", file=self)
        self._run_background(self.copy("working"), patch, finished)

    def refresh_magisk(self) -> None:
        print(self.langget("refresh magisk list"), file=self)
        if self.uselocal.get():
            self._prebuilt_dir.mkdir(parents=True, exist_ok=True)
            self._available_magisk = {
                path.name: None
                for path in self._prebuilt_dir.rglob("*")
                if path.is_file() and path.suffix.lower() == ".apk"
            }
            self._render_magisk_list()
            if not self._available_magisk:
                print(self.langget("cannot find any apk, please download and put them into prebuilt dir"), file=self)
            self.status_text.set(self.copy("versions_updated"))
            return

        release_url = self._release_api_url()
        use_proxy = self.isproxy.get()
        proxy_address = self.proxy.get()
        use_jsdelivr = self.isjsdelivr.get()

        def fetch() -> dict[str, str | None]:
            return utils.getReleaseList(
                url=release_url,
                isproxy=use_proxy,
                proxyaddr=proxy_address,
                isjsdelivr=use_jsdelivr,
                log=self,
            )

        def updated(releases: dict[str, str | None]) -> None:
            self._available_magisk = releases or {}
            self._render_magisk_list()
            self.status_text.set(self.copy("versions_updated"))

        self._run_background(self.langget("refresh magisk list"), fetch, updated)

    def _release_api_url(self) -> str:
        sources = {
            "Magisk": utils.DEFAULT_MAGISK_API_URL,
            "KitsuneMagisk Next": utils.KITSUNE_MAGISK_API_URL,
        }
        return sources.get(self.magisk_source.get(), utils.DEFAULT_MAGISK_API_URL)

    def _on_source_change(self, source: str) -> None:
        self.magisk_source.set(source)
        self.uselocal.set(False)
        self.magisk_select_int.set("")
        self.magisk_select.set(self.langget("magisk is not select"))
        self._sync_download_options()
        self.refresh_magisk()

    def download_latest_magisk(self) -> None:
        source = self.magisk_source.get()
        source_url = self._release_api_url()
        use_proxy = self.isproxy.get()
        proxy_address = self.proxy.get()
        use_jsdelivr = self.isjsdelivr.get()
        use_mirror = self.ismirror.get() and not use_jsdelivr and bool(self.mirror.get().strip())
        mirror_url = self.mirror.get().strip().rstrip("/")
        download_error = self.copy("download_failed")
        if not messagebox.askyesno(
            "Rootium",
            f"{self.copy('confirm_download_source')}\n\n{source}",
            parent=self,
        ):
            return

        def download() -> str:
            print(f"- Requesting latest {source} release…", file=self)
            releases = utils.getReleaseList(
                url=source_url,
                isproxy=use_proxy,
                proxyaddr=proxy_address,
                isjsdelivr=use_jsdelivr,
                log=self,
            )
            if not releases:
                raise RuntimeError(f"No suitable APK releases found for {source}.")

            name, download_url = next(iter(releases.items()))
            if use_mirror:
                download_url = download_url.replace("https://github.com", mirror_url, 1)
            self._prebuilt_dir.mkdir(parents=True, exist_ok=True)
            target = self._prebuilt_dir / name
            success = utils.downloadFile(
                download_url,
                str(target),
                use_proxy,
                proxy_address,
                self._progress_proxy,
                self,
            )
            if not success:
                raise RuntimeError(download_error)
            print(f"- Downloaded {source}: {name}", file=self)
            return name

        def downloaded(name: str) -> None:
            self._available_magisk[name] = None
            self._set_magisk_selected(name)
            self._render_magisk_list()
            self.status_text.set(self.copy("apk_ready"))

        self._run_background(self.copy("latest_started"), download, downloaded)

    def file_choose_dialog(self) -> None:
        selected = filedialog.askopenfilename(
            parent=self,
            title=self.copy("choose_boot"),
            initialdir=str(Path(self.bootimg.get()).parent) if self.bootimg.get() else str(Path.cwd()),
            filetypes=[
                ("Android boot images", "*.img *.bin"),
                ("All files", "*.*"),
            ],
        )
        if selected:
            self.bootimg.set(selected)

    def open_log(self) -> None:
        self.loghandler.flush()
        if hasattr(os, "startfile"):
            os.startfile(str(self.log_path))
        else:
            webbrowser.open(self.log_path.resolve().as_uri())

    def set_log_level(self, value: float | str) -> None:
        self.loghandler.setLevel(int(float(value)))

    def change_theme(self, theme: str) -> None:
        ctk.set_appearance_mode(theme)

    def ui_scaling_event(self, value: str) -> None:
        scale = float(value)
        ctk.set_widget_scaling(scale)
        ctk.set_window_scaling(scale)

    def _show_page(self, name: str) -> None:
        pages = {
            "patcher": self.patcher_frame,
            "download": self.download_frame,
            "other": self.other_frame,
        }
        if name not in pages:
            return

        target_frame = pages[name]
        if name == self._active_page and target_frame.winfo_manager() == "place":
            return

        self._cancel_page_animation()
        for frame in pages.values():
            frame.place_forget()
        self._active_page = name
        target_frame.place(relx=0.045, rely=0, relwidth=1, relheight=1)
        self._page_animation_frame = target_frame

        for page_name, button in self.nav_buttons.items():
            button.configure(
                fg_color=("#DCE8FA", "#263B5B") if page_name == name else "transparent",
                text_color=("#1458B8", "#8AB8FF") if page_name == name else ("#384357", "#D2D9E5"),
            )

        animation_started = monotonic()
        animation_duration = 0.22

        def animate_page() -> None:
            if self._closed or not target_frame.winfo_exists():
                self._page_animation_id = None
                self._page_animation_frame = None
                return
            progress = min(1.0, (monotonic() - animation_started) / animation_duration)
            eased = 1 - (1 - progress) ** 3
            target_frame.place_configure(relx=0.045 * (1 - eased))
            if progress < 1:
                self._page_animation_id = self.after(16, animate_page)
            else:
                target_frame.place_configure(relx=0)
                self._page_animation_id = None
                self._page_animation_frame = None

        self._page_animation_id = self.after(16, animate_page)

    def _cancel_page_animation(self) -> None:
        if self._page_animation_id is not None:
            try:
                self.after_cancel(self._page_animation_id)
            except Exception:
                pass
            self._page_animation_id = None
        if self._page_animation_frame is not None:
            try:
                self._page_animation_frame.place_forget()
            except Exception:
                pass
            self._page_animation_frame = None

    def change_frame_patcher(self) -> None:
        self._show_page("patcher")

    def change_frame_download(self) -> None:
        self._show_page("download")

    def change_frame_other(self) -> None:
        self._show_page("other")

    def refresh_widgets(self) -> None:
        selected_language = self.lang.get()
        if selected_language not in Language.supports:
            selected_language = Language.supports[0]
            self.lang.set(selected_language)
        Language.select = selected_language
        self.lang_dict = getattr(Language, selected_language, Language.ru_RU)
        selected_magisk = self.magisk_select_int.get()
        if selected_magisk:
            self._set_magisk_selected(selected_magisk)
        else:
            self.magisk_select.set(self.langget("magisk is not select"))
        self.status_text.set(self.copy("ready"))
        self._build_widgets()

    def _open_url(self, url: str) -> None:
        webbrowser.open(url)

    def _on_close(self) -> None:
        self._closed = True
        self._cancel_page_animation()
        if self._progress_animation_id is not None:
            try:
                self.after_cancel(self._progress_animation_id)
            except Exception:
                pass
            self._progress_animation_id = None
        if self._startup_after_id is not None:
            try:
                self.after_cancel(self._startup_after_id)
            except Exception:
                pass
            self._startup_after_id = None
        event_poll_id = getattr(self, "_event_poll_id", None)
        if event_poll_id is not None:
            try:
                self.after_cancel(event_poll_id)
            except Exception:
                pass
        if self._startup_splash is not None:
            try:
                self._startup_splash.destroy()
            except Exception:
                pass
            self._startup_splash = None
        self.log.removeHandler(self.loghandler)
        self.loghandler.flush()
        self.loghandler.close()
        self.destroy()


def centerWindow(parent: ctk.CTk) -> None:
    parent.update_idletasks()
    width, height = parent.winfo_width(), parent.winfo_height()
    screen_width, screen_height = parent.winfo_screenwidth(), parent.winfo_screenheight()
    x = max(0, (screen_width - width) // 2)
    y = max(0, (screen_height - height) // 2)
    parent.geometry(f"+{x}+{y}")


def _enable_windows_dpi_awareness(root: ctk.CTk) -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        scale_factor = ctypes.windll.shcore.GetScaleFactorForDevice(0)
        root.tk.call("tk", "scaling", scale_factor / 75)
    except (AttributeError, OSError):
        # Older Windows versions do not expose the shcore DPI APIs.
        pass


if __name__ == "__main__":
    app = MagiskPatcherUI(show_splash=True)
    _enable_windows_dpi_awareness(app)
    centerWindow(app)
    app.mainloop()
