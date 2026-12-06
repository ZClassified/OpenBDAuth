# modules/bdmv/version3.py
"""
Disc-Struktur Version 3 (Ultra HD Blu-ray, UHD-Plan Phase 4, Feldliste in Anhang A von docs/plaene/uhd.md).

Belegt durch die Dateien von tsMuxeR 2.7.0 mit --blu-ray-v3, gegengelesen mit libbluray (index_parse.c, mpls_parse.c,
clpi_parse.c) und auf dem Sony UBP-X700 abgespielt (Phase 0.5–0.7, Gegenprobe der Palette 2026-12-06):

- Alle Dateien tragen die Kennung 0300 statt 0200.
- index.bdmv: Erweiterung 3.1 (UHD-Disc-Info: Disc-Typ, 4K, Dynamikbereich).
- .mpls: UO-Maske 0000000f 40000000 in AppInfoPlayList und jedem PlayItem, Video 0x24 (HEVC) mit einem Byte
  Dynamikbereich/Farbraum, Erweiterung 3.5 (statische HDR-Metadaten) in jeder Playlist, auch bei SDR.
- .clpi des IG-Stroms: nur die Kennung (so auf Hardware geprüft).
"""

import struct
from dataclasses import dataclass
from typing import List, Optional, Tuple

INDEX_V3, MOVIE_OBJECT_V3, PLAYLIST_V3, CLIP_INFO_V3 = b"INDX0300", b"MOBJ0300", b"MPLS0300", b"HDMV0300"
CLIP_INFO_MAGICS = (b"HDMV0100", b"HDMV0200", CLIP_INFO_V3)

# tsMuxeR sperrt damit die Bedienung sekundärer Ströme (Bild-in-Bild); ohne sekundäre Ströme ohne Wirkung
UO_MASK_V3 = bytes.fromhex("0000000f40000000")

CODING_HEVC = 0x24
VIDEO_FORMAT_2160P = 8
DISC_TYPE_4K = 5                  # wie tsMuxeR bei 4K-Strömen (lief auf BD-RE 25)
HDR_FLAG_SDR, HDR_FLAG_HDR10 = 1, 2
DYNAMIC_RANGE_HDR10 = 1           # dynamic_range_type in der Erweiterung 3.5 (tsMuxeR schreibt 1 auch bei SDR)


@dataclass(frozen=True)
class UhdDisc:
    """Angaben der Disc für index.bdmv (Erweiterung 3.1). exist_4k: ein 2160p-Strom auf der Disc."""
    hdr10: bool = False
    exist_4k: bool = True


@dataclass(frozen=True)
class StaticHdr:
    """Statische HDR-Metadaten in den Einheiten der Erweiterung 3.5: Primärfarben (G, B, R) und Weißpunkt in
    0,00002, max. Helligkeit in cd/m², min. in 0,0001 cd/m², MaxCLL und MaxFALL in cd/m²."""
    green: Tuple[int, int]
    blue: Tuple[int, int]
    red: Tuple[int, int]
    white: Tuple[int, int]
    max_luminance: int
    min_luminance: int
    max_cll: int = 0
    max_fall: int = 0


@dataclass(frozen=True)
class ClipVideo:
    """Video eines Clips, wie es in Playlist-STN und Clip-Info steht: coding_type, Format/Bildrate, Byte mit
    Dynamikbereich (4 Bit) und Farbraum (4 Bit); hdr: Metadaten für die Erweiterung 3.5 (None = Nullen wie SDR)."""
    coding_type: int
    format_rate: int
    range_space: int
    hdr: Optional[StaticHdr] = None

    def stream_attributes_body(self) -> bytes:
        return bytes([self.coding_type, self.format_rate, self.range_space])


def extension_block(entries: List[Tuple[int, int, bytes]]) -> bytes:
    """ExtensionData wie von tsMuxeR: Länge, Start der Daten, Anzahl, je Eintrag ID1/ID2/Start/Länge, Daten.
    Adressen zählen ab dem Beginn des Blocks (Längenfeld eingeschlossen)."""
    header_len = 12 + 12 * len(entries)
    table, data = bytearray(), bytearray()
    for id1, id2, payload in entries:
        table += struct.pack(">HHII", id1, id2, header_len + len(data), len(payload))
        data += payload
    body = struct.pack(">I", header_len) + struct.pack(">I", len(entries)) + bytes(table) + bytes(data)
    return struct.pack(">I", len(body)) + body


def index_extension(disc: UhdDisc) -> bytes:
    """Erweiterung 3.1 von index.bdmv (Anhang A): disc_type, exist_4k_flag, hdr_flags."""
    info = bytes([(DISC_TYPE_4K << 4) | (1 if disc.exist_4k else 0), 0,
                  HDR_FLAG_HDR10 if disc.hdr10 else HDR_FLAG_SDR, 0, 0, 0, 0, 0])
    return extension_block([(3, 1, struct.pack(">I", len(info)) + info)])


def playlist_hdr_extension(hdr: Optional[StaticHdr]) -> bytes:
    """Erweiterung 3.5 einer Playlist (libbluray _parse_static_metadata): ein Eintrag, dynamic_range_type 1, Werte
    aus der SEI des Stroms; ohne Metadaten (SDR) alle Werte 0 wie bei tsMuxeR."""
    if hdr is None:
        values = bytes(24)
    else:
        values = struct.pack(">12H", *hdr.green, *hdr.blue, *hdr.red, *hdr.white, hdr.max_luminance,
                             hdr.min_luminance, hdr.max_cll, hdr.max_fall)
    entry = bytes([DYNAMIC_RANGE_HDR10 << 4, 0, 0, 0]) + values
    payload = struct.pack(">I", 4 + len(entry)) + bytes([1, 0, 0, 0]) + entry
    return extension_block([(3, 5, payload)])


def read_clip_video(clpi_path: str, video_pid: int = 0x1011) -> Optional[ClipVideo]:
    """Video-Attribute (coding_type, Format/Bildrate, Dynamikbereich/Farbraum) aus der ProgramInfo einer Clip-Info
    in Version 3; None, wenn die Datei fehlt, keine Version 3 ist oder den Strom nicht enthält."""
    try:
        with open(clpi_path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if data[:8] != CLIP_INFO_V3 or len(data) < 40:
        return None
    pos = struct.unpack(">I", data[12:16])[0]
    try:
        num_programs = data[pos + 5]
        pos += 6
        for _ in range(num_programs):
            num_streams = data[pos + 6]
            pos += 8
            for _ in range(num_streams):
                pid, length = struct.unpack(">H", data[pos:pos + 2])[0], data[pos + 2]
                attrs = data[pos + 3:pos + 3 + length]
                if pid == video_pid and len(attrs) >= 4 and attrs[0] == CODING_HEVC:
                    return ClipVideo(attrs[0], attrs[1], attrs[3])
                pos += 3 + length
    except (IndexError, struct.error):
        return None
    return None
