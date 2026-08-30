import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from .. import theme as T
from ..base_tab import BaseTab
from ..paths import resolve
from ..player import format_time, PlayerState
from ..trim import trim_audio

_TIME_RE = re.compile(r"^(\d+):(\d{1,2})(?:\.(\d+))?$")


def _parse_time(text: str) -> float | None:
    """Parse 'M:SS', 'M:SS.s', 'MM:SS.s', or plain seconds. Return None on failure."""
    text = text.strip()
    if not text or text.startswith("-"):
        return None
    m = _TIME_RE.match(text)
    if m:
        mins = int(m.group(1))
        secs = int(m.group(2))
        frac = float(f"0.{m.group(3)}") if m.group(3) else 0.0
        return mins * 60 + secs + frac
    try:
        val = float(text)
        return val if val >= 0 else None
    except ValueError:
        return None


class TrimTab(BaseTab):
    TAB_NAME = "音频裁剪"
    ICON = "\u2702"
    HAS_PREVIEW = True
    FILE_EXTENSIONS = {".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma", ".opus"}
    FILE_DIALOG_TITLE = "选择音频文件"
    FILE_DIALOG_TYPES = [("Audio files", "*.mp3 *.flac *.wav *.aac *.ogg *.m4a *.wma *.opus"), ("All files", "*.*")]
    HINT_TEMPLATE = "已导入 {n} 个文件，将处理选中文件"

    def _build_settings(self):
        self._commit_after_id = None

        ttk.Label(self.transport_frame, text="裁剪范围:",
                  foreground=T.FG_DIM, font=(T.FONT, 9)).pack(side=tk.LEFT, padx=(16, 4))

        self._start_var = tk.StringVar(value="--:--.-")
        self._start_entry = tk.Entry(
            self.transport_frame, textvariable=self._start_var,
            width=8, font=("Consolas", 10), relief=tk.FLAT,
            bg=T.LOG_BG, fg=T.ACCENT, insertbackground=T.ACCENT,
            highlightthickness=1, highlightcolor=T.ACCENT, highlightbackground=T.BAR_DIM,
        )
        self._start_entry.pack(side=tk.LEFT, padx=(0, 2))
        self._start_entry.bind("<Return>", self._on_time_commit)
        self._start_entry.bind("<FocusOut>", self._on_time_commit)
        self._start_entry.bind("<KeyRelease>", self._schedule_commit)

        ttk.Label(self.transport_frame, text="~",
                  foreground=T.FG_DIM, font=("Consolas", 10)).pack(side=tk.LEFT, padx=(0, 2))

        self._end_var = tk.StringVar(value="--:--.-")
        self._end_entry = tk.Entry(
            self.transport_frame, textvariable=self._end_var,
            width=8, font=("Consolas", 10), relief=tk.FLAT,
            bg=T.LOG_BG, fg=T.ACCENT, insertbackground=T.ACCENT,
            highlightthickness=1, highlightcolor=T.ACCENT, highlightbackground=T.BAR_DIM,
        )
        self._end_entry.pack(side=tk.LEFT, padx=(0, 4))
        self._end_entry.bind("<Return>", self._on_time_commit)
        self._end_entry.bind("<FocusOut>", self._on_time_commit)
        self._end_entry.bind("<KeyRelease>", self._schedule_commit)

        row = ttk.Frame(self.settings_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="输出文件名:").pack(side=tk.LEFT, padx=(0, 4))
        self.name_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.name_var, width=24).pack(side=tk.LEFT)
        ttk.Label(row, text="（留空则为 原文件名_trimmed）",
                  foreground=T.FG_DIM).pack(side=tk.LEFT, padx=(8, 0))

    def _on_handles(self, start: float, end: float):
        self._start_var.set(format_time(start))
        self._end_var.set(format_time(end))

    def _schedule_commit(self, _event=None):
        if self._commit_after_id:
            self.after_cancel(self._commit_after_id)
        self._commit_after_id = self.after(400, self._on_time_commit)

    def _on_time_commit(self, _event=None):
        self._commit_after_id = None
        start = _parse_time(self._start_var.get())
        end = _parse_time(self._end_var.get())
        if start is None or end is None:
            old_s, old_e = self.waveform.get_handle_positions()
            self._start_var.set(format_time(old_s))
            self._end_var.set(format_time(old_e))
            return

        duration = self.waveform._duration if self.waveform._has_data else 0
        if duration <= 0:
            return

        start = max(0.0, min(start, duration))
        end = max(0.0, min(end, duration))
        if end - start < self.waveform.MIN_GAP_SEC:
            end = start + self.waveform.MIN_GAP_SEC
            if end > duration:
                end = duration
                start = max(0.0, end - self.waveform.MIN_GAP_SEC)

        self.waveform.set_handles(start, end)
        self._start_var.set(format_time(start))
        self._end_var.set(format_time(end))

    def retheme(self):
        super().retheme()
        for entry in (self._start_entry, self._end_entry):
            entry.configure(bg=T.LOG_BG, fg=T.ACCENT,
                            insertbackground=T.ACCENT, highlightbackground=T.BAR_DIM)

    def _validate(self) -> bool:
        if not resolve("ffmpeg"):
            self.log("[错误] 未找到 ffmpeg，请将其放到程序同目录。")
            return False
        if not self.files:
            return False
        if self._player is None or self._player.state == PlayerState.IDLE:
            self.log("[提示] 请等待音频加载完成。")
            return False
        return True

    def _on_start(self):
        if self._player and self._player.state == PlayerState.PLAYING:
            self._player.pause()
        super()._on_start()

    def _process_files(self, files: list[Path]):
        ffm_bin = resolve("ffmpeg")
        start, end = self.waveform.get_handle_positions()
        f = files[0]

        self.log(f"裁剪: {f.name}  [{format_time(start)} -> {format_time(end)}]")
        self.update_status(f.name, "裁剪中...")

        res = trim_audio(f, start, end, None, ffm_bin,
                         output_name=self.name_var.get().strip() or None)
        if res.success:
            self.log(f"  [成功] {res.message}")
            self.update_status(f.name, f"完成 -> {res.output.name}")
        else:
            self.log(f"  [失败] {res.message}")
            self.update_status(f.name, f"失败: {res.message}")
        self.step_progress()
        self._finish()
