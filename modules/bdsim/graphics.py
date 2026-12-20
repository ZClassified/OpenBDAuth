# modules/bdsim/graphics.py
"""
Bilder für den Disc-Simulator:
- Button-Grafiken aus dem IG-Menüstrom (RLE + Palette, BT.709 YCrCb -> RGBA)
- Standbilder aus Menü- und Film-Clips per ffmpeg (zwischengespeichert)

Über HDR10 (Ultra HD Blu-ray) liest der Player die Paletten als BT.2020/PQ (UHD-Plan Phase 5). Der Simulator rechnet
sie für den SDR-Bildschirm zurück: PQ → cd/m² → geteilt durch den Weißwert der Grafik → BT.709 → Gamma 2,4. Mit dem
Weißwert, mit dem OpenBDAuth umgerechnet hat (MaxCLL der Menü-Playlist), erscheinen die Farben wie entworfen;
hellere Grafik (Einstellung „Hell“) wird weiß. Standbilder aus PQ-Videos gehen durch dieselbe Rechnung als 3D-LUT,
Filmbilder mit weicher Schulter über dem Referenzweiß (203 cd/m², ITU-R BT.2408).
"""

import hashlib
import math
import os
import subprocess
import tempfile
from typing import Dict, List, Optional, Tuple

from modules.bdsim.disc import Composition, Disc, Playlist, NO_BUTTON, TICKS_PER_SECOND
from modules.igs.rle import decode_rle
from modules.external_tools import find_tool, FFMPEG, FFPROBE

TRANSPARENT = (0, 0, 0, 0)

PREVIEW_FILM_WHITE = 203          # cd/m², Referenzweiß für Filmbilder (ITU-R BT.2408)
_SHOULDER = 0.8                   # Filmbilder: darüber weich gegen Weiß
_GAMMA = 2.4
# Primärfarben BT.2020 → BT.709 in linearem Licht (Umkehrung von ITU-R BT.2087)
_M2020_TO_709 = ((1.6605, -0.5876, -0.0728),
                 (-0.1246, 1.1329, -0.0083),
                 (-0.0182, -0.1006, 1.1187))


def pq_decode(signal: float) -> float:
    """EOTF nach SMPTE ST 2084: Signal 0…1 → cd/m²."""
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    p = max(0.0, min(1.0, signal)) ** (1 / m2)
    return 10000.0 * (max(p - c1, 0.0) / (c2 - c3 * p)) ** (1 / m1)


def pq_rgb_to_sdr(r: float, g: float, b: float, white: float, shoulder: bool = False) -> Tuple[float, float, float]:
    """PQ-RGB BT.2020 (0…1) → SDR-RGB BT.709 (0…1, Gamma 2,4) mit white cd/m² als Weiß. Ohne Schulter wird
    alles über Weiß abgeschnitten (Grafik), mit Schulter läuft es weich gegen Weiß (Filmbilder)."""
    lin = [pq_decode(c) / white for c in (r, g, b)]
    out = []
    for row in _M2020_TO_709:
        v = max(0.0, sum(m * c for m, c in zip(row, lin)))
        if shoulder and v > _SHOULDER:
            v = _SHOULDER + (1 - _SHOULDER) * (1 - math.exp(-(v - _SHOULDER) / (1 - _SHOULDER)))
        out.append(min(1.0, v) ** (1 / _GAMMA))
    return tuple(out)


def ycrcb_hdr_to_rgba(y: int, cr: int, cb: int, t: int, white: float) -> Tuple[int, int, int, int]:
    """Palette über HDR10: Y'CbCr BT.2020nc (PQ, begrenzter Bereich) → RGBA für den SDR-Bildschirm."""
    yy, pb, pr = (y - 16) / 219.0, (cb - 128) / 224.0, (cr - 128) / 224.0
    r, b = yy + 1.4746 * pr, yy + 1.8814 * pb
    g = (yy - 0.2627 * r - 0.0593 * b) / 0.6780
    return tuple(int(round(255 * c)) for c in pq_rgb_to_sdr(r, g, b, white)) + (t,)


def ycrcb_to_rgba(y: int, cr: int, cb: int, t: int) -> Tuple[int, int, int, int]:
    """BT.709, Studio-Bereich (Y 16..235) -> RGBA 0..255."""
    yy = 1.164 * (y - 16)
    r = yy + 1.793 * (cr - 128)
    g = yy - 0.213 * (cb - 128) - 0.533 * (cr - 128)
    b = yy + 2.112 * (cb - 128)
    clamp = lambda v: max(0, min(255, int(round(v))))
    return clamp(r), clamp(g), clamp(b), t


def palette_rgba(comp: Composition, palette_id: int,
                 hdr_white: Optional[float] = None) -> List[Tuple[int, int, int, int]]:
    """Palette als RGBA; hdr_white: Menü über HDR10, Weiß der Grafik in cd/m² (sonst BT.709 wie Blu-ray)."""
    table = [TRANSPARENT] * 256
    for entry_id, y, cr, cb, t in comp.palettes.get(palette_id, []):
        table[entry_id] = ycrcb_hdr_to_rgba(y, cr, cb, t, hdr_white) if hdr_white else ycrcb_to_rgba(y, cr, cb, t)
    return table


def menu_hdr_white(playlist: Optional[Playlist]) -> Optional[float]:
    """Weiß der Menügrafik einer Playlist über HDR10: MaxCLL der Playlist (so schreibt es OpenBDAuth), sonst die
    Vorgabe für Buttons; None bei SDR-Video."""
    if playlist is None or not playlist.is_hdr10:
        return None
    from modules.igs.hdr_graphics import MENU_WHITE_DEFAULT
    return float(playlist.max_cll or MENU_WHITE_DEFAULT)


class ButtonImages:
    """Decodiert Button-Grafiken einer Composition als RGBA-Bytes und merkt sie sich."""

    def __init__(self, comp: Composition, hdr_white: Optional[float] = None):
        self.comp = comp
        self.hdr_white = hdr_white
        self._palettes: Dict[int, List[Tuple[int, int, int, int]]] = {}
        self._cache: Dict[Tuple[int, int], Optional[Tuple[int, int, bytes]]] = {}

    def rgba(self, object_id: int, palette_id: int) -> Optional[Tuple[int, int, bytes]]:
        """Gibt (Breite, Höhe, RGBA-Bytes) zurück oder None, wenn die Grafik fehlt oder defekt ist."""
        key = (object_id, palette_id)
        if key in self._cache:
            return self._cache[key]
        result = None
        obj = self.comp.objects.get(object_id)
        if obj is not None and object_id != NO_BUTTON:
            if palette_id not in self._palettes:
                self._palettes[palette_id] = palette_rgba(self.comp, palette_id, self.hdr_white)
            table = self._palettes[palette_id]
            try:
                pixels = decode_rle(obj.rle, obj.width, obj.height)
                data = bytearray(len(pixels) * 4)
                for i, idx in enumerate(pixels):
                    data[4 * i:4 * i + 4] = bytes(table[idx])
                result = (obj.width, obj.height, bytes(data))
            except (ValueError, IndexError):
                result = None
        self._cache[key] = result
        return result


# ─────────────────────────────── Standbilder ───────────────────────────────

def clip_position(disc: Disc, playlist: Playlist, mark: Optional[int]) -> Tuple[Optional[str], float]:
    """Clip-Datei und Sekunde im Clip für den Beginn einer Playlist oder einer Marke."""
    if not playlist.items:
        return None, 0.0
    item_index, offset = 0, 0
    if mark is not None and 0 <= mark < len(playlist.marks):
        m = playlist.marks[mark]
        if m.item_ref < len(playlist.items):
            item_index = m.item_ref
            offset = max(0, m.time - playlist.items[item_index].in_time)
    item = playlist.items[item_index]
    path = os.path.join(disc.bdmv_dir, "STREAM", f"{item.clip}.m2ts")
    return (path if os.path.exists(path) else None), offset / TICKS_PER_SECOND


def write_preview_lut(path: str, white: float, shoulder: bool, size: int = 33) -> str:
    """3D-LUT (.cube) für ffmpeg lut3d: PQ-RGB BT.2020 → SDR-RGB BT.709 (pq_rgb_to_sdr)."""
    steps = [i / (size - 1) for i in range(size)]
    lines = [f"LUT_3D_SIZE {size}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
    for b in steps:                      # .cube: Rot läuft am schnellsten
        for g in steps:
            for r in steps:
                lines.append("%.6f %.6f %.6f" % pq_rgb_to_sdr(r, g, b, white, shoulder))
    with open(path, "w", encoding="ascii") as f:
        f.write("\n".join(lines) + "\n")
    return path


_PQ_CACHE: Dict[str, bool] = {}


def is_pq_video(path: str) -> bool:
    """Ob das erste Video einer Datei PQ (HDR10) ist, per ffprobe; ohne ffprobe False."""
    if path in _PQ_CACHE:
        return _PQ_CACHE[path]
    ffprobe = find_tool(FFPROBE)
    result = False
    if ffprobe:
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        try:
            out = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                  "stream=color_transfer", "-of", "csv=p=0", path],
                                 capture_output=True, text=True, timeout=20, creationflags=flags).stdout
            result = "smpte2084" in out
        except (OSError, subprocess.SubprocessError):
            result = False
    _PQ_CACHE[path] = result
    return result


RAW_STREAM_EXTS = (".264", ".h264", ".avc", ".hevc", ".h265", ".265")


def extract_frame(m2ts_path: str, seconds: float, cache_dir: Optional[str] = None,
                  ffmpeg: Optional[str] = None, hdr_white: Optional[float] = None) -> Optional[str]:
    """Holt ein Standbild (PNG, 960×540) per ffmpeg; Ergebnis wird zwischengespeichert. None bei Fehlern.
    PQ-Videos (HDR10) werden für den SDR-Bildschirm umgerechnet: mit hdr_white (Menü-Hintergrund) genau
    zurück wie die Grafik, ohne (Filmbild) mit Referenzweiß 203 cd/m² und weicher Schulter."""
    try:
        stat = os.stat(m2ts_path)
    except OSError:
        return None
    cache_dir = os.path.abspath(cache_dir or os.path.join(tempfile.gettempdir(), "openbdauth_sim"))
    os.makedirs(cache_dir, exist_ok=True)
    key = hashlib.sha1(f"{os.path.abspath(m2ts_path)}|{stat.st_size}|{stat.st_mtime}|{seconds:.3f}|{hdr_white}"
                       .encode()).hexdigest()
    out = os.path.join(cache_dir, f"{key}.png")
    if os.path.exists(out):
        return out
    ffmpeg = ffmpeg or find_tool(FFMPEG)
    if ffmpeg is None:
        return None
    vf, cwd = "scale=960:540", None
    if is_pq_video(m2ts_path):
        white, shoulder = (hdr_white, False) if hdr_white else (PREVIEW_FILM_WHITE, True)
        lut = f"preview_{int(round(white))}{'_s' if shoulder else ''}.cube"
        if not os.path.exists(os.path.join(cache_dir, lut)):
            write_preview_lut(os.path.join(cache_dir, lut), white, shoulder)
        vf = (f"scale=960:540:in_color_matrix=bt2020:in_range=tv,format=gbrp16le,"
              f"lut3d=file={lut}:interp=tetrahedral,format=rgb24")
        cwd = cache_dir                  # Dateiname ohne Laufwerk und Backslashes im Filtergraphen
    seek = ["-ss", f"{max(0.0, seconds):.3f}"]
    source = ["-i", os.path.abspath(m2ts_path)]
    # Rohe Ströme (.264, .hevc aus Vorbereiten) haben keine Zeitstempel: Mit -ss vor -i liefert ffmpeg kein Bild
    # (Menü-Hintergrund schwarz, Issue #19). Dort hinter -i suchen, also von vorn dekodieren.
    raw = os.path.splitext(m2ts_path)[1].lower() in RAW_STREAM_EXTS
    cmd = [ffmpeg, "-loglevel", "error", "-y", *(source + seek if raw else seek + source),
           "-frames:v", "1", "-vf", vf, out]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, creationflags=flags,
                       cwd=cwd)
    except (OSError, subprocess.SubprocessError):
        return None
    return out if os.path.exists(out) and os.path.getsize(out) > 0 else None
