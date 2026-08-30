from pathlib import Path

from ..base_tab import BaseTab
from ..convert import SUPPORTED_FORMATS, convert_file
from ..decrypt import decrypt_file
from ..paths import resolve


class NcmTab(BaseTab):
    TAB_NAME = "NCM 解码"
    FILE_EXTENSIONS = {".ncm"}
    FILE_DIALOG_TITLE = "选择 NCM 文件"
    FILE_DIALOG_TYPES = [("NCM files", "*.ncm"), ("All files", "*.*")]

    def _build_settings(self):
        import tkinter as tk
        from tkinter import ttk

        row = ttk.Frame(self.settings_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="输出格式:").pack(side=tk.LEFT, padx=(0, 6))
        self.fmt_var = tk.StringVar(value="mp3")
        ttk.Combobox(row, textvariable=self.fmt_var, values=SUPPORTED_FORMATS,
                     state="readonly", width=10).pack(side=tk.LEFT)
        ttk.Label(row, text="比特率:").pack(side=tk.LEFT, padx=(16, 6))
        self.br_var = tk.StringVar(value="320k")
        ttk.Combobox(row, textvariable=self.br_var,
                     values=["64k", "128k", "192k", "256k", "320k"],
                     state="readonly", width=8).pack(side=tk.LEFT)

    def _validate(self):
        if not resolve("ncmdump"):
            self.log("[错误] 未找到 ncmdump，请将其放到程序同目录。")
            return False
        return True

    def _process_files(self, files: list[Path]):
        ncm_bin = resolve("ncmdump")
        ffm_bin = resolve("ffmpeg")
        fmt = self.fmt_var.get()
        br = self.br_var.get()
        total = len(files)

        for i, f in enumerate(files, 1):
            if self._stop_event.is_set():
                self.log(f"[停止] 剩余 {total - i + 1} 个文件。")
                break
            self.log(f"[{i}/{total}] {f.name}")
            self.update_status(f.name, "解密中...")

            dec = decrypt_file(f, None, ncm_bin)
            if not dec.success:
                self.log(f"  [失败] 解密: {dec.message}")
                self.update_status(f.name, f"失败: {dec.message}")
                continue
            self.log(f"  [成功] 解密 {dec.message}")
            self.update_status(f.name, "转换中...")

            if ffm_bin:
                conv = convert_file(dec.output, fmt, None, ffm_bin, br)
                if conv.success:
                    self.log(f"  [成功] 转换 {conv.message}")
                    self.update_status(f.name, f"完成 -> {conv.output.name}")
                else:
                    self.log(f"  [失败] 转换: {conv.message}")
                    self.update_status(f.name, f"转换失败")
            else:
                self.update_status(f.name, f"完成 -> {dec.output.name}")

        self._finish()
