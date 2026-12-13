# modules/subtitles/srt_to_sup.py
r"""
SRT-zu-PGS-Konverter (.sup).

Wandelt Text-Untertitel (.srt) in standardkonforme Blu-ray Presentation
Graphic Stream (PGS / SUP) Bitmaps um:
- Rendern mit Pillow in der Untertitel-Fläche des Films (1920x1080, 1280x720, 720x576, 720x480; ab v1.40.1)
- weiße Schrift mit schwarzer Kontur
- BT.709 YCbCrA Farbpalette mit Transparenz
- BD-ROM Part 3 konformes RLE-Packing (PCS, WDS, PDS, ODS, END)
- Position aus der SRT (v1.50.0-beta.8): {\an1}…{\an9} wie auf dem Ziffernblock ({\an8} = oben Mitte), auch die alte
  Form {\a6}; ohne Angabe gilt die Position am Film (Standard: unten in der Mitte)
- gleichzeitige Untertitel (z. B. Schild oben, Dialog unten) erscheinen zusammen, siehe build_timeline; eine solche
  Kette ist eine Epoche (v1.50.0-beta.11, Samsung BD-E5300), siehe build_sup_chain_bytes
- Bild-Untertitel statt Text, weil tsMuxeR unter Windows ohne FreeType gebaut ist und Textuntertitel nicht rendert
"""

import os
import re
import struct
from typing import Dict, List, NamedTuple, Tuple, Optional, Callable
from PIL import Image, ImageDraw, ImageFont

from modules.igs.rle import encode_rle

# BD-ROM Part 3 / PGS PCS frame_rate byte:
# 0x10 = 23.976fps, 0x20 = 24fps, 0x30 = 25fps,
# 0x40 = 29.97fps,  0x60 = 50fps, 0x70 = 59.94fps
_FPS_TO_PGS_RATE = {
    23.976: 0x10,
    24.0:   0x20,
    25.0:   0x30,
    29.97:  0x40,
    50.0:   0x60,
    59.94:  0x70,
}

def fps_to_pgs_rate_byte(fps: float) -> int:
    """Gibt den BD-ROM PGS PCS frame_rate_type Byte-Wert für die angegebene FPS zurück."""
    # Nächstliegende Bildrate wählen – 23.976 und 24.0 liegen nur 0.024 auseinander,
    # ein „erster Treffer innerhalb der Toleranz“ würde 24 fps als 23.976 einordnen.
    known_fps = min(_FPS_TO_PGS_RATE, key=lambda k: abs(fps - k))
    if abs(fps - known_fps) < 0.1:
        return _FPS_TO_PGS_RATE[known_fps]
    return 0x10  # Fallback: 23.976fps


def parse_timestamp_to_seconds(ts_str: str) -> float:
    """Konvertiert 'hh:mm:ss,mmm' oder 'hh:mm:ss.mmm' in Sekunden (float)."""
    ts_str = ts_str.strip().replace(",", ".")
    parts = ts_str.split(":")
    if len(parts) == 3:
        h = float(parts[0])
        m = float(parts[1])
        s = float(parts[2])
        return h * 3600.0 + m * 60.0 + s
    elif len(parts) == 2:
        m = float(parts[0])
        s = float(parts[1])
        return m * 60.0 + s
    return float(ts_str)


BOTTOM_CENTER = 2          # Ausrichtung wie auf dem Ziffernblock: 1–3 unten, 4–6 Mitte, 7–9 oben
TOP_CENTER = 8

# Alte SSA-Angabe {\a…}: 1–3 unten, +4 oben, +8 Mitte
_LEGACY_ALIGN = {1: 1, 2: 2, 3: 3, 5: 7, 6: 8, 7: 9, 9: 4, 10: 5, 11: 6}


class Cue(NamedTuple):
    start: float
    end: float
    text: str
    align: int = BOTTOM_CENTER


def parse_alignment(text: str, default: int = BOTTOM_CENTER) -> int:
    """Position aus den ASS-Angaben im SRT-Text; die erste gilt. Ohne Angabe default (Position des Films)."""
    for block in re.findall(r'\{[^}]*\}', text):
        match = re.search(r'\\an([1-9])(?!\d)', block)
        if match:
            return int(match.group(1))
        match = re.search(r'\\a(\d{1,2})(?!\d)', block)
        if match and int(match.group(1)) in _LEGACY_ALIGN:
            return _LEGACY_ALIGN[int(match.group(1))]
    return default


def parse_srt_file(srt_path: str, default_align: int = BOTTOM_CENTER) -> List[Cue]:
    """Liest eine .srt-Datei mit Encoding-Fallback ein. default_align: Position der Untertitel ohne eigene Angabe."""
    raw_content = None
    for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1"]:
        try:
            with open(srt_path, "r", encoding=enc) as f:
                raw_content = f.read()
            break
        except (UnicodeDecodeError, OSError):
            continue

    if raw_content is None:
        raise ValueError(f"Konnte Untertitel-Datei {srt_path} mit keinem unterstützten Zeichensatz lesen.")

    # Bereinigen von Windows-Zeilenumbrüchen
    raw_content = raw_content.replace("\r\n", "\n").replace("\r", "\n")

    # Regex für SRT-Blöcke:
    # 1. Ziffern
    # 2. Timecode --> Timecode
    # 3. Text
    pattern = re.compile(
        r'(?:^|\n+)(?:\d+)\s*\n'
        r'(\d{1,2}:\d{2}:\d{2}[,\.]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[,\.]\d{1,3})'
        r'[^\n]*\n'
        r'([\s\S]*?)(?=(?:\n+\d+\s*\n\d{1,2}:\d{2}:\d{2})|\Z)',
        re.MULTILINE
    )

    cues: List[Cue] = []
    for match in pattern.finditer(raw_content):
        start_str = match.group(1)
        end_str = match.group(2)
        text_str = match.group(3).strip()

        # HTML- / ASS-Tags entfernen (<i>, <b>, <font ...>, {...})
        clean_text = re.sub(r'<[^>]+>', '', text_str)
        clean_text = re.sub(r'\{[^}]+\}', '', clean_text)
        clean_text = clean_text.strip()

        if clean_text:
            start_sec = parse_timestamp_to_seconds(start_str)
            end_sec = parse_timestamp_to_seconds(end_str)
            if end_sec > start_sec:
                cues.append(Cue(start_sec, end_sec, clean_text, parse_alignment(text_str, default_align)))

    return cues


class Scene(NamedTuple):
    """Was von start bis end zu sehen ist: höchstens zwei Texte an verschiedenen Stellen."""
    start: float
    end: float
    texts: Tuple[Tuple[int, str], ...]      # (Ausrichtung, Text)
    clear: bool                             # am Ende ausblenden; False = die nächste Szene schließt an


MAX_OBJECTS = 2          # mehr Bilder gleichzeitig erlaubt PGS nicht
MIN_SCENE = 0.1          # kürzere Überschneidungen sind Ungenauigkeiten der SRT, kein gewollter zweiter Untertitel


def _place_texts(active: List[Cue]) -> Tuple[Tuple[int, str], ...]:
    """Gleichzeitige Untertitel nach Position zusammenfassen: gleiche Stelle = untereinander. Bei mehr als zwei
    Stellen bleiben oben und der Rest (unten in der Mitte)."""
    groups: Dict[int, List[str]] = {}
    for cue in active:
        groups.setdefault(cue.align, []).append(cue.text)
    if len(groups) > MAX_OBJECTS:
        groups = {}
        for cue in active:
            groups.setdefault(8 if cue.align >= 7 else BOTTOM_CENTER, []).append(cue.text)
    return tuple((align, "\n".join(texts)) for align, texts in groups.items())


def build_timeline(cues: List[Cue]) -> List[Scene]:
    """Untertitel in aufeinanderfolgende Szenen zerlegen. PGS kennt nur ein Bild zur Zeit: Überschneiden sich zwei
    Untertitel, würde sonst das Ausblenden des ersten den zweiten mit löschen."""
    scenes: List[Scene] = []
    cues = sorted(cues, key=lambda c: c.start)
    i = 0
    while i < len(cues):
        block, end = [cues[i]], cues[i].end             # zusammenhängender Block sich überschneidender Untertitel
        i += 1
        while i < len(cues) and cues[i].start < end:
            block.append(cues[i])
            end = max(end, cues[i].end)
            i += 1
        times = sorted({t for cue in block for t in (cue.start, cue.end)})
        block_scenes: List[Scene] = []
        for start, stop in zip(times, times[1:]):
            texts = _place_texts([c for c in block if c.start <= start and c.end >= stop])
            if block_scenes and (block_scenes[-1].texts == texts or stop - start < MIN_SCENE):
                block_scenes[-1] = block_scenes[-1]._replace(end=stop)
            else:
                block_scenes.append(Scene(start, stop, texts, False))
        block_scenes[-1] = block_scenes[-1]._replace(clear=True)
        scenes += block_scenes
    return scenes


def rgba_to_ycbcr_bt709(r: int, g: int, b: int, a: int) -> Tuple[int, int, int, int]:
    """Konvertiert RGBA nach ITU-R BT.709 YCbCrA für BD-ROM PGS."""
    if a == 0:
        return 0, 128, 128, 0
    y = int(0.2126 * r + 0.7152 * g + 0.0722 * b)
    cb = int(128 - 0.1146 * r - 0.3854 * g + 0.5000 * b)
    cr = int(128 + 0.5000 * r - 0.4542 * g - 0.0458 * b)
    return max(0, min(255, y)), max(0, min(255, cr)), max(0, min(255, cb)), a


def make_sup_segment(pts_90k: int, dts_90k: int, seg_type: int, payload: bytes) -> bytes:
    """Erzeugt ein einzelnes BD-ROM PGS Segment mit 'PG' Header."""
    header = b"PG" + struct.pack(">IIBH", pts_90k, dts_90k, seg_type, len(payload))
    return header + payload


MAX_ODS_PAYLOAD = 0xFFE4          # ein Segment fasst höchstens 64 KB (Wert wie BDSup2Sub)


def ods_payloads(object_id: int, img_w: int, img_h: int, rle_data: bytes, version: int = 0) -> List[bytes]:
    """Object Definition Segments eines Bilds. Schon drei volle Textzeilen brauchen mehr als 64 KB; dann verteilt sich
    das Bild auf mehrere Segmente (Sequence Descriptor: Bit 7 = erstes, Bit 6 = letztes). version zählt hoch, wenn
    dieselbe Objekt-ID in einer Epoche ein neues Bild bekommt."""
    data = (4 + len(rle_data)).to_bytes(3, "big") + struct.pack(">HH", img_w, img_h) + rle_data
    size = MAX_ODS_PAYLOAD - 4
    chunks = [data[i:i + size] for i in range(0, len(data), size)]
    return [struct.pack(">HBB", object_id, version & 0xFF, (0x80 if i == 0 else 0) | (0x40 if i == len(chunks) - 1 else 0)) + chunk
            for i, chunk in enumerate(chunks)]


def has_cjk(text: str) -> bool:
    """Prüft, ob der Text ostasiatische CJK-Zeichen (Japanisch, Chinesisch, Koreanisch) enthält."""
    for ch in text:
        cp = ord(ch)
        if (
            0x3000 <= cp <= 0x303F or  # CJK Symbols and Punctuation
            0x3040 <= cp <= 0x309F or  # Hiragana
            0x30A0 <= cp <= 0x30FF or  # Katakana
            0x31F0 <= cp <= 0x31FF or  # Katakana Phonetic Extensions
            0x4E00 <= cp <= 0x9FFF or  # CJK Unified Ideographs (Kanji)
            0x3400 <= cp <= 0x4DBF or  # CJK Unified Ideographs Extension A
            0xAC00 <= cp <= 0xD7AF or  # Hangul Syllables (Korean)
            0xFF00 <= cp <= 0xFFEF     # Halfwidth and Fullwidth Forms
        ):
            return True
    return False


def get_subtitle_font(text: str, font_size: int = 48) -> ImageFont.FreeTypeFont:
    """Mitgelieferte Untertitelschrift (Noto Sans); für CJK-Text eine passende Systemschrift."""
    from modules.fonts import load_subtitle_font
    return load_subtitle_font(font_size, needs_cjk=has_cjk(text))


# Untertitel-Fläche (v1.40.1): Größe im PCS je Videoformat, wie tsMuxeR (TextToPGSConverter::enlargeCrop), aber bei
# SD nach der Höhe. 1440×1080 hat die volle Fläche 1920×1080. Schrift und Abstand gelten für 1080 und werden mit der
# Höhe der Fläche skaliert (Plan docs/plaene/untertitel-aufloesung.md).
DEFAULT_CANVAS = (1920, 1080)
BASE_FONT_SIZE = 48
BASE_MARGIN = 70           # Abstand unten, bei Untertiteln oben auch oben
BASE_OUTLINE = 3
SIDE_MARGIN_SHARE = 0.05   # Text höchstens so breit, dass links und rechts je 5 % der Fläche frei bleiben


def pgs_canvas(width: int, height: int) -> Tuple[int, int]:
    """Untertitel-Fläche für ein Video: 1920×1080 (auch 1440×1080), 1280×720, 720×576 oder 720×480. Unbekannt
    (0×0) → 1920×1080 wie bis v1.40.0."""
    if not width or not height:
        return DEFAULT_CANVAS
    if width > 1280 or height > 720:
        return 1920, 1080
    if width > 720 or height == 720:
        return 1280, 720
    return (720, 576) if height > 480 else (720, 480)


def pgs_squeeze(width: int, height: int, sar: Optional[str]) -> float:
    """Waagerechter Faktor für den Text bei SD: Der Player zieht die 720 Pixel breite Fläche wie das Bild auf das
    Seitenverhältnis (z. B. SAR 64:45 bei 16:9 PAL). Damit die Schrift auf dem Fernseher nicht verzerrt ist, wird sie
    um 1/SAR gestaucht. HD hat quadratische Pixel auf der Fläche (1440×1080 liegt auf 1920×1080) → 1.0."""
    if (width, height) != pgs_canvas(width, height) or width != 720 or not sar:
        return 1.0
    try:
        num, den = (float(v) for v in str(sar).replace("/", ":").split(":", 1))
    except ValueError:
        return 1.0
    if num <= 0 or den <= 0:
        return 1.0
    return den / num


def read_sup_size(sup_path: str) -> Optional[Tuple[int, int]]:
    """video_width × video_height aus der ersten PCS (Segment 0x16) einer .sup-Datei; None, wenn nicht lesbar."""
    try:
        with open(sup_path, "rb") as f:
            data = f.read(64 * 1024)
    except OSError:
        return None
    pos = 0
    while pos + 13 <= len(data) and data[pos:pos + 2] == b"PG":
        seg_type = data[pos + 10]
        seg_len = struct.unpack(">H", data[pos + 11:pos + 13])[0]
        if seg_type == 0x16 and seg_len >= 4 and pos + 17 <= len(data):
            return struct.unpack(">HH", data[pos + 13:pos + 17])
        pos += 13 + seg_len
    return None


Pixels = List[Tuple[int, int, int, int]]


def render_text_pixels(
    text: str,
    font_size: int = 48,
    outline_size: int = 3,
    squeeze: float = 1.0,
    align: int = BOTTOM_CENTER
) -> Tuple[int, int, Pixels]:
    """
    Rendert mehrzeiligen Untertiteltext in ein transparentes RGBA-Bild und gibt (Breite, Höhe, Pixel) zurück, die
    Farben auf wenige Stufen gerundet. align: links- oder rechtsbündige Zeilen bei Ausrichtung links/rechts.
    squeeze < 1 staucht das Bild waagerecht (SD anamorph, siehe pgs_squeeze).
    """
    font = get_subtitle_font(text, font_size)

    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not lines:
        lines = [""]

    dummy_img = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    draw = ImageDraw.Draw(dummy_img)

    line_bboxes = [draw.textbbox((0, 0), line, font=font) for line in lines]
    text_w = max(b[2] - b[0] for b in line_bboxes)
    line_h = max(b[3] - b[1] for b in line_bboxes) + int(font_size * 0.28)
    total_h = line_h * len(lines)

    # Bildmaße mit Padding für Outline berechnen (auf 8 bzw. 2 Pixel ausgerichtet)
    pad = outline_size * 2 + 8
    img_w = ((text_w + pad * 2 + 7) // 8) * 8
    img_h = ((total_h + pad * 2 + 1) // 2) * 2

    img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    y_off = pad
    for line in lines:
        lb = draw.textbbox((0, 0), line, font=font)
        lw = lb[2] - lb[0]
        x_off = {1: pad, 0: img_w - pad - lw}.get(align % 3, (img_w - lw) // 2)

        # 1. Schwarze Kontur / Outline für optimalen Kontrast
        for dx in range(-outline_size, outline_size + 1):
            for dy in range(-outline_size, outline_size + 1):
                if dx * dx + dy * dy <= outline_size * outline_size:
                    draw.text((x_off + dx, y_off + dy), line, font=font, fill=(0, 0, 0, 255))

        # 2. Text in Reinweiß
        draw.text((x_off, y_off), line, font=font, fill=(255, 255, 255, 255))
        y_off += line_h

    if abs(squeeze - 1.0) > 0.001:
        img_w = max(8, ((int(round(img_w * squeeze)) + 7) // 8) * 8)
        img = img.resize((img_w, img_h), Image.LANCZOS)

    # RGBA-Pixel extrahieren
    if hasattr(img, "get_flattened_data"):
        raw_list = list(img.get_flattened_data())
        if raw_list and isinstance(raw_list[0], tuple):
            pixel_tuples = raw_list
        else:
            pixel_tuples = [
                (raw_list[i], raw_list[i+1], raw_list[i+2], raw_list[i+3])
                for i in range(0, len(raw_list), 4)
            ]
    else:
        pixel_tuples = list(img.getdata())

    # Pixel quantisieren: Alpha < 12 gilt als transparent
    # 16-Stufen Quantisierung für harmonisches Anti-Aliasing (max. ~32-64 Farben)
    def quantize_pixel(r: int, g: int, b: int, a: int) -> Tuple[int, int, int, int]:
        if a < 12:
            return 0, 0, 0, 0
        aq = min(255, ((a + 8) // 16) * 16)
        rq = min(255, ((r + 8) // 16) * 16)
        gq = min(255, ((g + 8) // 16) * 16)
        bq = min(255, ((b + 8) // 16) * 16)
        return rq, gq, bq, aq

    return img_w, img_h, [quantize_pixel(*p) for p in pixel_tuples]


def build_palette(images: List[Pixels], hdr_white: Optional[float] = None
                  ) -> Tuple[Dict[Tuple[int, int, int, int], int], bytes]:
    """
    Gemeinsame 8-Bit-PGS-Farbpalette aller Bilder einer Einblendung, mit vollständig transparentem Hintergrund:
    (Farbe → Eintrag, PDS-Einträge).
    hdr_white: Untertitel über HDR10 (UHD-Plan Phase 5) – Palette in BT.2020/PQ mit Weiß bei hdr_white cd/m²,
    begrenzter Bereich (modules.igs.hdr_graphics); None = BT.709 wie bisher.
    """
    # Einzigartige sichtbare Farben sammeln (maximal 254 sichtbare Farben)
    unique_visible = list({p for pixels in images for p in pixels if p != (0, 0, 0, 0)})
    # Sortieren nach Alpha und Helligkeit für eine deterministische Palette
    unique_visible.sort(key=lambda c: (c[3], 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]))
    unique_visible = unique_visible[:254]

    color_to_id = {(0, 0, 0, 0): 0}
    for idx, c in enumerate(unique_visible):
        color_to_id[c] = idx + 1

    # Palette aufbauen:
    # Eintrag 0 ist transparent (T=0), sonst erscheint ein schwarzer Kasten
    pds_entries = bytearray()
    pds_entries.extend(bytes([0, 0, 128, 128, 0]))

    for idx, (r, g, b, a) in enumerate(unique_visible):
        entry_id = idx + 1
        if hdr_white is None:
            y, cr, cb, _ = rgba_to_ycbcr_bt709(r, g, b, a)
        else:
            from modules.igs.hdr_graphics import graphics_to_pq_ycbcr
            y, cr, cb = graphics_to_pq_ycbcr(r, g, b, hdr_white)
        pds_entries.extend(bytes([entry_id, y, cr, cb, a]))

    return color_to_id, bytes(pds_entries)


def render_subtitle_image(
    text: str,
    font_size: int = 48,
    outline_size: int = 3,
    squeeze: float = 1.0,
    hdr_white: Optional[float] = None
) -> Tuple[int, int, bytes, bytes]:
    """Ein Text als (img_w, img_h, pds_payload_bytes, rle_data_bytes); siehe render_text_pixels und build_palette."""
    img_w, img_h, pixels = render_text_pixels(text, font_size, outline_size, squeeze)
    color_to_id, pds_entries = build_palette([pixels], hdr_white)
    return img_w, img_h, pds_entries, encode_rle([color_to_id.get(p, 0) for p in pixels], img_w, img_h)


def object_position(align: int, size: Tuple[int, int], canvas: Tuple[int, int], margin: int) -> Tuple[int, int]:
    """Linke obere Ecke eines Untertitel-Bilds, auf gerade Zahlen ausgerichtet. margin: Abstand oben und unten; links
    und rechts bleiben SIDE_MARGIN_SHARE der Breite frei."""
    (img_w, img_h), (canvas_w, canvas_h) = size, canvas
    side = int(canvas_w * SIDE_MARGIN_SHARE)
    x = {1: side, 0: canvas_w - img_w - side}.get(align % 3, (canvas_w - img_w) // 2)
    y = canvas_h - img_h - margin if align <= 3 else (canvas_h - img_h) // 2 if align <= 6 else margin
    y = min(y, canvas_h - img_h)
    return (max(0, x) // 2) * 2, (max(0, y) // 2) * 2


def _overlap(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _render_scene(texts, font_size: int, margin: int, canvas: Tuple[int, int], outline_size: int, squeeze: float
                  ) -> List[Tuple[int, Pixels, Tuple[int, int, int, int]]]:
    """Die Texte einer Szene als Bilder: [(Ausrichtung, Pixel, (x, y, Breite, Höhe))]."""
    canvas_w, canvas_h = canvas
    # Zu lange Zeilen: Schrift verkleinern, bis das Bild mit Rand auf die Fläche passt (ein Bild breiter als die
    # Fläche verwirft der Player)
    max_w = int(canvas_w * (1 - 2 * SIDE_MARGIN_SHARE))

    def render(items):
        placed = []
        for align, text in items:
            size = font_size
            while True:
                img_w, img_h, pixels = render_text_pixels(text, size, outline_size, squeeze, align)
                if (img_w <= max_w and img_h <= canvas_h) or size <= 12:
                    break
                size = max(12, int(size * 0.9))
            placed.append((align, pixels, (*object_position(align, (img_w, img_h), canvas, margin), img_w, img_h)))
        return placed

    placed = render(texts)
    if len(placed) > 1 and _overlap(placed[0][2], placed[1][2]):
        # Fenster dürfen sich nicht überschneiden: dann alles untereinander in die Mitte, oben nur, wenn beide oben sind
        align = TOP_CENTER if all(a >= 7 for a, _text in texts) else BOTTOM_CENTER
        placed = render(((align, "\n".join(text for _align, text in texts)),))
    return placed


def build_sup_cue_bytes(
    text: str,
    start_sec: float,
    end_sec: float,
    comp_num: int = 0,
    font_size: int = 48,
    bottom_margin: int = 70,
    fps: float = 23.976,
    canvas: Tuple[int, int] = DEFAULT_CANVAS,
    outline_size: int = BASE_OUTLINE,
    squeeze: float = 1.0,
    hdr_white: Optional[float] = None,
    align: int = BOTTOM_CENTER
) -> bytes:
    """Ein einzelner Untertitel mit Ein- und Ausblendung, siehe build_sup_scene_bytes."""
    return build_sup_scene_bytes(Scene(start_sec, end_sec, ((align, text),), True), comp_num, font_size,
                                 bottom_margin, fps, canvas, outline_size, squeeze, hdr_white)


def build_sup_scene_bytes(
    scene: Scene,
    comp_num: int = 0,
    font_size: int = 48,
    margin: int = 70,
    fps: float = 23.976,
    canvas: Tuple[int, int] = DEFAULT_CANVAS,
    outline_size: int = BASE_OUTLINE,
    squeeze: float = 1.0,
    hdr_white: Optional[float] = None
) -> bytes:
    """
    Erzeugt die kompletten Binärdaten für eine Einblendung (ein oder zwei Texte) und, wenn scene.clear, die
    anschließende Ausblendung im .sup Format. canvas ist die Untertitel-Fläche (pgs_canvas).
    """
    start_sec, end_sec = scene.start, scene.end
    start_pts = int(round(start_sec * 90000))
    end_pts = int(round(end_sec * 90000))
    canvas_w, canvas_h = canvas

    placed = _render_scene(scene.texts, font_size, margin, canvas, outline_size, squeeze)
    images = [pixels for _align, pixels, _rect in placed]
    rects = [rect for _align, _pixels, rect in placed]
    color_to_id, pds_bytes = build_palette(images, hdr_white)

    out = bytearray()

    # -------------------------------------------------------------------------
    # 1. DISPLAY SET: Untertitel anzeigen (start_pts)
    # -------------------------------------------------------------------------
    # PCS (Presentation Composition Segment, 0x16)
    pcs_payload = bytearray()
    pcs_payload.extend(struct.pack(">HH", canvas_w, canvas_h)) # Video Width, Height
    pcs_payload.append(fps_to_pgs_rate_byte(fps))      # Frame Rate: dynamisch aus Projekt-FPS
    pcs_payload.extend(struct.pack(">H", comp_num & 0xFFFF))
    pcs_payload.append(0x80) # Composition State: Epoch Start
    pcs_payload.append(0x00) # Palette update flag
    pcs_payload.append(0x00) # Palette ID
    pcs_payload.append(len(rects))    # Composition Objects (1 oder 2), jedes in seinem eigenen Fenster
    for n, (x, y, _w, _h) in enumerate(rects):
        pcs_payload.extend(struct.pack(">H", n)) # Object ID
        pcs_payload.append(n)    # Window ID
        pcs_payload.append(0)    # Cropped flag (False)
        pcs_payload.extend(struct.pack(">HH", x, y))
    out.extend(make_sup_segment(start_pts, start_pts, 0x16, pcs_payload))

    # WDS (Window Definition Segment, 0x17)
    wds_payload = bytearray()
    wds_payload.append(len(rects)) # Windows
    for n, rect in enumerate(rects):
        wds_payload.append(n) # Window ID
        wds_payload.extend(struct.pack(">HHHH", *rect))
    out.extend(make_sup_segment(start_pts, start_pts, 0x17, wds_payload))

    # PDS (Palette Definition Segment, 0x14)
    pds_payload = bytearray([0x00, 0x00]) + pds_bytes # Palette ID 0, Version 0
    out.extend(make_sup_segment(start_pts, start_pts, 0x14, pds_payload))

    # ODS (Object Definition Segment, 0x15)
    for n, (pixels, (_x, _y, img_w, img_h)) in enumerate(zip(images, rects)):
        rle_data = encode_rle([color_to_id.get(p, 0) for p in pixels], img_w, img_h)
        for payload in ods_payloads(n, img_w, img_h, rle_data):
            out.extend(make_sup_segment(start_pts, start_pts, 0x15, payload))

    # END (End of Display Set, 0x80)
    out.extend(make_sup_segment(start_pts, start_pts, 0x80, b""))
    if not scene.clear:          # die nächste Szene beginnt genau hier und ersetzt das Bild
        return bytes(out)

    # -------------------------------------------------------------------------
    # 2. CLEAR DISPLAY SET: Untertitel ausblenden (end_pts)
    # -------------------------------------------------------------------------
    clear_pcs = bytearray()
    clear_pcs.extend(struct.pack(">HH", canvas_w, canvas_h))
    clear_pcs.append(fps_to_pgs_rate_byte(fps))
    clear_pcs.extend(struct.pack(">H", (comp_num + 1) & 0xFFFF))
    clear_pcs.append(0x00) # Normal State
    clear_pcs.append(0x00) # Palette update flag
    clear_pcs.append(0x00) # Palette ID
    clear_pcs.append(0)    # 0 Objects -> CLEAR SCREEN!
    out.extend(make_sup_segment(end_pts, end_pts, 0x16, clear_pcs))

    clear_wds = bytearray([0x00]) # 0 Windows
    out.extend(make_sup_segment(end_pts, end_pts, 0x17, clear_wds))

    out.extend(make_sup_segment(end_pts, end_pts, 0x80, b""))

    return bytes(out)


def _pcs(canvas, fps, comp_num: int, state: int, objects) -> bytes:
    """Presentation Composition Segment ohne Kopf; objects: [(Objekt-ID, Fenster-ID, x, y)]."""
    pcs = bytearray(struct.pack(">HHBHBBBB", canvas[0], canvas[1], fps_to_pgs_rate_byte(fps), comp_num & 0xFFFF,
                                state, 0, 0, len(objects)))
    for object_id, window_id, x, y in objects:
        pcs += struct.pack(">HBBHH", object_id, window_id, 0, x, y)
    return bytes(pcs)


def _chains(scenes: List[Scene]) -> List[List[Scene]]:
    """Szenen bis einschließlich der nächsten mit clear: eine Kette sich überschneidender Untertitel."""
    chains, current = [], []
    for scene in scenes:
        current.append(scene)
        if scene.clear:
            chains.append(current)
            current = []
    if current:
        chains.append(current)
    return chains


def build_sup_chain_bytes(
    scenes: List[Scene],
    comp_num: int = 0,
    font_size: int = 48,
    margin: int = 70,
    fps: float = 23.976,
    canvas: Tuple[int, int] = DEFAULT_CANVAS,
    outline_size: int = BASE_OUTLINE,
    squeeze: float = 1.0,
    hdr_white: Optional[float] = None
) -> Optional[Tuple[bytes, int]]:
    """
    Sich überschneidende Untertitel (eine Kette aus build_timeline, z. B. Schild oben während des Dialogs unten) als
    EINE Epoche: feste Fenster oben und unten, eine gemeinsame Palette. Ein Bild an einem freien Platz kommt als
    Normal-Update dazu, ein Bild, das ein angezeigtes ersetzt, als Acquisition Point mit Palette und allen Bildern.
    Anlass (Issue #2): Der Samsung BD-E5300 übergeht jeden Epoch Start, auf den direkt der nächste folgt; so blieben
    Untertitel mit {\an8} unsichtbar. Geprüft mit TEST_DISC8 auf dem Samsung und eigenen Playern.
    Gibt (Daten, nächste Kompositionsnummer) zurück, oder None, wenn die Kette nicht in dieses Schema passt (zwei
    Bilder an derselben Stelle, Fenster überschneiden sich, mehr als 254 Farben); dann wie bisher je Szene.
    """
    rendered = [_render_scene(scene.texts, font_size, margin, canvas, outline_size, squeeze) for scene in scenes]
    slot_of = lambda align: 0 if align >= 7 else 1          # 0 = oben, 1 = unten/Mitte
    boxes: Dict[int, Tuple[int, int, int, int]] = {}
    for placed in rendered:
        slots = [slot_of(align) for align, _px, _rect in placed]
        if len(set(slots)) < len(slots):
            return None
        for slot, (_align, _px, (x, y, w, h)) in zip(slots, placed):
            b = boxes.get(slot)
            boxes[slot] = (x, y, x + w, y + h) if b is None else (min(b[0], x), min(b[1], y),
                                                                 max(b[2], x + w), max(b[3], y + h))
    windows = [(slot, b[0], b[1], b[2] - b[0], b[3] - b[1]) for slot, b in sorted(boxes.items())]
    if len(windows) > 1 and _overlap(windows[0][1:], windows[1][1:]):
        return None
    images = [px for placed in rendered for _align, px, _rect in placed]
    if len({p for px in images for p in px if p != (0, 0, 0, 0)}) > 254:
        return None
    color_to_id, pds_bytes = build_palette(images, hdr_white)
    wds = bytes([len(windows)]) + b"".join(struct.pack(">BHHHH", *w) for w in windows)
    pds = bytes([0x00, 0x00]) + pds_bytes

    out = bytearray()
    versions: Dict[int, int] = {}
    shown: Dict[int, tuple] = {}
    for i, (scene, placed) in enumerate(zip(scenes, rendered)):
        pts = int(round(scene.start * 90000))
        objects, new_ods, all_ods, replaced = [], [], [], False
        for align, px, (x, y, w, h) in placed:
            oid = slot_of(align)
            rle = encode_rle([color_to_id.get(p, 0) for p in px], w, h)
            key = (x, y, w, h, rle)
            if shown.get(oid) != key:                       # neues Bild für diesen Platz
                replaced = replaced or oid in versions
                versions[oid] = versions.get(oid, -1) + 1
                shown[oid] = key
                new_ods += ods_payloads(oid, w, h, rle, versions[oid])
            all_ods += ods_payloads(oid, w, h, rle, versions[oid])
            objects.append((oid, oid, x, y))
        # Epoch Start, Bild ersetzt → Acquisition Point (alles neu), sonst Normal (nur neue Bilder)
        state = 0x80 if i == 0 else 0x40 if replaced else 0x00
        out += make_sup_segment(pts, pts, 0x16, _pcs(canvas, fps, comp_num, state, objects))
        out += make_sup_segment(pts, pts, 0x17, wds)
        if state != 0x00:
            out += make_sup_segment(pts, pts, 0x14, pds)
        for payload in (all_ods if state == 0x40 else new_ods):
            out += make_sup_segment(pts, pts, 0x15, payload)
        out += make_sup_segment(pts, pts, 0x80, b"")
        comp_num += 1
    end_pts = int(round(scenes[-1].end * 90000))
    out += make_sup_segment(end_pts, end_pts, 0x16, _pcs(canvas, fps, comp_num, 0x00, []))
    out += make_sup_segment(end_pts, end_pts, 0x17, wds)
    out += make_sup_segment(end_pts, end_pts, 0x80, b"")
    return bytes(out), comp_num + 1


def convert_srt_to_sup(
    srt_path: str,
    sup_path: str,
    fps: float = 23.976,
    font_size: Optional[int] = None,
    log_callback: Optional[Callable[[str], None]] = None,
    video_size: Optional[Tuple[int, int]] = None,
    sar: Optional[str] = None,
    hdr_white: Optional[float] = None,
    align: int = BOTTOM_CENTER
) -> str:
    """
    Konvertiert eine .srt-Datei vollständig in eine normgerechte .sup (PGS) Datei.
    hdr_white: Film in HDR10 – Untertitel mit Weiß bei hdr_white cd/m² (UHD-Plan Phase 5); None = wie bisher.
    video_size (Breite, Höhe des Films) bestimmt die Untertitel-Fläche (pgs_canvas), sar bei SD die Stauchung der
    Schrift. Ohne video_size wie bis v1.40.0: 1920×1080. font_size gilt für die Fläche; ohne Angabe 48 px bei 1080,
    mit der Höhe skaliert.
    align: Position der Untertitel ohne eigene Angabe in der SRT (Einstellung am Film).
    """
    width, height = video_size or (0, 0)
    canvas = pgs_canvas(width, height)
    scale = canvas[1] / 1080
    if font_size is None:
        font_size = max(12, round(BASE_FONT_SIZE * scale))
    margin = round(BASE_MARGIN * scale)
    outline_size = max(1, round(BASE_OUTLINE * scale))
    squeeze = pgs_squeeze(width, height, sar)
    if log_callback:
        log_callback(f"Parse SRT: {os.path.basename(srt_path)}...")

    cues = parse_srt_file(srt_path, align)
    if not cues:
        # Erzeuge leere aber valide SUP-Datei, falls keine Cues vorhanden sind
        with open(sup_path, "wb") as f:
            pass
        return sup_path

    if log_callback:
        log_callback(f"Rendere {len(cues)} Untertitel nach BD-ROM PGS (.sup)...")

    os.makedirs(os.path.dirname(os.path.abspath(sup_path)), exist_ok=True)
    style = dict(font_size=font_size, margin=margin, fps=fps, canvas=canvas, outline_size=outline_size,
                 squeeze=squeeze, hdr_white=hdr_white)
    comp_num = 0
    with open(sup_path, "wb") as f_out:
        for chain in _chains(build_timeline(cues)):
            result = build_sup_chain_bytes(chain, comp_num, **style) if len(chain) > 1 else None
            if result is not None:
                data, comp_num = result
                f_out.write(data)
                continue
            for scene in chain:
                f_out.write(build_sup_scene_bytes(scene, comp_num=comp_num & 0xFFFF, **style))
                comp_num += 2

    if log_callback:
        log_callback(f"✓ PGS-Untertitel erfolgreich erstellt: {os.path.basename(sup_path)} ({len(cues)} Einträge)")

    return sup_path
