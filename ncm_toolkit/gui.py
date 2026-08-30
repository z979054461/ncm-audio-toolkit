import tkinter as tk
from tkinter import ttk

import sv_ttk

try:
    from tkinterdnd2 import TkinterDnD
    _DND = True
except ImportError:
    _DND = False

from .tabs.ncm_tab import NcmTab
from .tabs.convert_tab import ConvertTab
from .tabs.extract_tab import ExtractTab
from .tabs.trim_tab import TrimTab
from .tabs.merge_tab import MergeTab
from .tabs.info_tab import InfoTab
from .paths import resolve

# ── 深色配色 ────────────────────────────────────────────
SIDEBAR_BG = "#202020"
CONTENT_BG = "#1c1c1c"
FG = "#e6e6e6"
FG_DIM = "#9d9d9d"
ACCENT = "#4cc2ff"
NAV_HOVER = "#2b2b2b"
NAV_SELECTED = "#333333"
NAV_FONT = ("Microsoft YaHei UI", 11)
TITLE_FONT = ("Microsoft YaHei UI", 15, "bold")


class App:
    def __init__(self):
        if _DND:
            self.root = TkinterDnD.Tk()
        else:
            self.root = tk.Tk()
        self.root.title("音频工具箱")
        self.root.geometry("960x680")
        self.root.minsize(760, 560)

        sv_ttk.set_theme("dark")

        self.tabs: list = []
        self.nav_buttons: list[tk.Button] = []
        self._active = -1

        self._build_ui()
        self._check_tools()
        if self.tabs:
            self._select(0)

    # ── UI ──────────────────────────────────────────────

    def _build_ui(self):
        # 主容器
        shell = tk.Frame(self.root, bg=CONTENT_BG)
        shell.pack(fill=tk.BOTH, expand=True)

        # 侧边栏
        sidebar = tk.Frame(shell, bg=SIDEBAR_BG, width=210)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        # 标题
        tk.Label(sidebar, text="\U0001F3B5  音频工具箱", bg=SIDEBAR_BG, fg=FG,
                 font=TITLE_FONT, anchor="w").pack(fill=tk.X, padx=18, pady=(20, 18))

        # 导航按钮
        self._nav_frame = tk.Frame(sidebar, bg=SIDEBAR_BG)
        self._nav_frame.pack(fill=tk.X, padx=10)

        tab_classes = [NcmTab, ConvertTab, ExtractTab, TrimTab, MergeTab, InfoTab]

        # 内容区（先建，供 tab 作为 parent）
        self.content = tk.Frame(shell, bg=CONTENT_BG)
        self.content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        for i, cls in enumerate(tab_classes):
            self._add_nav_item(i, cls.ICON, cls.TAB_NAME)
            tab = cls(self.content)
            tab.grid(row=0, column=0, sticky="nsew")
            self.tabs.append(tab)

        # 底部工具状态
        status = tk.Frame(sidebar, bg=SIDEBAR_BG)
        status.pack(side=tk.BOTTOM, fill=tk.X, padx=18, pady=14)
        tk.Label(status, text="— 工具状态 —", bg=SIDEBAR_BG, fg=FG_DIM,
                 font=("Microsoft YaHei UI", 9)).pack(anchor="w", pady=(0, 6))
        self.ncm_status = tk.Label(status, text="ncmdump: …", bg=SIDEBAR_BG, fg=FG_DIM,
                                   font=("Microsoft YaHei UI", 9), anchor="w")
        self.ncm_status.pack(anchor="w")
        self.ffm_status = tk.Label(status, text="ffmpeg: …", bg=SIDEBAR_BG, fg=FG_DIM,
                                   font=("Microsoft YaHei UI", 9), anchor="w")
        self.ffm_status.pack(anchor="w")

    def _add_nav_item(self, index: int, icon: str, name: str):
        btn = tk.Button(
            self._nav_frame,
            text=f"{icon}   {name}",
            bg=SIDEBAR_BG, fg=FG,
            activebackground=NAV_HOVER, activeforeground=FG,
            font=NAV_FONT, anchor="w",
            relief=tk.FLAT, bd=0, padx=12, pady=9,
            cursor="hand2",
            command=lambda i=index: self._select(i),
        )
        btn.pack(fill=tk.X, pady=1)
        btn.bind("<Enter>", lambda e, b=btn, i=index: self._nav_hover(b, i, True))
        btn.bind("<Leave>", lambda e, b=btn, i=index: self._nav_hover(b, i, False))
        self.nav_buttons.append(btn)

    def _nav_hover(self, btn: tk.Button, index: int, entering: bool):
        if index == self._active:
            return
        btn.configure(bg=NAV_HOVER if entering else SIDEBAR_BG)

    def _select(self, index: int):
        # 还原上一个
        if 0 <= self._active < len(self.nav_buttons):
            self.nav_buttons[self._active].configure(bg=SIDEBAR_BG, fg=FG)
        # 高亮当前
        self.nav_buttons[index].configure(bg=NAV_SELECTED, fg=ACCENT)
        self._active = index
        self.tabs[index].tkraise()

    def _check_tools(self):
        ncm = resolve("ncmdump")
        ffm = resolve("ffmpeg")
        self.ncm_status.configure(
            text=("● ncmdump  就绪" if ncm else "○ ncmdump  未找到"),
            fg=("#6ccb5f" if ncm else "#f17c67"),
        )
        self.ffm_status.configure(
            text=("● ffmpeg  就绪" if ffm else "○ ffmpeg  未找到"),
            fg=("#6ccb5f" if ffm else "#f17c67"),
        )


def main():
    app = App()
    app.root.mainloop()


if __name__ == "__main__":
    main()
