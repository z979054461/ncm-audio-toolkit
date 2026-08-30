import tkinter as tk
from pathlib import Path
from tkinter import ttk

from .. import theme as T
from ..base_tab import BaseTab
from ..paths import resolve
from ..player import format_time, PlayerState
from ..trim import trim_audio


class TrimTab(BaseTab):
    TAB_NAME = "音频裁剪"
    ICON = "\u2702"
    HAS_SPECTRUM = True
    FILE_EXTENSIONS = {".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma", ".opus"}
    FILE_DIALOG_TITLE = "选择音频文件"
    FILE_DIALOG_TYPES = [("Audio files", "*.mp3 *.flac *.wav *.aac *.ogg *.m4a *.wma *.opus"), ("All files", "*.*")]
    HINT_TEMPLATE = "已导入 {n} 个文件，将处理选中文件"

    def _build_settings(self):
        self._range_caption = ttk.Label(self.spectrum_transport, text="裁剪范围:",
                                        foreground=T.FG_DIM, font=(T.FONT, 9))
        self._range_caption.pack(side=tk.LEFT, padx=(16, 4))
        self.range_var = tk.StringVar(value="--:-- ~ --:--")
        self._range_label = ttk.Label(self.spectrum_transport, textvariable=self.range_var,
                                      foreground=T.ACCENT, font=("Consolas", 10))
        self._range_label.pack(side=tk.LEFT)

        row = ttk.Frame(self.settings_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="输出文件名:").pack(side=tk.LEFT, padx=(0, 4))
        self.name_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.name_var, width=24).pack(side=tk.LEFT)
        ttk.Label(row, text="（留空则为 原文件名_trimmed）",
                  foreground=T.FG_DIM).pack(side=tk.LEFT, padx=(8, 0))

    def _on_handles(self, start: float, end: float):
        self.range_var.set(f"{format_time(start)} ~ {format_time(end)}")

    def retheme(self):
        super().retheme()
        self._range_caption.configure(foreground=T.FG_DIM)
        self._range_label.configure(foreground=T.ACCENT)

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
        start, end = self.spectrum.get_handle_positions()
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
