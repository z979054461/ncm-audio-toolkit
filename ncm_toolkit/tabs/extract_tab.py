from pathlib import Path

from ..base_tab import BaseTab
from ..extract import extract_audio
from ..paths import resolve


class ExtractTab(BaseTab):
    TAB_NAME = "视频提取音频"
    ICON = "\U0001F3AC"
    HAS_SPECTRUM = True
    FILE_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"}
    FILE_DIALOG_TITLE = "选择视频文件"
    FILE_DIALOG_TYPES = [("Video files", "*.mp4 *.mkv *.avi *.mov *.wmv *.flv *.webm"), ("All files", "*.*")]

    def _build_settings(self):
        import tkinter as tk
        from tkinter import ttk

        row = ttk.Frame(self.settings_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="输出格式:").pack(side=tk.LEFT, padx=(0, 6))
        self.fmt_var = tk.StringVar(value="mp3")
        ttk.Combobox(row, textvariable=self.fmt_var,
                     values=["mp3", "flac", "wav", "aac", "m4a"],
                     state="readonly", width=10).pack(side=tk.LEFT)
        ttk.Label(row, text="比特率:").pack(side=tk.LEFT, padx=(16, 6))
        self.br_var = tk.StringVar(value="320k")
        ttk.Combobox(row, textvariable=self.br_var,
                     values=["128k", "192k", "256k", "320k"],
                     state="readonly", width=8).pack(side=tk.LEFT)

    def _validate(self):
        if not resolve("ffmpeg"):
            self.log("[错误] 未找到 ffmpeg，请将其放到程序同目录。")
            return False
        return True

    def _process_files(self, files: list[Path]):
        ffm_bin = resolve("ffmpeg")
        fmt = self.fmt_var.get()
        br = self.br_var.get()
        total = len(files)

        for i, f in enumerate(files, 1):
            if self._stop_event.is_set():
                self.log(f"[停止] 剩余 {total - i + 1} 个文件。")
                break
            self.log(f"[{i}/{total}] {f.name}")
            self.update_status(f.name, "提取中...")

            def on_progress(fraction, _tab=self):
                _tab.set_file_progress(fraction)

            res = extract_audio(f, None, ffm_bin, fmt, br, progress_cb=on_progress)
            if res.success:
                self.log(f"  [成功] {res.message}")
                self.update_status(f.name, f"完成 -> {res.output.name}")
            else:
                self.log(f"  [失败] {res.message}")
                self.update_status(f.name, f"失败: {res.message}")
            self.step_progress()

        self._finish()
