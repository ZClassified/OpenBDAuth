# core/media_length.py
"""
Längen der Mediendateien für die Längenprüfung (Issue #7, docs/plaene/filmlaenge.md Teil 0).

- Bild: Anzahl der Bilder (ffprobe zählt die Pakete, ohne zu decodieren). Die Sekunden ergeben sich erst mit der
  Bildrate des Films, die sich nachträglich noch ändern kann. Bei .m2ts reicht die Längenangabe der Datei.
- Ton: ffmpeg kopiert die Spur ins Leere und meldet die Zeit des letzten Pakets. Das stimmt auch bei Formaten mit
  wechselnder Datenrate (TrueHD, DTS-HD MA), bei denen die Längenangabe von ffprobe nur geschätzt ist.
- Untertitel: Anfang und Ende aus der Datei (.srt: Einträge, .sup: Zeitstempel der Segmente).

Die Werte stehen in einem Zwischenspeicher außerhalb des Projekts (LENGTHS), je Datei mit Größe und Änderungszeit.
Ändert sich die Datei, gilt der Wert nicht mehr. So überstehen sie Rückgängig und gelten für jedes Projekt, das die
Datei benutzt. Gemessen wird im Hintergrund (gui/studio/lengths.py); hier wird nur gelesen und gespeichert.
"""

import json
import os
import re
import struct
import subprocess
import threading
from typing import Dict, Optional, Tuple

VIDEO, AUDIO, SUBTITLE = "video", "audio", "subtitle"
MAX_ENTRIES = 1000          # ältere Einträge fallen aus der Datei
_DURATION_EXTENSIONS = (".m2ts", ".mts")


def file_signature(path: str) -> Optional[Tuple[int, float]]:
    try:
        st = os.stat(path)
    except (OSError, TypeError, ValueError):
        return None
    return st.st_size, round(st.st_mtime, 3)


def _key(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))


class LengthCache:
    """Gemessene Längen je Datei. Ein Eintrag gilt nur, solange Größe und Änderungszeit der Datei passen."""

    def __init__(self, file: Optional[str] = None):
        self.file = file
        self._entries: Dict[str, dict] = {}
        self._lock = threading.Lock()
        if file:
            self.load(file)

    def load(self, file: str):
        self.file = file
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        if isinstance(data, dict):
            with self._lock:
                self._entries = {k: v for k, v in data.items() if isinstance(v, dict)}

    def _save(self):
        if not self.file:
            return
        with self._lock:
            entries = dict(list(self._entries.items())[-MAX_ENTRIES:])
        try:
            os.makedirs(os.path.dirname(self.file), exist_ok=True)
            from core.safe_write import write_text
            write_text(self.file, json.dumps(entries))
        except OSError:
            pass      # ohne Zwischenspeicher wird beim nächsten Start neu gemessen

    def clear(self):
        with self._lock:
            self._entries.clear()

    def entry(self, path: Optional[str], kind: str) -> Optional[dict]:
        """Der gültige Eintrag der Datei oder None (nicht gemessen, Datei geändert oder nicht vorhanden)."""
        if not path:
            return None
        signature = file_signature(path)
        if signature is None:
            return None
        with self._lock:
            entry = self._entries.get(_key(path))
        if entry is None or entry.get("kind") != kind or (entry.get("size"), entry.get("mtime")) != signature:
            return None
        return entry

    def put(self, path: str, kind: str, signature: Tuple[int, float], **values):
        with self._lock:
            self._entries.pop(_key(path), None)          # ans Ende: zuletzt benutzt
            self._entries[_key(path)] = {"kind": kind, "size": signature[0], "mtime": signature[1], **values}
        self._save()

    # --- Abfragen der Prüfung ---------------------------------------------------
    def video_seconds(self, path: Optional[str], fps: float) -> Optional[float]:
        entry = self.entry(path, VIDEO)
        if entry is None:
            return None
        if "seconds" in entry:
            return float(entry["seconds"])
        return int(entry["frames"]) / fps if fps and fps > 0 else None

    def audio_seconds(self, path: Optional[str]) -> Optional[float]:
        entry = self.entry(path, AUDIO)
        return None if entry is None else float(entry["seconds"])

    def subtitle_span(self, path: Optional[str]) -> Optional[Tuple[float, float]]:
        """(Anfang des ersten, Ende des letzten Untertitels); (0, 0) bei einer leeren Datei."""
        entry = self.entry(path, SUBTITLE)
        return None if entry is None else (float(entry["first"]), float(entry["last"]))


LENGTHS = LengthCache()


# -------------------------------------------------------------------------
# Messen (blockiert: im Hintergrund aufrufen)
# -------------------------------------------------------------------------

def measure(path: str, kind: str, cache: LengthCache = LENGTHS, runner=None) -> bool:
    """Misst die Datei und speichert das Ergebnis. False, wenn sie sich nicht messen lässt."""
    signature = file_signature(path)
    if signature is None:
        return False
    try:
        if kind == VIDEO:
            values = _measure_video(path, runner)
        elif kind == AUDIO:
            values = _measure_audio(path, runner)
        else:
            values = subtitle_span_of(path)
    except (OSError, ValueError, subprocess.SubprocessError):
        values = None
    if values is None:
        return False
    if file_signature(path) != signature:       # während des Messens geändert
        return False
    cache.put(path, kind, signature, **values)
    return True


def _run(cmd, runner):
    if runner is not None:
        return runner(cmd)
    from modules.external_tools import NO_CONSOLE
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", **NO_CONSOLE).stdout


def _measure_video(path: str, runner=None) -> Optional[dict]:
    from modules.external_tools import tool_path, FFPROBE
    if path.lower().endswith(_DURATION_EXTENSIONS):
        out = _run([tool_path(FFPROBE), "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", path], runner)
        seconds = _first_float(out)
        return None if seconds is None else {"seconds": seconds}
    out = _run([tool_path(FFPROBE), "-v", "error", "-count_packets", "-select_streams", "v:0",
                "-show_entries", "stream=nb_read_packets", "-of", "default=noprint_wrappers=1:nokey=1", path], runner)
    match = re.search(r"\d+", out or "")
    if not match or int(match.group()) <= 0:
        return None
    return {"frames": int(match.group())}


def _measure_audio(path: str, runner=None) -> Optional[dict]:
    from modules.external_tools import tool_path, FFMPEG
    out = _run([tool_path(FFMPEG), "-hide_banner", "-nostats", "-v", "error", "-i", path, "-map", "0:a:0",
                "-c", "copy", "-f", "null", "-progress", "pipe:1", "-"], runner)
    times = re.findall(r"^out_time_us=(\d+)", out or "", re.MULTILINE)
    if not times or int(times[-1]) <= 0:
        return None
    return {"seconds": int(times[-1]) / 1_000_000}


def _first_float(text: str) -> Optional[float]:
    for line in (text or "").splitlines():
        try:
            value = float(line.strip())
        except ValueError:
            continue
        if value > 0:
            return value
    return None


def subtitle_span_of(path: str) -> Optional[dict]:
    if path.lower().endswith(".srt"):
        from modules.subtitles.srt_to_sup import parse_srt_file
        cues = parse_srt_file(path)
        if not cues:
            return {"first": 0.0, "last": 0.0}
        return {"first": min(c.start for c in cues), "last": max(c.end for c in cues)}
    if path.lower().endswith(".sup"):
        return sup_span(path)
    return None


def sup_span(path: str) -> Optional[dict]:
    """Kleinster und größter Zeitstempel (PTS, 90 kHz) der Segmente einer PGS-Datei. Gelesen werden nur die Köpfe."""
    first = last = None
    with open(path, "rb") as f:
        while True:
            head = f.read(13)
            if len(head) < 13:
                break
            if head[:2] != b"PG":
                return None if first is None else {"first": first, "last": last}
            pts = struct.unpack(">I", head[2:6])[0] / 90000
            first = pts if first is None else min(first, pts)
            last = pts if last is None else max(last, pts)
            f.seek(struct.unpack(">H", head[11:13])[0], os.SEEK_CUR)
    if first is None:
        return {"first": 0.0, "last": 0.0}
    return {"first": first, "last": last}
