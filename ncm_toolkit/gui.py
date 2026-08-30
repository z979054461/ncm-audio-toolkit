import os
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    _DND_AVAILABLE = True
except ImportError:
    _DND_AVAILABLE = False

from .convert import SUPPORTED_FORMATS, convert_file
from .decrypt import decrypt_directory, decrypt_file, find_executable


class App:
    def __init__(self):
        if _DND_AVAILABLE:
            self.root = TkinterDnD.Tk()
        else:
            self.root = tk.Tk()
        self.root.title("NCM Audio Toolkit")
        self.root.geometry("750x700")
        self.root.minsize(600, 500)

        self.files: list[Path] = []
        self._stop_event = threading.Event()
        self._msg_queue: list[str] = []
        self._worker: threading.Thread | None = None

        self._build_ui()
        self._check_tools()
        self.root.after(100, self._poll_messages)

    # ── UI ──────────────────────────────────────────────

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        # Title
        ttk.Label(main, text="NCM Audio Toolkit", font=("Segoe UI", 16, "bold")).pack(pady=(0, 8))

        # Drop zone
        self.drop_frame = ttk.Frame(main, relief="groove", borderwidth=2)
        self.drop_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(self.drop_frame, text="拖拽 NCM 文件或文件夹到此处", font=("Segoe UI", 11),
                  foreground="gray").pack(padx=20, pady=18)

        # Button row
        btn_row = ttk.Frame(main)
        btn_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(btn_row, text="添加文件", command=self._add_files).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="添加文件夹", command=self._add_folder).pack(side=tk.LEFT)

        # File list
        list_frame = ttk.Frame(main)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        columns = ("name", "format", "status")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=8)
        self.tree.heading("name", text="文件名")
        self.tree.heading("format", text="格式")
        self.tree.heading("status", text="状态")
        self.tree.column("name", width=350, minwidth=150)
        self.tree.column("format", width=80, minwidth=60, anchor=tk.CENTER)
        self.tree.column("status", width=250, minwidth=100)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Settings
        settings = ttk.LabelFrame(main, text="设置", padding=8)
        settings.pack(fill=tk.X, pady=(0, 8))
        row0 = ttk.Frame(settings)
        row0.pack(fill=tk.X, pady=2)
        ttk.Label(row0, text="输出格式:").pack(side=tk.LEFT, padx=(0, 6))
        self.fmt_var = tk.StringVar(value="mp3")
        fmt_cb = ttk.Combobox(row0, textvariable=self.fmt_var, values=SUPPORTED_FORMATS,
                              state="readonly", width=10)
        fmt_cb.pack(side=tk.LEFT)
        ttk.Label(row0, text="比特率:").pack(side=tk.LEFT, padx=(16, 6))
        self.br_var = tk.StringVar(value="320k")
        br_cb = ttk.Combobox(row0, textvariable=self.br_var,
                             values=["64k", "128k", "192k", "256k", "320k"],
                             state="readonly", width=8)
        br_cb.pack(side=tk.LEFT)

        row1 = ttk.Frame(settings)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="输出目录:").pack(side=tk.LEFT, padx=(0, 6))
        self.out_var = tk.StringVar(value="(同原文件)")
        ttk.Entry(row1, textvariable=self.out_var, state="readonly", width=38).pack(side=tk.LEFT)
        ttk.Button(row1, text="浏览...", command=self._pick_output).pack(side=tk.LEFT, padx=(6, 0))
        self.out_path: Path | None = None

        # Controls
        ctrl = ttk.Frame(main)
        ctrl.pack(fill=tk.X, pady=(0, 6))
        self.start_btn = ttk.Button(ctrl, text="开始处理", command=self._on_start)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_btn = ttk.Button(ctrl, text="停止", command=self._on_stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 16))
        self.progress = ttk.Progressbar(ctrl, mode="indeterminate", length=200)
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Log
        log_frame = ttk.LabelFrame(main, text="日志", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(log_frame, height=8, state=tk.DISABLED, font=("Consolas", 9))
        log_sb = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_sb.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_sb.pack(side=tk.RIGHT, fill=tk.Y)

        # DnD bindings
        if _DND_AVAILABLE:
            self.drop_frame.drop_target_register(DND_FILES)
            self.drop_frame.dnd_bind("<<Drop>>", self._on_drop)
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<Drop>>", self._on_drop)
        else:
            self._log("提示: tkinterdnd2 未安装，拖拽不可用，请使用按钮添加文件。")

    def _check_tools(self):
        ncm = find_executable("ncmdump")
        ffm = find_executable("ffmpeg")
        if not ncm:
            self._log("[警告] 未找到 ncmdump，请安装或点击设置指定路径。")
        else:
            self._log(f"ncmdump: {ncm}")
        if not ffm:
            self._log("[警告] 未找到 ffmpeg，请安装或点击设置指定路径。")
        else:
            self._log(f"ffmpeg: {ffm}")

    # ── Helpers ─────────────────────────────────────────

    def _log(self, msg: str):
        self._msg_queue.append(msg)

    def _poll_messages(self):
        while self._msg_queue:
            msg = self._msg_queue.pop(0)
            self.log_text.configure(state=tk.NORMAL)
            self.log_text.insert(tk.END, msg + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)
        self.root.after(100, self._poll_messages)

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title="选择 NCM 文件",
            filetypes=[("NCM files", "*.ncm"), ("All files", "*.*")],
        )
        for p in paths:
            self._add_file(Path(p))

    def _add_folder(self):
        d = filedialog.askdirectory(title="选择文件夹")
        if d:
            self._add_folder_files(Path(d))

    def _pick_output(self):
        d = filedialog.askdirectory(title="选择输出目录")
        if d:
            self.out_path = Path(d)
            self.out_var.set(str(d))

    def _add_file(self, p: Path):
        if p.suffix.lower() == ".ncm" and p not in self.files:
            self.files.append(p)
            self.tree.insert("", tk.END, values=(p.name, "ncm", "等待中"))

    def _add_folder_files(self, d: Path):
        count = 0
        for f in sorted(d.rglob("*.ncm")):
            if f not in self.files:
                self.files.append(f)
                self.tree.insert("", tk.END, values=(f.name, "ncm", "等待中"))
                count += 1
        if count:
            self._log(f"从 {d.name} 添加了 {count} 个 NCM 文件。")

    def _parse_dnd_paths(self, raw: str) -> list[str]:
        raw = raw.strip()
        if raw.startswith("{") and raw.endswith("}"):
            raw = raw[1:-1]
        parts = raw.split("} {")
        return [p.strip("{} ") for p in parts]

    def _on_drop(self, event):
        for raw in self._parse_dnd_paths(event.data):
            p = Path(raw)
            if p.is_dir():
                self._add_folder_files(p)
            elif p.is_file():
                self._add_file(p)

    # ── Processing ──────────────────────────────────────

    def _on_start(self):
        if not self.files:
            messagebox.showinfo("提示", "请先添加 NCM 文件。")
            return
        ncm_bin = find_executable("ncmdump")
        ffm_bin = find_executable("ffmpeg")
        if not ncm_bin:
            messagebox.showerror("错误", "未找到 ncmdump。\n请安装 ncmdump 并确保其在 PATH 中。")
            return
        if not ffm_bin:
            messagebox.showerror("错误", "未找到 ffmpeg。\n请安装 ffmpeg 并确保其在 PATH 中。")
            return
        self._stop_event.clear()
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        self.progress.start(10)
        self._worker = threading.Thread(
            target=self._worker_run,
            args=(self.files[:], ncm_bin, ffm_bin),
            daemon=True,
        )
        self._worker.start()

    def _on_stop(self):
        self._stop_event.set()
        self._log("[用户] 正在停止...")

    def _worker_run(self, files: list[Path], ncm_bin: Path, ffm_bin: Path):
        target_fmt = self.fmt_var.get()
        bitrate = self.br_var.get()
        out_dir = self.out_path
        total = len(files)

        for i, f in enumerate(files, 1):
            if self._stop_event.is_set():
                self._log(f"[停止] 剩余 {total - i + 1} 个文件未处理。")
                break
            self._log(f"[{i}/{total}] 处理: {f.name}")
            self._update_status(f, "解密中...")

            dec = decrypt_file(f, out_dir, ncm_bin)
            if not dec.success:
                self._log(f"  [失败] 解密: {dec.message}")
                self._update_status(f, f"解密失败: {dec.message}")
                continue
            self._log(f"  [成功] 解密 {dec.message}")
            self._update_status(f, "转换中...")

            conv = convert_file(dec.output, target_fmt, out_dir, ffm_bin, bitrate)
            if not conv.success:
                self._log(f"  [失败] 转换: {conv.message}")
                self._update_status(f, f"转换失败: {conv.message}")
            else:
                self._log(f"  [成功] 转换 {conv.message}")
                self._update_status(f, f"完成 -> {conv.output.name}")

        self._finish()

    def _update_status(self, f: Path, status: str):
        def _do():
            for iid in self.tree.get_children():
                if self.tree.item(iid)["values"][0] == f.name:
                    vals = list(self.tree.item(iid)["values"])
                    vals[2] = status
                    self.tree.item(iid, values=vals)
                    break
        self.root.after(0, _do)

    def _finish(self):
        def _do():
            self.progress.stop()
            self.start_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.DISABLED)
            self._log("── 处理完成 ──")
        self.root.after(0, _do)


def main():
    app = App()
    app.root.mainloop()


if __name__ == "__main__":
    main()
