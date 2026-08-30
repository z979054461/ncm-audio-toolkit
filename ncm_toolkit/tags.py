from dataclasses import dataclass, field
from pathlib import Path

from mutagen import File as MutagenFile
from mutagen.mp3 import MP3
from mutagen.flac import FLAC
from mutagen.mp4 import MP4
from mutagen.oggvorbis import OggVorbis
from mutagen.id3 import ID3, TIT2, TPE1, TALB, APIC


@dataclass
class AudioInfo:
    path: Path
    title: str = ""
    artist: str = ""
    album: str = ""
    duration: float = 0.0
    bitrate: int = 0
    format: str = ""
    has_cover: bool = False


def read_audio_info(file_path: Path) -> AudioInfo | None:
    try:
        audio = MutagenFile(str(file_path))
        if audio is None:
            return None

        info = AudioInfo(path=file_path)
        info.duration = audio.info.length if audio.info else 0.0

        if audio.info and hasattr(audio.info, "bitrate") and audio.info.bitrate:
            info.bitrate = audio.info.bitrate // 1000

        ext = file_path.suffix.lower()
        info.format = ext.lstrip(".")

        if isinstance(audio, MP3):
            tags = audio.tags
            if tags:
                info.title = str(tags.get("TIT2", ""))
                info.artist = str(tags.get("TPE1", ""))
                info.album = str(tags.get("TALB", ""))
                info.has_cover = any(k.startswith("APIC") for k in tags.keys())
        elif isinstance(audio, FLAC):
            info.title = "; ".join(audio.get("title", []))
            info.artist = "; ".join(audio.get("artist", []))
            info.album = "; ".join(audio.get("album", []))
            info.has_cover = len(audio.pictures) > 0
        elif isinstance(audio, MP4):
            tags = audio.tags or {}
            info.title = "; ".join(tags.get("\xa9nam", []))
            info.artist = "; ".join(tags.get("\xa9ART", []))
            info.album = "; ".join(tags.get("\xa9alb", []))
            info.has_cover = "covr" in tags
        elif isinstance(audio, OggVorbis):
            info.title = "; ".join(audio.get("title", []))
            info.artist = "; ".join(audio.get("artist", []))
            info.album = "; ".join(audio.get("album", []))
        else:
            tags = getattr(audio, "tags", None)
            if tags:
                info.title = str(tags.get("title", ""))
                info.artist = str(tags.get("artist", ""))
                info.album = str(tags.get("album", ""))

        return info
    except Exception:
        return None


def write_tags(file_path: Path, title: str = "", artist: str = "", album: str = "") -> bool:
    try:
        ext = file_path.suffix.lower()

        if ext == ".mp3":
            audio = MutagenFile(str(file_path), easy=True)
            if audio is None:
                return False
            if title:
                audio["title"] = title
            if artist:
                audio["artist"] = artist
            if album:
                audio["album"] = album
            audio.save()
            return True

        elif ext == ".flac":
            audio = FLAC(str(file_path))
            if title:
                audio["title"] = title
            if artist:
                audio["artist"] = artist
            if album:
                audio["album"] = album
            audio.save()
            return True

        elif ext == ".m4a":
            audio = MP4(str(file_path))
            if title:
                audio["\xa9nam"] = [title]
            if artist:
                audio["\xa9ART"] = [artist]
            if album:
                audio["\xa9alb"] = [album]
            audio.save()
            return True

        else:
            audio = MutagenFile(str(file_path))
            if audio is None:
                return False
            if title:
                audio["title"] = title
            if artist:
                audio["artist"] = artist
            if album:
                audio["album"] = album
            audio.save()
            return True

    except Exception:
        return False
