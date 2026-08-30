"""Base tab with shared UI: file list, log, progress, start/stop, drag-drop."""

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from . import theme as T

try:
    from tkinterdnd2 import DND_FILES
    _DND = True
except ImportError:
    _DND = False


class BaseTab(ttk.Frame):
    """Shared base for all toolbox tabs.

    Subclasses must implement:
        _process_files(self, files: list[Path]) -> None
            Run in worker thread. Use self.log() / self.update_status() / self.step_progress().
    """

    TAB_NAME = "Tab"
    FILE_EXTENSIONS: set[str] = set()
    FILE_DIALOG_TITLE = "选择文件"
    FILE_DIALOG_TYPES = [("All files", "*.*")]

    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.files: list[Path] = []
        self._stop_event = threading.Event()
        self._msg_queue: list[str] = []
        self._worker: threading.Thread | None = None

        self._build_ui()
        self.after(100, self._poll_messages)

    # ── UI ──────────────────────────────────────────────

    def _build_ui(self):
        # Drop zone（更大、带色调）
        self.drop_frame = tk.Frame(
            self, bg=T.DROP_BG,
            highlightbackground=T.DROP_BORDER, highlightthickness=1,
        )
        self.drop_frame.pack(fill=tk.X, pady=(0, 10))
        exts = ", ".join(self.FILE_EXTENSIONS) or "所有文件"
        tk.Label(self.drop_frame, text="\U0001F4C2", bg=T.DROP_BG, fg=T.ACCENT,
                 font=(T.FONT, 26)).pack(pady=(22, 0))
        tk.Label(self.drop_frame, text="拖拽文件到此处", bg=T.DROP_BG, fg=T.FG,
                 font=(T.FONT, 12)).pack(pady=(4, 0))
        tk.Label(self.drop_frame, text=f"支持: {exts}", bg=T.DROP_BG, fg=T.FG_DIM,
                 font=(T.FONT, 9)).pack(pady=(2, 22))

        # Button row
        btn_row = ttk.Frame(self)
        btn_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(btn_row, text="添加文件", command=self._add_files).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="添加文件夹", command=self._add_folder).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="移除选中", command=self._remove_selected).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="清空列表", command=self._clear_list).pack(side=tk.LEFT)

        # File list
        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        columns = ("name", "status")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=6)
        self.tree.heading("name", text="文件名")
        self.tree.heading("status", text="状态")
        self.tree.column("name", width=380, minwidth=150)
        self.tree.column("status", width=280, minwidth=100)
        sb = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        # Settings area (subclass overrides _build_settings)
        self.settings_frame = ttk.LabelFrame(self, text="设置", padding=8)
        self.settings_frame.pack(fill=tk.X, pady=(0, 8))
        self._build_settings()

        # Controls
        ctrl = ttk.Frame(self)
        ctrl.pack(fill=tk.X, pady=(0, 8))
        self.start_btn = ttk.Button(ctrl, text="开始处理", style="Accent.TButton", command=self._on_start)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.stop_btn = ttk.Button(ctrl, text="停止", command=self._on_stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 12))
        # 进度条：determinate，空闲时为空，处理中按文件推进
        self.progress = ttk.Progressbar(ctrl, mode="determinate", value=0, maximum=100, length=200)
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Log
        log_frame = ttk.LabelFrame(self, text="日志", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(
            log_frame, height=6, state=tk.DISABLED, font=("Consolas", 9),
            bg="#26262c", fg=T.FG, insertbackground=T.FG,
            relief=tk.FLAT, padx=6, pady=4,
        )
        log_sb = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_sb.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_sb.pack(side=tk.RIGHT, fill=tk.Y)

        # DnD
        if _DND:
            self.drop_frame.drop_target_register(DND_FILES)
            self.drop_frame.dnd_bind("<<Drop>>", self._on_drop)

    def _build_settings(self):
        """Override in subclass to add tab-specific settings."""
        ttk.Label(self.settings_frame, text="（无额外设置）", foreground=T.FG_DIM).pack(side=tk.LEFT)

    # ── File management ─────────────────────────────────

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title=self.FILE_DIALOG_TITLE,
            filetypes=self.FILE_DIALOG_TYPES,
        )
        for p in paths:
            self.add_file(Path(p))

    def _add_folder(self):
        d = filedialog.askdirectory(title="选择文件夹")
        if d:
            self.add_folder(Path(d))

    def _remove_selected(self):
        for iid in self.tree.selection():
            name = self.tree.item(iid)["values"][0]
            self.files = [f for f in self.files if f.name != name]
            self.tree.delete(iid)

    def _clear_list(self):
        self.files.clear()
        for iid in self.tree.get_children():
            self.tree.delete(iid)

    def add_file(self, p: Path):
        if p not in self.files:
            self.files.append(p)
            self.tree.insert("", tk.END, values=(p.name, "等待中"))

    def add_folder(self, d: Path):
        exts = self.FILE_EXTENSIONS or None
        count = 0
        for f in sorted(d.rglob("*")):
            if f.is_file() and (exts is None or f.suffix.lower() in exts):
                if f not in self.files:
                    self.files.append(f)
                    self.tree.insert("", tk.END, values=(f.name, "等待中"))
                    count += 1
        if count:
            self.log(f"添加了 {count} 个文件。")

    def _parse_dnd_paths(self, raw: str) -> list[str]:
        raw = raw.strip()
        if raw.startswith("{") and raw.endswith("}"):
            raw = raw[1:-1]
        return [p.strip("{} ") for p in raw.split("} {")]

    def _on_drop(self, event):
        for raw in self._parse_dnd_paths(event.data):
            p = Path(raw)
            if p.is_dir():
                self.add_folder(p)
            elif p.is_file():
                ext = p.suffix.lower()
                if not self.FILE_EXTENSIONS or ext in self.FILE_EXTENSIONS:
                    self.add_file(p)

    # ── Processing ──────────────────────────────────────

    def _on_start(self):
        if not self.files:
            return
        if not self._validate():
            return
        self._stop_event.clear()
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        # 重置进度条
        self.progress.configure(maximum=len(self.files), value=0)
        self._worker = threading.Thread(target=self._process_files, args=(self.files[:],), daemon=True)
        self._worker.start()

    def _validate(self) -> bool:
        """Override to add pre-start validation. Return False to block."""
        return True

    def _on_stop(self):
        self._stop_event.set()
        self.log("[用户] 正在停止...")

    def _process_files(self, files: list[Path]):
        """Override in subclass. Runs in worker thread."""
        raise NotImplementedError

    def step_progress(self):
        """每处理完一个文件调用一次，推进进度条。"""
        def _do():
            self.progress.configure(value=self.progress["value"] + 1)
        self.after(0, _do)

    def _finish(self):
        def _do():
            self.progress.configure(value=self.progress["maximum"])
            self.start_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.DISABLED)
            self.log("── 处理完成 ──")
        self.after(0, _do)

    # ── Logging & status ────────────────────────────────

    def log(self, msg: str):
        self._msg_queue.append(msg)

    def _poll_messages(self):
        while self._msg_queue:
            msg = self._msg_queue.pop(0)
            self.log_text.configure(state=tk.NORMAL)
            self.log_text.insert(tk.END, msg + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)
        self.after(100, self._poll_messages)

    def update_status(self, filename: str, status: str):
        def _do():
            for iid in self.tree.get_children():
                if self.tree.item(iid)["values"][0] == filename:
                    vals = list(self.tree.item(iid)["values"])
                    vals[1] = status
                    self.tree.item(iid, values=vals)
                    break
        self.after(0, _do)
