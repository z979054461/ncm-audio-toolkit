from pathlib import Path

from ..base_tab import BaseTab
from ..paths import resolve
from ..trim import trim_audio


class TrimTab(BaseTab):
    TAB_NAME = "音频裁剪"
    ICON = "\u2702"
    FILE_EXTENSIONS = {".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma", ".opus"}
    FILE_DIALOG_TITLE = "选择音频文件"
    FILE_DIALOG_TYPES = [("Audio files", "*.mp3 *.flac *.wav *.aac *.ogg *.m4a *.wma *.opus"), ("All files", "*.*")]

    def _build_settings(self):
        import tkinter as tk
        from tkinter import ttk

        row = ttk.Frame(self.settings_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="开始时间:").pack(side=tk.LEFT, padx=(0, 4))
        self.start_var = tk.StringVar(value="00:00:00")
        ttk.Entry(row, textvariable=self.start_var, width=10).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(row, text="结束时间:").pack(side=tk.LEFT, padx=(0, 4))
        self.end_var = tk.StringVar(value="00:01:00")
        ttk.Entry(row, textvariable=self.end_var, width=10).pack(side=tk.LEFT)

    def _validate(self):
        if not resolve("ffmpeg"):
            self.log("[错误] 未找到 ffmpeg，请将其放到程序同目录。")
            return False
        if len(self.files) != 1:
            self.log("[提示] 裁剪模式一次只处理一个文件，将只处理第一个。")
        return True

    def _process_files(self, files: list[Path]):
        ffm_bin = resolve("ffmpeg")
        start = self.start_var.get()
        end = self.end_var.get()
        f = files[0]

        self.log(f"裁剪: {f.name}  [{start} -> {end}]")
        self.update_status(f.name, "裁剪中...")

        res = trim_audio(f, start, end, None, ffm_bin)
        if res.success:
            self.log(f"  [成功] {res.message}")
            self.update_status(f.name, f"完成 -> {res.output.name}")
        else:
            self.log(f"  [失败] {res.message}")
            self.update_status(f.name, f"失败: {res.message}")
        self.step_progress()

        self._finish()
