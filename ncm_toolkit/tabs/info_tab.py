import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..base_tab import BaseTab
from ..tags import read_audio_info, write_tags


class InfoTab(BaseTab):
    TAB_NAME = "音频信息"
    ICON = "\u2139"
    FILE_EXTENSIONS = {".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma", ".opus"}
    FILE_DIALOG_TITLE = "选择音频文件"
    FILE_DIALOG_TYPES = [("Audio files", "*.mp3 *.flac *.wav *.aac *.ogg *.m4a *.wma *.opus"), ("All files", "*.*")]

    def _build_settings(self):
        # Replace default settings with tag display/edit
        self.settings_frame.pack_forget()  # hide default

        info_frame = ttk.LabelFrame(self, text="音频信息", padding=8)
        info_frame.pack(fill=tk.X, pady=(0, 6))

        # Info display
        self.info_text = tk.Text(
            info_frame, height=6, state=tk.DISABLED, font=("Consolas", 9),
            bg="#2d2d2d", fg="#e6e6e6", insertbackground="#e6e6e6",
            relief=tk.FLAT, padx=6, pady=4,
        )
        self.info_text.pack(fill=tk.X, pady=(0, 8))

        # Edit fields
        edit_frame = ttk.Frame(info_frame)
        edit_frame.pack(fill=tk.X)
        row1 = ttk.Frame(edit_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="标题:").pack(side=tk.LEFT, padx=(0, 4))
        self.title_var = tk.StringVar()
        ttk.Entry(row1, textvariable=self.title_var, width=30).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(row1, text="艺术家:").pack(side=tk.LEFT, padx=(0, 4))
        self.artist_var = tk.StringVar()
        ttk.Entry(row1, textvariable=self.artist_var, width=30).pack(side=tk.LEFT)

        row2 = ttk.Frame(edit_frame)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="专辑:").pack(side=tk.LEFT, padx=(0, 4))
        self.album_var = tk.StringVar()
        ttk.Entry(row2, textvariable=self.album_var, width=30).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Button(row2, text="保存修改", command=self._save_tags).pack(side=tk.LEFT)

        # Bind tree selection to show info
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _on_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        name = self.tree.item(sel[0])["values"][0]
        for f in self.files:
            if f.name == name:
                self._show_info(f)
                break

    def _show_info(self, f: Path):
        info = read_audio_info(f)
        self.info_text.configure(state=tk.NORMAL)
        self.info_text.delete("1.0", tk.END)
        if info is None:
            self.info_text.insert(tk.END, "无法读取文件信息。")
        else:
            duration_str = f"{int(info.duration // 60)}:{int(info.duration % 60):02d}"
            lines = [
                f"文件: {info.path.name}",
                f"格式: {info.format.upper()}  |  时长: {duration_str}  |  比特率: {info.bitrate}kbps",
                f"标题: {info.title or '(无)'}",
                f"艺术家: {info.artist or '(无)'}",
                f"专辑: {info.album or '(无)'}",
                f"封面: {'有' if info.has_cover else '无'}",
            ]
            self.info_text.insert(tk.END, "\n".join(lines))

            # Fill edit fields
            self.title_var.set(info.title)
            self.artist_var.set(info.artist)
            self.album_var.set(info.album)
        self.info_text.configure(state=tk.DISABLED)

    def _save_tags(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选择一个文件。")
            return
        name = self.tree.item(sel[0])["values"][0]
        for f in self.files:
            if f.name == name:
                ok = write_tags(f, self.title_var.get(), self.artist_var.get(), self.album_var.get())
                if ok:
                    self.log(f"[成功] 已保存标签: {f.name}")
                    self.update_status(f.name, "标签已更新")
                    self._show_info(f)
                else:
                    self.log(f"[失败] 保存标签失败: {f.name}")
                break

    def _on_start(self):
        # Info tab doesn't batch-process, just show info for all files
        if not self.files:
            return
        for f in self.files:
            info = read_audio_info(f)
            if info:
                duration_str = f"{int(info.duration // 60)}:{int(info.duration % 60):02d}"
                self.log(f"{f.name}: {info.format.upper()}, {duration_str}, {info.bitrate}kbps")
                self.update_status(f.name, f"{info.format.upper()} | {duration_str}")
            else:
                self.update_status(f.name, "无法读取")
