import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import sv_ttk

try:
    from tkinterdnd2 import TkinterDnD
    _DND = True
except ImportError:
    _DND = False

from . import theme as T
from . import __version__
from .tabs.ncm_tab import NcmTab
from .tabs.convert_tab import ConvertTab
from .tabs.extract_tab import ExtractTab
from .tabs.trim_tab import TrimTab
from .tabs.merge_tab import MergeTab
from .tabs.info_tab import InfoTab
from .paths import resolve


def _icon_path(name: str) -> Path | None:
    """定位打包/开发环境中的图标资源。"""
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent.parent
    p = base / "assets" / name
    return p if p.is_file() else None


class App:
    def __init__(self):
        if _DND:
            self.root = TkinterDnD.Tk()
        else:
            self.root = tk.Tk()
        self.root.title("音频工具箱")
        self.root.geometry("960x680")
        self.root.minsize(780, 580)

        T.use(T.load_pref())
        self.root.configure(bg=T.CONTENT_BG)

        sv_ttk.set_theme(T.current())
        self._apply_style_accents()
        self._set_window_icon()
        self._set_dark_titlebar()

        self.tabs: list = []
        self.nav_items: list[dict] = []
        self._active = -1
        self._playing_tab = -1
        self._anim_after = None

        self._build_ui()
        self._check_tools()
        if self.tabs:
            self._select(0)
        self._install_theme_guard()

    # ── 主题守护 ────────────────────────────────────────
    # sv-ttk 绑定 <<ThemeChanged>> → tk_setPalette，会遍历重写所有
    # tk 控件的背景/前景，把侧边栏、导航选中态等自定义配色冲掉。
    # 这里先快照自定义颜色，每次主题事件后恢复。

    def _install_theme_guard(self):
        self._capture_snapshot()
        self.root.bind(
            "<<ThemeChanged>>",
            lambda _e: self.root.after(0, self._restore_colors),
            add="+",
        )

    def _capture_snapshot(self):
        self._color_snapshot: list[tuple] = []
        self._snapshot_colors(self.root)
        for tab in self.tabs:
            menu = getattr(tab, "_ctx_menu", None)
            if menu is not None:
                self._record_colors(menu)

    def _record_colors(self, w):
        entry = {}
        try:
            entry["bg"] = str(w.cget("bg"))
        except tk.TclError:
            pass
        try:
            entry["fg"] = str(w.cget("fg"))
        except tk.TclError:
            pass
        if entry:
            self._color_snapshot.append((w, entry))

    def _snapshot_colors(self, w):
        if not isinstance(w, ttk.Widget):
            self._record_colors(w)
        for child in w.winfo_children():
            self._snapshot_colors(child)

    def _restore_colors(self):
        for w, entry in self._color_snapshot:
            try:
                if w.winfo_exists():
                    w.configure(**entry)
            except tk.TclError:
                pass

    # ── 主题切换 ────────────────────────────────────────

    def _update_theme_btn(self):
        self.theme_btn.configure(
            text="\u2600  浅色模式" if T.current() == "dark" else "\U0001F319  深色模式")

    def _toggle_theme(self):
        old = T.current()
        new = "light" if old == "dark" else "dark"
        cmap = T.color_map(old, new)

        T.use(new)
        T.save_pref(new)
        # 先把颜色快照翻译为新主题色值；切换主题触发的调色板遍历
        # （无论同步还是延迟发生）之后，都由快照恢复正确的自定义颜色
        self._translate_snapshot(cmap)
        sv_ttk.set_theme(new)
        self._restore_colors()

        for tab in self.tabs:
            tab.retheme()
        self._restyle_widgets()
        self._check_tools()
        self._set_dark_titlebar()
        self._update_theme_btn()

    def _translate_snapshot(self, cmap: dict[str, str]):
        for _w, entry in self._color_snapshot:
            for opt, val in entry.items():
                if val in cmap:
                    entry[opt] = cmap[val]

    def _restyle_widgets(self):
        """重刷与主题相关的 ttk 样式。"""
        style = ttk.Style(self.root)
        style.configure("Treeview",
                        fieldbackground=T.CONTENT_BG, background=T.CONTENT_BG,
                        foreground=T.FG, rowheight=24)
        try:
            style.configure("TLabelframe.Label", foreground=T.ACCENT,
                            font=(T.FONT, 9, "bold"))
        except Exception:
            pass

    # ── 样式 ────────────────────────────────────────────

    def _apply_style_accents(self):
        style = ttk.Style(self.root)
        try:
            style.configure("TLabelframe.Label", foreground=T.ACCENT, font=(T.FONT, 9, "bold"))
        except Exception:
            pass
        self.root.option_add("*TButton.cursor", "hand2")

    def _set_window_icon(self):
        png = _icon_path("app.png")
        if png:
            try:
                self._icon_img = tk.PhotoImage(file=str(png))
                self.root.iconphoto(True, self._icon_img)
            except Exception:
                pass

    def _set_dark_titlebar(self):
        """Windows 10 1809+ 标题栏跟随当前主题深浅。"""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            # winfo_id() 返回的是内部子窗口句柄，需取父窗口才是顶层 HWND
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            value = ctypes.c_int(1 if T.current() == "dark" else 0)
            res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(value), ctypes.sizeof(value))
            if res != 0:
                # 早期 Win10 版本使用常量 19
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, 19, ctypes.byref(value), ctypes.sizeof(value))
        except Exception:
            pass

    # ── UI ──────────────────────────────────────────────

    def _build_ui(self):
        shell = tk.Frame(self.root, bg=T.CONTENT_BG)
        shell.pack(fill=tk.BOTH, expand=True)

        # 底部工具状态栏（右侧）
        status_bar = tk.Frame(shell, bg=T.SIDEBAR_BG, height=28)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        status_bar.pack_propagate(False)
        # 版本号（左侧）
        tk.Label(status_bar, text=f"v{__version__}", bg=T.SIDEBAR_BG, fg=T.GRAY,
                 font=(T.FONT, 9)).pack(side=tk.LEFT, padx=(10, 0))
        # side=RIGHT 时先 pack 的靠最右，按 右→左 顺序摆放
        self.ffm_dot, self.ffm_lbl = self._make_status_item(status_bar, "ffmpeg")
        tk.Label(status_bar, text="|", bg=T.SIDEBAR_BG, fg=T.GRAY,
                 font=(T.FONT, 9)).pack(side=tk.RIGHT)
        self.ncm_dot, self.ncm_lbl = self._make_status_item(status_bar, "ncmdump")

        # 上部主体
        body = tk.Frame(shell, bg=T.CONTENT_BG)
        body.pack(fill=tk.BOTH, expand=True)

        # 侧边栏
        sidebar = tk.Frame(body, bg=T.SIDEBAR_BG, width=212)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        # 主题切换按钮（侧边栏底部，先 pack 才能固定在底部）
        self.theme_btn = tk.Label(
            sidebar, bg=T.SIDEBAR_BG, fg=T.FG_DIM,
            font=(T.FONT, 10), anchor="w", cursor="hand2")
        self.theme_btn.pack(side=tk.BOTTOM, fill=tk.X, padx=18, pady=(0, 12))
        self.theme_btn.bind("<Button-1>", lambda _e: self._toggle_theme())
        self.theme_btn.bind("<Enter>", lambda _e: self.theme_btn.configure(bg=T.NAV_HOVER))
        self.theme_btn.bind("<Leave>", lambda _e: self.theme_btn.configure(bg=T.SIDEBAR_BG))
        self._update_theme_btn()

        tk.Label(sidebar, text="\U0001F3B5  音频工具箱", bg=T.SIDEBAR_BG, fg=T.FG,
                 font=(T.FONT, 15, "bold"), anchor="w").pack(fill=tk.X, padx=18, pady=(20, 18))

        self._nav_frame = tk.Frame(sidebar, bg=T.SIDEBAR_BG)
        self._nav_frame.pack(fill=tk.X, padx=10)

        # 内容区
        self.content = tk.Frame(body, bg=T.CONTENT_BG)
        self.content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        for i, cls in enumerate([NcmTab, ConvertTab, ExtractTab, TrimTab, MergeTab, InfoTab]):
            self._add_nav_item(i, cls.ICON, cls.TAB_NAME)
            tab = cls(self.content)
            tab._on_playing_change = lambda playing, idx=i: self._on_tab_playing(idx, playing)
            tab.grid(row=0, column=0, sticky="nsew")
            self.tabs.append(tab)

    def _make_status_item(self, parent, name: str):
        row = tk.Frame(parent, bg=T.SIDEBAR_BG)
        row.pack(side=tk.RIGHT, padx=(6, 10))
        dot = tk.Canvas(row, width=10, height=10, bg=T.SIDEBAR_BG, highlightthickness=0)
        dot.pack(side=tk.LEFT)
        oval = dot.create_oval(1, 1, 9, 9, fill=T.GRAY, outline="")
        lbl = tk.Label(row, text=name, bg=T.SIDEBAR_BG, fg=T.FG_DIM,
                       font=(T.FONT, 9))
        lbl.pack(side=tk.LEFT, padx=(4, 0))
        return (dot, oval), lbl

    # ─ 导航 ────────────────────────────────────────────

    def _add_nav_item(self, index: int, icon: str, name: str):
        item = tk.Frame(self._nav_frame, bg=T.SIDEBAR_BG, cursor="hand2")
        item.pack(fill=tk.X, pady=1)
        item.grid_columnconfigure(1, weight=1)
        icon_lbl = tk.Label(item, text=icon, bg=T.SIDEBAR_BG, fg=T.FG,
                            font=(T.FONT, 13), width=3, anchor="center")
        icon_lbl.grid(row=0, column=0, padx=(8, 2), pady=9, sticky="w")
        text_lbl = tk.Label(item, text=name, bg=T.SIDEBAR_BG, fg=T.FG,
                            font=(T.FONT, 11), anchor="w")
        text_lbl.grid(row=0, column=1, padx=(4, 10), pady=9, sticky="w")

        entry = {"frame": item, "icon": icon_lbl, "text": text_lbl, "name": name}
        self.nav_items.append(entry)

        for w in (item, icon_lbl, text_lbl):
            w.bind("<Button-1>", lambda e, i=index: self._select(i))
            w.bind("<Enter>", lambda e, i=index: self._nav_hover(i, True))
            w.bind("<Leave>", lambda e, i=index: self._nav_hover(i, False))

    def _set_nav_bg(self, index: int, bg: str, fg: str):
        e = self.nav_items[index]
        e["frame"].configure(bg=bg)
        e["icon"].configure(bg=bg, fg=fg)
        e["text"].configure(bg=bg, fg=fg)

    def _nav_hover(self, index: int, entering: bool):
        if index == self._active:
            return
        self._set_nav_bg(index, T.NAV_HOVER if entering else T.SIDEBAR_BG, T.FG)

    def _select(self, index: int):
        if 0 <= self._active < len(self.nav_items):
            self._set_nav_bg(self._active, T.SIDEBAR_BG, T.FG)
        self._set_nav_bg(index, T.NAV_SELECTED, T.ACCENT)
        self._active = index
        self.tabs[index].tkraise()
        # Refresh playing tab text color after tab switch
        if self._playing_tab >= 0 and self._playing_tab < len(self.nav_items):
            e = self.nav_items[self._playing_tab]
            fg = T.ACCENT if self._playing_tab == self._active else T.FG
            e["text"].configure(fg=fg)

    # ── 播放动画 ────────────────────────────────────────

    def set_playing_tab(self, index: int):
        """Called by tabs when playback state changes."""
        if self._playing_tab == index:
            return
        self._stop_animation()
        self._playing_tab = index
        if index >= 0:
            self._start_animation(index)

    def clear_playing_tab(self):
        self._stop_animation()
        self._playing_tab = -1

    def _start_animation(self, index: int):
        if index < 0 or index >= len(self.nav_items):
            return
        self._anim_toggle = True

        def _tick():
            if self._playing_tab < 0:
                return
            e = self.nav_items[self._playing_tab]
            suffix = " \u266a" if self._anim_toggle else " \u266b"
            fg = T.ACCENT if self._playing_tab == self._active else T.FG
            e["text"].configure(text=e["name"] + suffix, fg=fg)
            self._anim_toggle = not self._anim_toggle
            self._anim_after = self.root.after(500, _tick)

        _tick()

    def _stop_animation(self):
        if self._anim_after:
            self.root.after_cancel(self._anim_after)
            self._anim_after = None
        if self._playing_tab >= 0 and self._playing_tab < len(self.nav_items):
            e = self.nav_items[self._playing_tab]
            fg = T.ACCENT if self._playing_tab == self._active else T.FG
            e["text"].configure(text=e["name"], fg=fg)

    # ── 工具状态 ────────────────────────────────────────

    def _check_tools(self):
        ncm = resolve("ncmdump")
        ffm = resolve("ffmpeg")
        self._set_status(self.ncm_dot, self.ncm_lbl, "ncmdump", bool(ncm))
        self._set_status(self.ffm_dot, self.ffm_lbl, "ffmpeg", bool(ffm))

    def _set_status(self, dot, lbl, name: str, ok: bool):
        canvas, oval = dot
        color = T.GREEN if ok else T.RED
        canvas.itemconfigure(oval, fill=color)
        lbl.configure(text=f"{name}: {'就绪' if ok else '未找到'}",
                      fg=T.FG if ok else T.RED)

    def _on_tab_playing(self, index: int, playing: bool):
        if playing:
            # 一个页面开始播放时，暂停其他页面，避免声音叠加
            for i, tab in enumerate(self.tabs):
                if i != index:
                    tab.pause_playback()
            self.set_playing_tab(index)
        else:
            if self._playing_tab == index:
                self.clear_playing_tab()


def main():
    app = App()
    app.root.mainloop()


if __name__ == "__main__":
    main()
