"""波形可视化控件：时间轴波形包络 + 可拖动起止手柄 + 播放位置指示。"""

import math
import tkinter as tk

from ncm_toolkit import theme as T
from ncm_toolkit.player import format_time


class WaveformCanvas(tk.Canvas):
    PAD_X = 8
    TIME_STRIP = 20
    HANDLE_HIT = 7
    MIN_GAP_SEC = 0.5
    LIVE_DECAY = 0.78  # 每帧衰减系数：上升快、回落慢

    def __init__(self, master, *, height=170,
                 on_seek=None,
                 on_handles=None,
                 show_handles=False):
        super().__init__(master, height=height, bg=T.DROP_BG,
                         highlightthickness=0, cursor="hand2")
        self._on_seek = on_seek
        self._on_handles = on_handles
        self._show_handles = show_handles

        self._wave: list[float] = []
        self._duration: float = 0.0
        self._start: float = 0.0
        self._end: float = 0.0
        self._position: float = 0.0
        self._has_data = False

        self._live = False
        self._live_items: list[int] = []
        self._live_display: list[float] = []

        self._dragging: str | None = None
        self._wave_items: list[int] = []
        self._center_line: int = 0
        self._handle_start_line: int = 0
        self._handle_end_line: int = 0
        self._handle_start_grip: int = 0
        self._handle_end_grip: int = 0
        self._handle_start_label: int = 0
        self._handle_end_label: int = 0
        self._playhead: int = 0
        self._time_labels: list[int] = []
        self._empty_label: int = 0

        self._draw_empty()
        self.bind("<Button-1>", self._on_click)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Motion>", self._on_hover)
        self.bind("<Configure>", self._on_resize)

    def set_waveform(self, wave, duration: float) -> None:
        self.exit_live()
        self._wave = list(wave)
        self._duration = duration
        self._start = 0.0
        self._end = duration
        self._position = 0.0
        self._has_data = True
        self._draw_waveform()
        self._draw_handles()
        self._draw_playhead()
        self._draw_time_ruler()
        self._remove_empty()

    def clear(self) -> None:
        self._wave = []
        self._duration = 0.0
        self._has_data = False
        self._live = False
        self._live_items = []
        self._live_display = []
        self.delete("all")
        self._draw_empty()

    def set_position(self, seconds: float) -> None:
        self._position = max(0.0, min(seconds, self._duration))
        if self._has_data:
            self._update_playhead()

    def set_handles(self, start: float, end: float) -> None:
        self._start = max(0.0, start)
        self._end = min(self._duration, end)
        if self._end - self._start < self.MIN_GAP_SEC:
            self._end = self._start + self.MIN_GAP_SEC
        if self._has_data:
            self._update_handles()
            self._recolor_waveform()

    def retheme(self) -> None:
        """主题切换后重绘画布。"""
        self.configure(bg=T.DROP_BG)
        if self._has_data:
            self._draw_waveform()
            self._draw_handles()
            self._draw_playhead()
            self._draw_time_ruler()
            if self._live:
                for rid in self._wave_items:
                    self.itemconfigure(rid, state="hidden")
                if self._center_line:
                    self.itemconfigure(self._center_line, state="hidden")
                self._create_live_items(len(self._live_display))
                self._draw_live_bars()
        else:
            self.delete("all")
            self._draw_empty()

    def get_handle_positions(self) -> tuple[float, float]:
        return (self._start, self._end)

    # ── 实时频谱模式 ────────────────────────────────────

    def set_live_bars(self, bars) -> None:
        """播放中每帧调用：隐藏静态波形，绘制跳动频谱柱。"""
        if not self._has_data:
            return
        n = len(bars)
        if not self._live:
            self._live = True
            self._live_display = [0.0] * n
            for rid in self._wave_items:
                self.itemconfigure(rid, state="hidden")
            if self._center_line:
                self.itemconfigure(self._center_line, state="hidden")
            self._create_live_items(n)
        if len(self._live_display) != n:
            self._live_display = [0.0] * n
        for i in range(n):
            v = float(bars[i])
            cur = self._live_display[i]
            self._live_display[i] = v if v >= cur else cur * self.LIVE_DECAY
        self._draw_live_bars()

    def exit_live(self) -> None:
        """停止播放后恢复静态波形。"""
        if not self._live:
            return
        self._live = False
        self.delete(*self._live_items)
        self._live_items = []
        self._live_display = []
        for rid in self._wave_items:
            self.itemconfigure(rid, state="normal")
        if self._center_line:
            self.itemconfigure(self._center_line, state="normal")

    def _create_live_items(self, n: int) -> None:
        self.delete(*self._live_items)
        self._live_items = []
        w = self._cw()
        plot_h = self._plot_h()
        slot = (w - 2 * self.PAD_X) / n
        for i in range(n):
            x0 = self.PAD_X + i * slot
            x1 = x0 + max(slot - 2, 1.0)
            rid = self.create_rectangle(x0, plot_h, x1, plot_h,
                                        fill=T.ACCENT, outline="")
            self._live_items.append(rid)
        # 手柄与播放头保持在频谱柱之上
        for item_id in (self._handle_start_line, self._handle_end_line,
                        self._handle_start_grip, self._handle_end_grip,
                        self._handle_start_label, self._handle_end_label,
                        self._playhead):
            if item_id:
                self.tag_raise(item_id)

    def _draw_live_bars(self) -> None:
        plot_h = self._plot_h()
        max_h = plot_h - 8
        for i, rid in enumerate(self._live_items):
            h = max(0.0, self._live_display[i] * max_h)
            coords = self.coords(rid)
            if len(coords) == 4:
                self.coords(rid, coords[0], plot_h - h, coords[2], plot_h)

    def _cw(self) -> int:
        return max(self.winfo_width(), 100)

    def _h(self) -> int:
        return max(self.winfo_height(), 50)

    def _plot_h(self) -> int:
        return self._h() - self.TIME_STRIP

    def _t2x(self, t: float) -> float:
        if self._duration <= 0:
            return self.PAD_X
        return self.PAD_X + (t / self._duration) * (self._cw() - 2 * self.PAD_X)

    def _x2t(self, x: float) -> float:
        if self._duration <= 0:
            return 0.0
        ratio = (x - self.PAD_X) / (self._cw() - 2 * self.PAD_X)
        return max(0.0, min(self._duration, ratio * self._duration))

    def _draw_empty(self) -> None:
        self._empty_label = self.create_text(
            self._cw() / 2, self._h() / 2,
            text="选择文件后显示波形",
            fill=T.FG_DIM, font=(T.FONT, 11),
        )

    def _remove_empty(self) -> None:
        if self._empty_label:
            self.delete(self._empty_label)
            self._empty_label = 0

    def _draw_waveform(self) -> None:
        self.delete(*self._wave_items)
        if self._center_line:
            self.delete(self._center_line)
        self._wave_items = []
        self._center_line = 0
        if not self._wave:
            return
        w = self._cw()
        plot_h = self._plot_h()
        mid = plot_h / 2
        self._center_line = self.create_line(
            self.PAD_X, mid, w - self.PAD_X, mid, fill=T.BAR_DIM, width=1)

        plot_w = w - 2 * self.PAD_X
        wave = self._wave
        if len(wave) > plot_w:
            m = max(1, plot_w)
            n_src = len(wave)
            wave = []
            for i in range(m):
                lo = i * n_src // m
                hi = max(lo + 1, (i + 1) * n_src // m)
                wave.append(max(self._wave[lo:hi]))

        n = len(wave)
        col_w = max(1.0, plot_w / n)
        half_max = plot_h * 0.3

        s_idx = math.floor((self._start / self._duration) * n) if self._duration > 0 else 0
        e_idx = math.floor((self._end / self._duration) * n) if self._duration > 0 else n
        s_idx = max(0, min(s_idx, n))
        e_idx = max(s_idx, min(e_idx, n))

        for i, val in enumerate(wave):
            x0 = self.PAD_X + i * col_w
            x1 = x0 + max(col_w - 1, 1.0)
            h = max(1.0, val * half_max)
            color = T.ACCENT if s_idx <= i < e_idx else T.BAR_DIM
            rid = self.create_rectangle(x0, mid - h, x1, mid + h, fill=color, outline="")
            self._wave_items.append(rid)

    def _recolor_waveform(self) -> None:
        self._draw_waveform()

    def _draw_handles(self) -> None:
        if not self._show_handles:
            return
        for item_id in (self._handle_start_line, self._handle_end_line,
                        self._handle_start_grip, self._handle_end_grip,
                        self._handle_start_label, self._handle_end_label):
            if item_id:
                self.delete(item_id)
        plot_h = self._plot_h()
        x_start = self._t2x(self._start)
        x_end = self._t2x(self._end)

        self._handle_start_line = self.create_line(
            x_start, 0, x_start, plot_h, fill=T.ACCENT, width=2)
        self._handle_end_line = self.create_line(
            x_end, 0, x_end, plot_h, fill=T.ACCENT, width=2)

        grip_size = 5
        self._handle_start_grip = self.create_polygon(
            x_start - grip_size, 0, x_start + grip_size, 0, x_start, grip_size,
            fill=T.ACCENT)
        self._handle_end_grip = self.create_polygon(
            x_end - grip_size, 0, x_end + grip_size, 0, x_end, grip_size,
            fill=T.ACCENT)

        self._handle_start_label = self.create_text(
            x_start, 12, text=format_time(self._start),
            fill=T.ACCENT, font=(T.FONT, 8))
        self._handle_end_label = self.create_text(
            x_end, 12, text=format_time(self._end),
            fill=T.ACCENT, font=(T.FONT, 8))

    def _update_handles(self) -> None:
        plot_h = self._plot_h()
        xs = self._t2x(self._start)
        xe = self._t2x(self._end)
        self.coords(self._handle_start_line, xs, 0, xs, plot_h)
        self.coords(self._handle_end_line, xe, 0, xe, plot_h)
        g = 5
        self.coords(self._handle_start_grip, xs - g, 0, xs + g, 0, xs, g)
        self.coords(self._handle_end_grip, xe - g, 0, xe + g, 0, xe, g)
        self.coords(self._handle_start_label, xs, 12)
        self.coords(self._handle_end_label, xe, 12)
        self.itemconfigure(self._handle_start_label, text=format_time(self._start))
        self.itemconfigure(self._handle_end_label, text=format_time(self._end))

    def _draw_playhead(self) -> None:
        if self._playhead:
            self.delete(self._playhead)
        if not self._has_data:
            return
        x = self._t2x(self._position)
        plot_h = self._plot_h()
        self._playhead = self.create_line(
            x, 0, x, plot_h, fill=T.FG, width=1, dash=(3, 2))

    def _update_playhead(self) -> None:
        if not self._playhead:
            self._draw_playhead()
            return
        x = self._t2x(self._position)
        plot_h = self._plot_h()
        self.coords(self._playhead, x, 0, x, plot_h)

    def _draw_time_ruler(self) -> None:
        for item_id in self._time_labels:
            if item_id:
                self.delete(item_id)
        self._time_labels = []
        if self._duration <= 0:
            return
        w = self._cw()
        h = self._h()
        plot_h = self._plot_h()
        ticks = 5
        for i in range(ticks):
            t = (i / (ticks - 1)) * self._duration
            x = self._t2x(t)
            self.create_line(x, plot_h, x, plot_h + 4, fill=T.FG_DIM, width=1)
            label = self.create_text(
                x, h - 4, text=format_time(t),
                fill=T.FG_DIM, font=(T.FONT, 7))
            self._time_labels.append(label)

    def _hit_handle(self, x: float) -> str | None:
        xs = self._t2x(self._start)
        xe = self._t2x(self._end)
        if abs(x - xs) <= self.HANDLE_HIT:
            return "start"
        if abs(x - xe) <= self.HANDLE_HIT:
            return "end"
        return None

    def _on_click(self, event) -> None:
        if not self._has_data:
            return
        handle = self._hit_handle(event.x)
        if handle:
            self._dragging = handle
            self.config(cursor="sb_h_double_arrow")
        else:
            t = self._x2t(event.x)
            self.set_position(t)
            if self._on_seek:
                self._on_seek(t)

    def _on_drag(self, event) -> None:
        if not self._dragging or not self._has_data:
            return
        t = self._x2t(event.x)
        t = max(0.0, min(self._duration, t))
        if self._dragging == "start":
            self._start = min(t, self._end - self.MIN_GAP_SEC)
        else:
            self._end = max(t, self._start + self.MIN_GAP_SEC)
        self._update_handles()
        self._recolor_waveform()
        if self._on_handles:
            self._on_handles(self._start, self._end)

    def _on_release(self, event) -> None:
        self._dragging = None
        self.config(cursor="hand2")

    def _on_hover(self, event) -> None:
        if self._dragging:
            return
        if self._has_data and self._hit_handle(event.x):
            self.config(cursor="sb_h_double_arrow")
        else:
            self.config(cursor="hand2")

    def _on_resize(self, event) -> None:
        if not self._has_data:
            if self._empty_label:
                self.coords(self._empty_label, self._cw() / 2, self._h() / 2)
            return
        if self._live:
            self._create_live_items(len(self._live_display))
            self._draw_live_bars()
        else:
            self._draw_waveform()
        self._draw_handles()
        self._draw_playhead()
        self._draw_time_ruler()
