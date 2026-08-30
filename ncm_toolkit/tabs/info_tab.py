import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from ..base_tab import BaseTab
from ..tags import read_audio_info, write_tags


class InfoTab(BaseTab):
    TAB_NAME = "标签编辑"
    ICON = "\u270F"
    START_BUTTON_TEXT = "批量保存标签"
    FILE_EXTENSIONS = {".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma", ".opus"}
    FILE_DIALOG_TITLE = "选择音频文件"
    FILE_DIALOG_TYPES = [("Audio files", "*.mp3 *.flac *.wav *.aac *.ogg *.m4a *.wma *.opus"), ("All files", "*.*")]

    def _build_settings(self):
        self.settings_frame.configure(text="标签编辑")

        row1 = ttk.Frame(self.settings_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="标题:").pack(side=tk.LEFT, padx=(0, 4))
        self.title_var = tk.StringVar()
        ttk.Entry(row1, textvariable=self.title_var, width=30).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(row1, text="艺术家:").pack(side=tk.LEFT, padx=(0, 4))
        self.artist_var = tk.StringVar()
        ttk.Entry(row1, textvariable=self.artist_var, width=30).pack(side=tk.LEFT)

        row2 = ttk.Frame(self.settings_frame)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="专辑:").pack(side=tk.LEFT, padx=(0, 4))
        self.album_var = tk.StringVar()
        ttk.Entry(row2, textvariable=self.album_var, width=30).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Button(row2, text="保存修改", command=self._save_tags).pack(side=tk.LEFT)

    def _on_tree_select(self, _event=None):
        super()._on_tree_select(_event)
        f = self._selected_file()
        if f:
            self._load_tag_fields(f)

    def _on_files_changed(self):
        if not self.files:
            self.title_var.set("")
            self.artist_var.set("")
            self.album_var.set("")

    def _load_tag_fields(self, f: Path):
        info = read_audio_info(f)
        if info:
            self.title_var.set(info.title)
            self.artist_var.set(info.artist)
            self.album_var.set(info.album)
        else:
            self.title_var.set("")
            self.artist_var.set("")
            self.album_var.set("")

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
                else:
                    self.log(f"[失败] 保存标签失败: {f.name}")
                break

    def _on_start(self):
        if not self.files:
            return
        title = self.title_var.get()
        artist = self.artist_var.get()
        album = self.album_var.get()
        if not title and not artist and not album:
            for f in self.files:
                self.update_status(f.name, "请填写标签信息")
            return

        self.log(f"批量修改标签: {len(self.files)} 个文件")
        ok_count = 0
        for f in self.files:
            ok = write_tags(f, title, artist, album)
            if ok:
                self.update_status(f.name, "标签已更新")
                ok_count += 1
            else:
                self.update_status(f.name, "标签修改失败")
                self.log(f"  [失败] {f.name}")
        self.log(f"  成功 {ok_count}/{len(self.files)} 个文件")
