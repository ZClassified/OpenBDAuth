# modules/igs/hdr_graphics.py
"""
Grafik über HDR10 (UHD-Plan Phase 5): Menü-Buttons (IG), Untertitel (PG) und SDR-Hintergründe auf einer HDR10-Disc.

Über HDR-Video liest der Player die Paletten von IG und PG als BT.2020/PQ, ohne etwas umzurechnen (Phase 0.7, Sony
UBP-X700): Weiß mit Y = 235 erscheint dann mit 750–1000 cd/m². OpenBDAuth rechnet deshalb selbst um, mit einem
festen Weißwert für Grafik:

    RGB (8 Bit, Gamma 2,4 wie BT.1886) → linear × Weißwert in cd/m² → Primärfarben BT.709 → BT.2020 → PQ (ST 2084)
    → Y'CbCr BT.2020nc, begrenzter Bereich (Y 16…235, C 16…240)

Belegt auf dem X700 (Gegenprobe 2026-12-06): Buttons in 300 cd/m² wirkten am besten, Untertitel in 203 oder 300 cd/m²
(Vorgabe 203). Weiß 100 / 203 / 300 cd/m² ergibt Y = 127 / 143 / 152.
"""

import os
from dataclasses import dataclass
from typing import Optional, Tuple

MENU_WHITE_DEFAULT = 300          # cd/m², Buttons und Hintergrund (Gegenprobe 2026-12-06)
SUBTITLE_WHITE_DEFAULT = 203      # cd/m², Vorgabe der Untertitel (ITU-R BT.2408, Gegenprobe 2026-12-06)
SUBTITLE_WHITE_RANGE = (100, 400)

# Primärfarben BT.709 → BT.2020 in linearem Licht (ITU-R BT.2087)
_M709_TO_2020 = ((0.6274, 0.3293, 0.0433),
                 (0.0691, 0.9195, 0.0114),
                 (0.0164, 0.0880, 0.8956))
_GAMMA = 2.4

# Statische HDR-Metadaten des Menü-Hintergrunds: Mastering-Display P3-D65 1000 / 0,0001 cd/m² wie die Testdiscs,
# MaxCLL/MaxFALL = Weißwert (heller wird Grafik nicht)
MASTER_DISPLAY_P3 = "G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)"


@dataclass(frozen=True)
class HdrGraphics:
    """Grafik auf einer HDR10-Disc. menu_white: Weiß der Buttons in cd/m², None = „Hell“ (Palette wie bei SDR, nicht
    umgerechnet). background_white: Weiß eines SDR-Hintergrunds (Bild oder Video). subtitle_white: Untertitel."""
    menu_white: Optional[int] = MENU_WHITE_DEFAULT
    background_white: int = MENU_WHITE_DEFAULT
    subtitle_white: int = SUBTITLE_WHITE_DEFAULT


def pq_encode(nits: float) -> float:
    """Inverse EOTF nach SMPTE ST 2084: cd/m² → Signal 0…1."""
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    y = min(max(nits, 0.0), 10000.0) / 10000.0
    p = y ** m1
    return ((c1 + c2 * p) / (1 + c3 * p)) ** m2


def sdr_to_pq_rgb(r: float, g: float, b: float, white: float) -> Tuple[float, float, float]:
    """SDR-RGB (0…1, Gamma 2,4, BT.709) → PQ-RGB (0…1, BT.2020) mit Weiß bei white cd/m²."""
    lin = [max(0.0, c) ** _GAMMA for c in (r, g, b)]
    return tuple(pq_encode(white * sum(m * c for m, c in zip(row, lin))) for row in _M709_TO_2020)


def graphics_to_pq_ycbcr(r: int, g: int, b: int, white: float) -> Tuple[int, int, int]:
    """8-Bit-Grafikfarbe → (Y, Cr, Cb) für eine Palette über HDR10 (8 Bit, begrenzter Bereich, BT.2020nc)."""
    rp, gp, bp = sdr_to_pq_rgb(r / 255.0, g / 255.0, b / 255.0, white)
    y = 0.2627 * rp + 0.6780 * gp + 0.0593 * bp
    cb, cr = (bp - y) / 1.8814, (rp - y) / 1.4746

    def q(v, lo, hi):
        return max(lo, min(hi, int(round(v))))
    return q(16 + 219 * y, 16, 235), q(128 + 224 * cr, 16, 240), q(128 + 224 * cb, 16, 240)


def write_cube_lut(path: str, white: float, size: int = 65) -> str:
    """3D-LUT (.cube) für ffmpeg lut3d: SDR-RGB BT.709 → PQ-RGB BT.2020 mit Weiß bei white cd/m². Die Werte sind
    im Signal (Gamma bzw. PQ) gleichmäßig verteilt, deshalb reicht eine Interpolation über 65 Stützstellen."""
    steps = [i / (size - 1) for i in range(size)]
    lin = [s ** _GAMMA for s in steps]
    (a0, a1, a2), (b0, b1, b2), (c0, c1, c2) = _M709_TO_2020
    lines = [f"LUT_3D_SIZE {size}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
    for bi in range(size):                     # .cube: Rot läuft am schnellsten
        lb = lin[bi]
        for gi in range(size):
            lg = lin[gi]
            for ri in range(size):
                lr = lin[ri]
                lines.append("%.6f %.6f %.6f" % (pq_encode(white * (a0 * lr + a1 * lg + a2 * lb)),
                                                 pq_encode(white * (b0 * lr + b1 * lg + b2 * lb)),
                                                 pq_encode(white * (c0 * lr + c1 * lg + c2 * lb))))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="ascii") as f:
        f.write("\n".join(lines) + "\n")
    return path


def x265_hdr10_params(white: float) -> list:
    """x265-Zusätze für einen HDR10-Hintergrund aus SDR-Grafik (Kennzeichnung, Mastering-Display, MaxCLL/MaxFALL)."""
    nits = int(round(white))
    return ["colorprim=bt2020", "transfer=smpte2084", "colormatrix=bt2020nc", "hdr10=1", "hdr10-opt=1",
            f"master-display={MASTER_DISPLAY_P3}", f"max-cll={nits},{nits}"]
