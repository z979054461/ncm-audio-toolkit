import tkinter as tk
from tkinter import ttk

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


class App:
    def __init__(self):
        if _DND:
            self.root = TkinterDnD.Tk()
        else:
            self.root = tk.Tk()
        self.root.title("音频工具箱")
        self.root.geometry("800x700")
        self.root.minsize(650, 550)

        self._build_ui()
        self._check_tools()

    def _build_ui(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.tabs = [
            NcmTab(self.notebook),
            ConvertTab(self.notebook),
            ExtractTab(self.notebook),
            TrimTab(self.notebook),
            MergeTab(self.notebook),
            InfoTab(self.notebook),
        ]
        for tab in self.tabs:
            self.notebook.add(tab, text=f"  {tab.TAB_NAME}  ")

        # Status bar
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(self.root, textvariable=self.status_var, relief="sunken",
                  anchor="w", padding=(6, 2)).pack(fill=tk.X, side=tk.BOTTOM)

    def _check_tools(self):
        ncm = resolve("ncmdump")
        ffm = resolve("ffmpeg")
        parts = []
        parts.append(f"ncmdump: {'OK' if ncm else '未找到'}")
        parts.append(f"ffmpeg: {'OK' if ffm else '未找到'}")
        self.status_var.set("  |  ".join(parts))


def main():
    app = App()
    app.root.mainloop()


if __name__ == "__main__":
    main()
