from pathlib import Path

from ..base_tab import BaseTab
from ..decrypt import decrypt_file
from ..paths import resolve


class NcmTab(BaseTab):
    TAB_NAME = "NCM 解码"
    ICON = "\U0001F513"
    HAS_SPECTRUM = True
    FILE_EXTENSIONS = {".ncm"}
    FILE_DIALOG_TITLE = "选择 NCM 文件"
    FILE_DIALOG_TYPES = [("NCM files", "*.ncm"), ("All files", "*.*")]

    def _build_settings(self):
        import tkinter as tk
        from tkinter import ttk

        ttk.Label(
            self.settings_frame,
            text="解码为原始音质（flac / mp3）。如需转换格式，请使用「格式转换」。",
            foreground="gray",
        ).pack(side=tk.LEFT)

    def _validate(self):
        if not resolve("ncmdump"):
            self.log("[错误] 未找到 ncmdump，请将其放到程序同目录。")
            return False
        return True

    def _process_files(self, files: list[Path]):
        ncm_bin = resolve("ncmdump")
        total = len(files)

        for i, f in enumerate(files, 1):
            if self._stop_event.is_set():
                self.log(f"[停止] 剩余 {total - i + 1} 个文件。")
                break
            self.log(f"[{i}/{total}] {f.name}")
            self.update_status(f.name, "解码中...")

            dec = decrypt_file(f, None, ncm_bin)
            if not dec.success:
                self.log(f"  [失败] 解码: {dec.message}")
                self.update_status(f.name, f"失败: {dec.message}")
                self.step_progress()
                continue
            self.log(f"  [成功] {dec.message}")
            self.update_status(f.name, f"完成 -> {dec.output.name}")
            self.step_progress()

        self._finish()
