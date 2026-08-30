"""Base tab with shared UI: file list, log, progress, start/stop, drag-drop, waveform preview."""

import os
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import theme as T
from .paths import resolve

try:
    from tkinterdnd2 import DND_FILES
    _DND = True
except ImportError:
    _DND = False

try:
    from .player import AudioPlayer, PlayerState, format_time
    from .waveform_canvas import WaveformCanvas
    from .tags import read_audio_info
    _HAS_PLAYER = True
except ImportError:
    _HAS_PLAYER = False


_STATUS_EMOJI = {
    "等待中": "\u23f3",
    "完成": "\u2705",
    "失败": "\u274c",
}


class BaseTab(ttk.Frame):
    """Shared base for all toolbox tabs.

    Subclasses must implement:
        _process_files(self, files: list[Path]) -> None
            Run in worker thread. Use self.log() / self.update_status() / self.step_progress().

    Class attributes to customize:
        HAS_PREVIEW: bool — show waveform canvas + playback controls
    """

    TAB_NAME = "Tab"
    FILE_EXTENSIONS: set[str] = set()
    FILE_DIALOG_TITLE = "选择文件"
    FILE_DIALOG_TYPES = [("All files", "*.*")]
    HINT_TEMPLATE = "已导入 {n} 个文件，点击「开始处理」"
    START_BUTTON_TEXT = "开始处理"
    HAS_PREVIEW = False

    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.files: list[Path] = []
        self._stop_event = threading.Event()
        self._msg_queue: list[str] = []
        self._worker: threading.Thread | None = None
        self._player: AudioPlayer | None = None
        self._loaded_path: Path | None = None
        self._on_playing_change = None  # callback(index, is_playing) set by App

        self._build_ui()
        self.after(100, self._poll_messages)
        self.bind("<Destroy>", self._on_tab_destroy)

    # ── UI ──────────────────────────────────────────────

    def _build_ui(self):
        # Button row
        btn_row = ttk.Frame(self)
        btn_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(btn_row, text="添加文件", command=self._add_files).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="添加文件夹", command=self._add_folder).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="移除选中", command=self._remove_selected).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="清空列表", command=self._clear_list).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="\u2191 上移", command=self._move_up).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btn_row, text="\u2193 下移", command=self._move_down).pack(side=tk.LEFT)

        # File list (also the drop target)
        self.list_frame = ttk.Frame(self)
        self.list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        columns = ("name", "info", "status")
        self.tree = ttk.Treeview(self.list_frame, columns=columns, show="headings", height=6)
        self.tree.heading("name", text="文件名")
        self.tree.heading("info", text="信息")
        self.tree.heading("status", text="状态")
        self.tree.column("name", width=180, minwidth=100)
        self.tree.column("info", width=260, minwidth=150)
        self.tree.column("status", width=120, minwidth=80)
        sb = ttk.Scrollbar(self.list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        # Selection highlight color
        style = ttk.Style(self)
        style.configure("Treeview", selectbackground="#4cc2ff", selectforeground="white",
                        fieldbackground=T.CONTENT_BG, background=T.CONTENT_BG,
                        foreground=T.FG, rowheight=24)
        style.map("Treeview",
                  background=[("selected", "#4cc2ff")],
                  foreground=[("selected", "white")])

        # Status tags for colored emoji
        self.tree.tag_configure("status_done", foreground=T.GREEN)
        self.tree.tag_configure("status_fail", foreground=T.RED)
        self.tree.tag_configure("drop_target", background=T.DROP_TARGET)

        # Right-click context menu
        self._ctx_menu = tk.Menu(self, tearoff=0)
        self._ctx_menu.add_command(label="打开所在目录", command=self._open_directory)
        self._ctx_menu.add_command(label="复制文件路径", command=self._copy_path)
        self.tree.bind("<Button-3>", self._on_right_click)

        # Placeholder shown when list is empty
        self.placeholder = tk.Label(
            self.list_frame, text="\U0001F4C2 拖拽文件到此处",
            bg=T.DROP_BG, fg=T.FG_DIM, font=(T.FONT, 11),
        )
        self.placeholder.place(relx=0.5, rely=0.45, anchor="center")

        # Processing hint
        self.hint_var = tk.StringVar(value="拖拽或添加文件后开始处理")
        self.hint_label = ttk.Label(self, textvariable=self.hint_var, foreground=T.FG_DIM)
        self.hint_label.pack(fill=tk.X, pady=(0, 4))

        # Waveform preview area (optional)
        if self.HAS_PREVIEW and _HAS_PLAYER:
            self._build_preview_area()

        # Settings area (subclass overrides _build_settings)
        self.settings_frame = ttk.LabelFrame(self, text="设置", padding=8)
        self.settings_frame.pack(fill=tk.X, pady=(0, 8))
        self._build_settings()

        # Controls
        ctrl = ttk.Frame(self)
        ctrl.pack(fill=tk.X, pady=(0, 8))
        self.start_btn = ttk.Button(ctrl, text=self.START_BUTTON_TEXT, style="Accent.TButton", command=self._on_start)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.stop_btn = ttk.Button(ctrl, text="停止", command=self._on_stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 12))
        self.progress = ttk.Progressbar(ctrl, mode="determinate", value=0, maximum=100, length=200)
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Log
        log_frame = ttk.LabelFrame(self, text="日志", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(
            log_frame, height=6, state=tk.DISABLED, font=("Consolas", 9),
            bg=T.LOG_BG, fg=T.FG, insertbackground=T.FG,
            relief=tk.FLAT, padx=6, pady=4,
        )
        log_sb = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_sb.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_sb.pack(side=tk.RIGHT, fill=tk.Y)

        # DnD on list area
        if _DND:
            for w in (self.list_frame, self.tree):
                w.drop_target_register(DND_FILES)
                w.dnd_bind("<<Drop>>", self._on_drop)

        # Drag-to-reorder within the tree
        self._drag_iid: str | None = None
        self._drag_target_iid: str | None = None
        self.tree.bind("<ButtonPress-1>", self._on_reorder_press, add="+")
        self.tree.bind("<B1-Motion>", self._on_reorder_drag, add="+")
        self.tree.bind("<ButtonRelease-1>", self._on_reorder_release, add="+")

        # Tree selection binding
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # Ctrl+A select all
        self.tree.bind("<Control-a>", self._select_all)

        # 双击播放
        self.tree.bind("<Double-1>", self._on_double_click)

    def _select_all(self, _event=None):
        children = self.tree.get_children()
        if children:
            self.tree.selection_set(children)
        return "break"

    def _build_preview_area(self):
        """Build waveform canvas + transport controls. Called before settings_frame."""
        self.preview_frame = ttk.LabelFrame(self, text="预览", padding=6)
        self.preview_frame.pack(fill=tk.X, pady=(0, 6))

        on_handles = self._on_handles if hasattr(self, '_on_handles') else None
        self.waveform = WaveformCanvas(
            self.preview_frame, height=120,
            on_seek=self._on_seek,
            on_handles=on_handles,
            show_handles=on_handles is not None,
        )
        self.waveform.pack(fill=tk.X, pady=(0, 4))

        self.transport_frame = ttk.Frame(self.preview_frame)
        self.transport_frame.pack(fill=tk.X)

        self.play_btn = tk.Button(
            self.transport_frame, text="\u25B6", font=(T.FONT, 11),
            bg=T.ACCENT, fg="white", activebackground=T.ACCENT_HOVER,
            activeforeground="white", relief=tk.FLAT, width=3,
            cursor="hand2", command=self._toggle_play,
        )
        self.play_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.time_var = tk.StringVar(value="--:--.-")
        self.time_label = ttk.Label(self.transport_frame, textvariable=self.time_var,
                                    foreground=T.FG, font=("Consolas", 10))
        self.time_label.pack(side=tk.LEFT)

    def _build_settings(self):
        """Override in subclass to add tab-specific settings."""
        ttk.Label(self.settings_frame, text="（无额外设置）", foreground=T.FG_DIM).pack(side=tk.LEFT)

    def retheme(self):
        """主题切换后重刷本页的颜色（tk 控件由 App 统一重映射，这里处理其余细节）。"""
        self.tree.tag_configure("status_done", foreground=T.GREEN)
        self.tree.tag_configure("status_fail", foreground=T.RED)
        self.tree.tag_configure("drop_target", background=T.DROP_TARGET)
        self.placeholder.configure(bg=T.DROP_BG, fg=T.FG_DIM)
        self.hint_label.configure(foreground=T.FG_DIM)
        self.log_text.configure(bg=T.LOG_BG, fg=T.FG, insertbackground=T.FG)
        if self.HAS_PREVIEW and _HAS_PLAYER:
            self.play_btn.configure(bg=T.ACCENT, activebackground=T.ACCENT_HOVER)
            self.time_label.configure(foreground=T.FG)
            self.waveform.retheme()

    # ── Preview / Player ────────────────────────────────

    def _ensure_player(self) -> AudioPlayer | None:
        if self._player is not None:
            return self._player
        ffm = resolve("ffmpeg")
        if not ffm:
            return None
        self._player = AudioPlayer(ffm)
        self._player.on_tick = self._on_tick
        self._player.on_state_change = self._on_player_state
        return self._player

    def _on_tree_select(self, _event=None):
        f = self._selected_file()
        if f and f != self._loaded_path:
            if self.HAS_PREVIEW and _HAS_PLAYER:
                player = self._ensure_player()
                # 播放/加载中不打断：全选、切换选中都不应终止当前播放
                if player and player.state in (PlayerState.PLAYING, PlayerState.LOADING):
                    return
                self._load_file(f)

    def _on_double_click(self, event):
        if not (self.HAS_PREVIEW and _HAS_PLAYER):
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        self.tree.selection_set(iid)
        f = self._selected_file()
        if not f:
            return
        if f == self._loaded_path:
            self._toggle_play()
        else:
            self._load_file(f, autoplay=True)

    def pause_playback(self):
        """其他标签页开始播放时由 App 调用，暂停本页的播放。"""
        if self._player and self._player.state == PlayerState.PLAYING:
            self._player.pause()

    def _selected_file(self) -> Path | None:
        sel = self.tree.selection()
        if not sel:
            return None
        name = self.tree.item(sel[0])["values"][0]
        for f in self.files:
            if f.name == name:
                return f
        return None

    def _load_file(self, path: Path, autoplay: bool = False):
        player = self._ensure_player()
        if not player:
            return
        self._loaded_path = path
        self.waveform.clear()
        self.time_var.set("加载中...")

        def on_ready(duration):
            self.after(0, lambda: self._on_loaded(player, duration, autoplay))

        def on_error(msg):
            self.after(0, lambda: self._on_load_error(msg))

        player.load(path, on_ready=on_ready, on_error=on_error)

    def _on_loaded(self, player: AudioPlayer, duration: float, autoplay: bool = False):
        if player.waveform is not None:
            self.waveform.set_waveform(player.waveform, duration)
        end = format_time(duration)
        self.time_var.set(f"00:00.0 / {end}")
        if autoplay:
            player.play()

    def _on_load_error(self, msg: str):
        self.waveform.clear()
        self.time_var.set("--:--.-")

    def _toggle_play(self):
        player = self._ensure_player()
        if not player:
            return
        if player.state == PlayerState.PLAYING:
            player.pause()
        elif player.state in (PlayerState.READY, PlayerState.PAUSED):
            player.play()
        elif player.state == PlayerState.IDLE and self._loaded_path:
            self._load_file(self._loaded_path)

    def _on_seek(self, position: float):
        player = self._ensure_player()
        if player and player.state != PlayerState.IDLE:
            player.seek(position)

    def _on_tick(self, position: float):
        bars = None
        if self._player and self._player.state == PlayerState.PLAYING:
            bars = self._player.live_spectrum()

        def _do():
            self.waveform.set_position(position)
            if bars is not None:
                self.waveform.set_live_bars(bars)
            dur = self._player.duration if self._player else 0
            self.time_var.set(f"{format_time(position)} / {format_time(dur)}")
        self.after(0, _do)

    def _on_player_state(self, state: PlayerState):
        def _do():
            if state == PlayerState.PLAYING:
                self.play_btn.configure(text="\u23F8")
            else:
                self.play_btn.configure(text="\u25B6")
                self.waveform.exit_live()
            if self._on_playing_change:
                self._on_playing_change(state == PlayerState.PLAYING)
        self.after(0, _do)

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
        self._refresh_list_ui()

    def _clear_list(self):
        self.files.clear()
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._refresh_list_ui()

    def _move_up(self):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        children = self.tree.get_children()
        idx = list(children).index(iid)
        if idx <= 0:
            return
        self.files[idx], self.files[idx - 1] = self.files[idx - 1], self.files[idx]
        self.tree.move(iid, "", idx - 1)
        self.tree.selection_set(iid)
        self._on_files_changed()

    def _move_down(self):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        children = self.tree.get_children()
        idx = list(children).index(iid)
        if idx >= len(children) - 1:
            return
        self.files[idx], self.files[idx + 1] = self.files[idx + 1], self.files[idx]
        self.tree.move(iid, "", idx + 1)
        self.tree.selection_set(iid)
        self._on_files_changed()

    def _on_reorder_press(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region in ("separator", "heading", "nothing"):
            self._drag_iid = None
            return
        iid = self.tree.identify_row(event.y)
        self._drag_iid = iid if iid else None
        self._drag_target_iid = None
        self.tree.config(cursor="fleur")

    def _on_reorder_drag(self, event):
        if not self._drag_iid:
            return
        target_iid = self.tree.identify_row(event.y)
        if not target_iid or target_iid == self._drag_iid:
            return
        self._clear_drop_target()
        tags = tuple(self.tree.item(target_iid)["tags"])
        self.tree.item(target_iid, tags=tags + ("drop_target",))
        self._drag_target_iid = target_iid

    def _on_reorder_release(self, event):
        self.tree.config(cursor="")
        self._clear_drop_target()
        if self._drag_iid and self._drag_target_iid and self._drag_target_iid != self._drag_iid:
            drag_idx = list(self.tree.get_children()).index(self._drag_iid)
            target_idx = list(self.tree.get_children()).index(self._drag_target_iid)
            self.files[drag_idx], self.files[target_idx] = self.files[target_idx], self.files[drag_idx]
            self.tree.move(self._drag_iid, "", target_idx)
            self._on_files_changed()
        self._drag_iid = None
        self._drag_target_iid = None

    def _clear_drop_target(self):
        """只移除拖拽高亮标签，保留状态色标签。"""
        for iid in self.tree.get_children():
            tags = self.tree.item(iid)["tags"]
            if "drop_target" in tags:
                self.tree.item(iid, tags=tuple(t for t in tags if t != "drop_target"))

    def add_file(self, p: Path):
        if p not in self.files:
            self.files.append(p)
            self.tree.insert("", tk.END, values=(p.name, "", "\u23f3 等待中"))
            self._refresh_list_ui()
            # Load info in background
            threading.Thread(target=self._load_file_info, args=(p,), daemon=True).start()

    def add_folder(self, d: Path):
        exts = self.FILE_EXTENSIONS or None
        count = 0
        for f in sorted(d.rglob("*")):
            if f.is_file() and (exts is None or f.suffix.lower() in exts):
                if f not in self.files:
                    self.files.append(f)
                    self.tree.insert("", tk.END, values=(f.name, "", "\u23f3 等待中"))
                    count += 1
        if count:
            self.log(f"添加了 {count} 个文件。")
            self._refresh_list_ui()
            # Load info in background for all added files
            for f in self.files[-count:]:
                threading.Thread(target=self._load_file_info, args=(f,), daemon=True).start()

    def _load_file_info(self, f: Path):
        """Read audio info in background thread and update the info column."""
        info = read_audio_info(f)
        if info is None:
            info_str = ""
        else:
            duration_str = f"{int(info.duration // 60)}:{int(info.duration % 60):02d}"
            parts = [info.format.upper(), duration_str, f"{info.bitrate}kbps"]
            if info.title:
                parts.append(info.title)
            info_str = " | ".join(parts)
        self.after(0, lambda: self._update_info_column(f, info_str))

    def _update_info_column(self, f: Path, info_str: str):
        for iid in self.tree.get_children():
            vals = self.tree.item(iid)["values"]
            if vals[0] == f.name:
                vals = list(vals)
                vals[1] = info_str
                self.tree.item(iid, values=vals)
                break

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

    def _refresh_list_ui(self):
        n = len(self.files)
        if n == 0:
            self.placeholder.place(relx=0.5, rely=0.45, anchor="center")
        else:
            self.placeholder.place_forget()
        if n == 0:
            self.hint_var.set("拖拽或添加文件后开始处理")
        else:
            self.hint_var.set(self.HINT_TEMPLATE.format(n=n))
        self._on_files_changed()

    def _on_files_changed(self):
        """Override in subclass to react to file list changes."""
        if not self.files and self.HAS_PREVIEW and _HAS_PLAYER:
            self.waveform.clear()
            self.time_var.set("--:--.-")
            self._loaded_path = None

    # ── Context menu ────────────────────────────────────

    def _on_right_click(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self._ctx_menu.post(event.x_root, event.y_root)

    def _open_directory(self):
        sel = self.tree.selection()
        if not sel:
            return
        name = self.tree.item(sel[0])["values"][0]
        for f in self.files:
            if f.name == name:
                try:
                    os.startfile(str(f.parent))
                except Exception:
                    messagebox.showerror("错误", f"无法打开目录: {f.parent}")
                break

    def _copy_path(self):
        sel = self.tree.selection()
        if not sel:
            return
        name = self.tree.item(sel[0])["values"][0]
        for f in self.files:
            if f.name == name:
                self.clipboard_clear()
                self.clipboard_append(str(f))
                self.log(f"已复制路径: {f}")
                break

    # ── Processing ─────────────────────────────────────

    def _on_start(self):
        if not self.files:
            return
        if not self._validate():
            return
        self._stop_event.clear()
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)

        target_files = self._get_target_files()
        self.progress.configure(maximum=len(target_files) * 100, value=0)
        self._worker = threading.Thread(target=self._process_files, args=(target_files,), daemon=True)
        self._worker.start()

    def _get_target_files(self) -> list[Path]:
        """Return files to process: selected items if any, otherwise all files."""
        sel = self.tree.selection()
        if sel:
            selected_names = {self.tree.item(iid)["values"][0] for iid in sel}
            return [f for f in self.files if f.name in selected_names]
        return self.files[:]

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
        """每处理完一个文件调用一次，推进进度条到下一个文件。"""
        def _do():
            current = self.progress["value"]
            next_file = (int(current) // 100 + 1) * 100
            self.progress.configure(value=next_file)
        self.after(0, _do)

    def set_file_progress(self, fraction: float):
        """更新当前文件的内部进度（0.0 ~ 1.0），用于 ffmpeg 实时进度。"""
        def _do():
            current = self.progress["value"]
            file_base = (int(current) // 100) * 100
            self.progress.configure(value=file_base + fraction * 100)
        self.after(0, _do)

    def _finish(self):
        def _do():
            self.progress.configure(value=self.progress["maximum"])
            self.start_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.DISABLED)
            self.log("\u2500\u2500 处理完成 \u2500\u2500")
        self.after(0, _do)

    # ─ Logging & status ────────────────────────────────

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
            emoji = ""
            tag = ""
            for key, val in _STATUS_EMOJI.items():
                if key in status:
                    emoji = val + " "
                    if key == "完成":
                        tag = "status_done"
                    elif key == "失败":
                        tag = "status_fail"
                    break
            display = f"{emoji}{status}"
            for iid in self.tree.get_children():
                vals = self.tree.item(iid)["values"]
                if vals[0] == filename:
                    vals = list(vals)
                    vals[2] = display
                    self.tree.item(iid, values=vals, tags=(tag,) if tag else ())
                    break
        self.after(0, _do)

    # ── Cleanup ─────────────────────────────────────────

    def _on_tab_destroy(self, _event):
        if self._player:
            self._player.close()
            self._player = None
