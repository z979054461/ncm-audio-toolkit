"""Resolve ncmdump / ffmpeg binary paths for end users.

Lookup order:
1. Next to the main executable (portable mode)
2. Cached copy in %LOCALAPPDATA%/ncm-toolkit (extracted from bundle)
3. Extract from PyInstaller bundled data (first run)
"""

import os
import shutil
import sys
from pathlib import Path

CACHE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ncm-toolkit"

# Names to look for (without extension on non-Windows)
_NAMES = {
    "ncmdump": "ncmdump.exe" if sys.platform == "win32" else "ncmdump",
    "ffmpeg": "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg",
}


def _exe_dir() -> Path:
    """Directory containing the running exe (or script)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def _cache_path(name: str) -> Path:
    return CACHE_DIR / _NAMES[name]


def _extract_bundled(name: str) -> Path | None:
    """Extract a binary that was bundled via --add-binary into the cache dir."""
    if not getattr(sys, "frozen", False):
        return None
    bundled = Path(sys._MEIPASS) / _NAMES[name]
    if not bundled.is_file():
        return None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dest = _cache_path(name)
    shutil.copy2(bundled, dest)
    return dest


def resolve(name: str) -> Path | None:
    """Return the path to a bundled tool, or None if not found."""
    # 1. Next to exe
    local = _exe_dir() / _NAMES[name]
    if local.is_file():
        return local

    # 2. Already cached
    cached = _cache_path(name)
    if cached.is_file():
        return cached

    # 3. Extract from bundle
    extracted = _extract_bundled(name)
    if extracted:
        return extracted

    # 4. System PATH fallback
    found = shutil.which(name)
    return Path(found) if found else None
