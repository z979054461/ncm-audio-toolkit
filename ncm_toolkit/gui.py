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
        self.root.configure(bg=T.CONTENT_BG)

        sv_ttk.set_theme("dark")
        self._apply_style_accents()
        self._set_window_icon()

        self.tabs: list = []
        self.nav_items: list[dict] = []
        self._active = -1

        self._build_ui()
        self._check_tools()
        if self.tabs:
            self._select(0)

    # ── 样式 ────────────────────────────────────────────

    def _apply_style_accents(self):
        style = ttk.Style(self.root)
        try:
            # 分组标题用强调色，增加色彩层次
            style.configure("TLabelframe.Label", foreground=T.ACCENT, font=(T.FONT, 9, "bold"))
        except Exception:
            pass

    def _set_window_icon(self):
        png = _icon_path("app.png")
        if png:
            try:
                self._icon_img = tk.PhotoImage(file=str(png))
                self.root.iconphoto(True, self._icon_img)
            except Exception:
                pass

    # ── UI ──────────────────────────────────────────────

    def _build_ui(self):
        shell = tk.Frame(self.root, bg=T.CONTENT_BG)
        shell.pack(fill=tk.BOTH, expand=True)

        # 侧边栏
        sidebar = tk.Frame(shell, bg=T.SIDEBAR_BG, width=212)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="\U0001F3B5  音频工具箱", bg=T.SIDEBAR_BG, fg=T.FG,
                 font=(T.FONT, 15, "bold"), anchor="w").pack(fill=tk.X, padx=18, pady=(20, 18))

        self._nav_frame = tk.Frame(sidebar, bg=T.SIDEBAR_BG)
        self._nav_frame.pack(fill=tk.X, padx=10)

        # 内容区
        self.content = tk.Frame(shell, bg=T.CONTENT_BG)
        self.content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        for i, cls in enumerate([NcmTab, ConvertTab, ExtractTab, TrimTab, MergeTab, InfoTab]):
            self._add_nav_item(i, cls.ICON, cls.TAB_NAME)
            tab = cls(self.content)
            tab.grid(row=0, column=0, sticky="nsew")
            self.tabs.append(tab)

        # 底部工具状态（带彩色圆点）
        status = tk.Frame(sidebar, bg=T.SIDEBAR_BG)
        status.pack(side=tk.BOTTOM, fill=tk.X, padx=18, pady=14)
        tk.Label(status, text="— 工具状态 —", bg=T.SIDEBAR_BG, fg=T.FG_DIM,
                 font=(T.FONT, 9)).pack(anchor="w", pady=(0, 8))
        self.ncm_dot, self.ncm_lbl = self._make_status_row(status, "ncmdump")
        self.ffm_dot, self.ffm_lbl = self._make_status_row(status, "ffmpeg")

    def _make_status_row(self, parent, name: str):
        row = tk.Frame(parent, bg=T.SIDEBAR_BG)
        row.pack(anchor="w", pady=3)
        dot = tk.Canvas(row, width=10, height=10, bg=T.SIDEBAR_BG, highlightthickness=0)
        dot.pack(side=tk.LEFT, padx=(0, 7))
        oval = dot.create_oval(1, 1, 9, 9, fill=T.GRAY, outline="")
        lbl = tk.Label(row, text=name, bg=T.SIDEBAR_BG, fg=T.FG_DIM,
                       font=(T.FONT, 9))
        lbl.pack(side=tk.LEFT)
        return (dot, oval), lbl

    # ── 导航 ────────────────────────────────────────────

    def _add_nav_item(self, index: int, icon: str, name: str):
        item = tk.Frame(self._nav_frame, bg=T.SIDEBAR_BG, cursor="hand2")
        item.pack(fill=tk.X, pady=1)
        item.grid_columnconfigure(1, weight=1)
        # 固定宽度图标列，保证文字对齐
        icon_lbl = tk.Label(item, text=icon, bg=T.SIDEBAR_BG, fg=T.FG,
                            font=(T.FONT, 13), width=3, anchor="center")
        icon_lbl.grid(row=0, column=0, padx=(8, 2), pady=9, sticky="w")
        text_lbl = tk.Label(item, text=name, bg=T.SIDEBAR_BG, fg=T.FG,
                            font=(T.FONT, 11), anchor="w")
        text_lbl.grid(row=0, column=1, padx=(4, 10), pady=9, sticky="w")

        entry = {"frame": item, "icon": icon_lbl, "text": text_lbl}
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
        lbl.configure(text=f"{name}  {'就绪' if ok else '未找到'}",
                      fg=T.FG if ok else T.RED)


def main():
    app = App()
    app.root.mainloop()


if __name__ == "__main__":
    main()
