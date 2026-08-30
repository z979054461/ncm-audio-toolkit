from pathlib import Path

from ..base_tab import BaseTab
from ..merge import merge_audio
from ..paths import resolve


class MergeTab(BaseTab):
    TAB_NAME = "音频合并"
    ICON = "\U0001F517"
    HAS_SPECTRUM = True
    FILE_EXTENSIONS = {".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma", ".opus"}
    FILE_DIALOG_TITLE = "选择要合并的音频文件"
    FILE_DIALOG_TYPES = [("Audio files", "*.mp3 *.flac *.wav *.aac *.ogg *.m4a *.wma *.opus"), ("All files", "*.*")]

    def _build_settings(self):
        import tkinter as tk
        from tkinter import ttk

        row = ttk.Frame(self.settings_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="输出文件名:").pack(side=tk.LEFT, padx=(0, 4))
        self.name_var = tk.StringVar(value="merged")
        ttk.Entry(row, textvariable=self.name_var, width=20).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(row, text="输出格式:").pack(side=tk.LEFT, padx=(0, 4))
        self.fmt_var = tk.StringVar(value="mp3")
        ttk.Combobox(row, textvariable=self.fmt_var,
                     values=["mp3", "flac", "wav"],
                     state="readonly", width=8).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(row, text="比特率:").pack(side=tk.LEFT, padx=(0, 4))
        self.br_var = tk.StringVar(value="320k")
        ttk.Combobox(row, textvariable=self.br_var,
                     values=["128k", "192k", "256k", "320k"],
                     state="readonly", width=8).pack(side=tk.LEFT)

    def _validate(self):
        if not resolve("ffmpeg"):
            self.log("[错误] 未找到 ffmpeg，请将其放到程序同目录。")
            return False
        if len(self.files) < 2:
            self.log("[提示] 至少需要 2 个文件才能合并。")
            return False
        return True

    def _get_target_files(self) -> list[Path]:
        return self.files[:]

    def _process_files(self, files: list[Path]):
        ffm_bin = resolve("ffmpeg")
        out_name = self.name_var.get() or "merged"
        fmt = self.fmt_var.get()

        self.log(f"合并 {len(files)} 个文件 -> {out_name}.{fmt}")
        for f in files:
            self.update_status(f.name, "合并中...")

        res = merge_audio(files, None, ffm_bin, out_name, fmt, self.br_var.get())
        if res.success:
            self.log(f"  [成功] {res.message}")
            for f in files:
                self.update_status(f.name, f"完成 -> {res.output.name}")
        else:
            self.log(f"  [失败] {res.message}")
            for f in files:
                self.update_status(f.name, f"失败: {res.message}")
        self.step_progress()

        self._finish()
