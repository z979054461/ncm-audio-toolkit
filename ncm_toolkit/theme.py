"""共享配色与字体，支持深色/浅色双主题。"""

FONT = "Microsoft YaHei UI"

DARK = {
    # 背景
    "BG": "#1b1b1f",
    "SIDEBAR_BG": "#232329",
    "CONTENT_BG": "#1b1b1f",
    # 拖拽区
    "DROP_BG": "#20262f",
    "DROP_BORDER": "#3a4a5f",
    # 文字
    "FG": "#e8e8ec",
    "FG_DIM": "#9a9aa3",
    # 强调色
    "ACCENT": "#4cc2ff",
    "ACCENT_HOVER": "#6cd0ff",
    # 导航
    "NAV_HOVER": "#2c2c33",
    "NAV_SELECTED": "#313540",
    # 状态
    "GREEN": "#5ad169",
    "RED": "#f2695c",
    "GRAY": "#5a5a63",
    # 进度
    "PROGRESS_BG": "#2c2c33",
    # 控件细节
    "LOG_BG": "#26262c",
    "BAR_DIM": "#39414f",
    "DROP_TARGET": "#3a3a45",
}

LIGHT = {
    "BG": "#f5f6f8",
    "SIDEBAR_BG": "#e9eaee",
    "CONTENT_BG": "#f5f6f8",
    "DROP_BG": "#e2e9f1",
    "DROP_BORDER": "#9db4cc",
    "FG": "#1f2024",
    "FG_DIM": "#6a6d75",
    "ACCENT": "#0f8ee9",
    "ACCENT_HOVER": "#0c7ac9",
    "NAV_HOVER": "#dfe1e6",
    "NAV_SELECTED": "#d3e7f6",
    "GREEN": "#1f9e3e",
    "RED": "#d9463c",
    "GRAY": "#a4a7ae",
    "PROGRESS_BG": "#dcdee3",
    "LOG_BG": "#fbfcfd",
    "BAR_DIM": "#c3cbd6",
    "DROP_TARGET": "#cfe0ef",
}

PALETTES = {"dark": DARK, "light": LIGHT}

_current = "dark"


def use(name: str) -> None:
    """切换当前主题，同步更新模块级颜色常量（T.X 在使用时读取）。"""
    global _current
    if name not in PALETTES:
        return
    _current = name
    palette = PALETTES[name]
    g = globals()
    for key, val in palette.items():
        g[key] = val


def current() -> str:
    return _current


def color_map(src: str, dst: str) -> dict[str, str]:
    """src 主题色值 → dst 主题色值的映射表。"""
    a, b = PALETTES[src], PALETTES[dst]
    return {a[k]: b[k] for k in a}


# ── 主题偏好持久化 ──────────────────────────────────────

def _settings_path():
    from .paths import CACHE_DIR
    return CACHE_DIR / "settings.json"


def load_pref() -> str:
    import json
    try:
        data = json.loads(_settings_path().read_text(encoding="utf-8"))
        name = data.get("theme", "dark")
        return name if name in PALETTES else "dark"
    except Exception:
        return "dark"


def save_pref(name: str) -> None:
    import json
    try:
        path = _settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
        data["theme"] = name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


# 初始常量（深色），use() 切换后会同步更新
for _k, _v in DARK.items():
    globals()[_k] = _v
del _k, _v
