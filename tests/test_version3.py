"""
Disc-Struktur Version 3 (Ultra HD Blu-ray, UHD-Plan Phase 4): eigene Schreiber gegen die Bytes, die tsMuxeR 2.7.0 mit
--blu-ray-v3 schreibt (Anhang A; die Disc lief auf dem Sony UBP-X700). Blu-ray-Dateien bleiben unverändert.
"""

import os
import struct
import tempfile
import unittest

from modules.bdmv.index_generator import build_index_bdmv
from modules.bdmv.movie_object_generator import build_standard_movie_objects
from modules.bdmv.version3 import (
    ClipVideo, StaticHdr, UhdDisc, UO_MASK_V3, index_extension, playlist_hdr_extension, read_clip_video,
)
from modules.mpls.clpi_generator import build_igs_clpi
from modules.mpls.mpls_generator import build_menu_mpls, build_movie_mpls

# tsMuxeR, HDR10-Disc 2160p25: Erweiterung 3.1 aus index.bdmv und 3.5 aus der Playlist des Menü-Hintergrunds
# (Mastering P3-D65, 1000 / 0,0001 cd/m², MaxCLL/MaxFALL 0)
TSMUXER_INDEX_EXT = bytes.fromhex("00000020000000180000000100030001000000180000000c000000085100020000000000")
TSMUXER_PLAYLIST_EXT = bytes.fromhex(
    "00000038000000180000000100030005000000180000002400000020010000001000000033c286c41d4c0bb884d03e803d13404203e8"
    "000100000000")
P3_1000 = StaticHdr(green=(13250, 34500), blue=(7500, 3000), red=(34000, 16000), white=(15635, 16450),
                    max_luminance=1000, min_luminance=1)
HDR_BG = ClipVideo(0x24, 0x83, 0x12, P3_1000)        # HEVC, 2160p25, HDR10/BT.2020
SDR_BG = ClipVideo(0x24, 0x83, 0x00)                 # HEVC, 2160p25, SDR BT.709


def _u32(data, pos):
    return struct.unpack(">I", data[pos:pos + 4])[0]


class Extensions(unittest.TestCase):
    def test_index_extension_like_tsmuxer(self):
        self.assertEqual(index_extension(UhdDisc(hdr10=True)), TSMUXER_INDEX_EXT)

    def test_index_extension_sdr(self):
        ext = index_extension(UhdDisc(hdr10=False))
        self.assertEqual(ext[:-8], TSMUXER_INDEX_EXT[:-8])
        self.assertEqual(ext[-8:], bytes([0x51, 0, 1, 0, 0, 0, 0, 0]))     # hdr_flags 1 = SDR

    def test_playlist_extension_like_tsmuxer(self):
        self.assertEqual(playlist_hdr_extension(P3_1000), TSMUXER_PLAYLIST_EXT)

    def test_playlist_extension_sdr_is_zero(self):
        ext = playlist_hdr_extension(None)
        self.assertEqual(len(ext), len(TSMUXER_PLAYLIST_EXT))
        self.assertEqual(ext[:36], TSMUXER_PLAYLIST_EXT[:36])          # dynamic_range_type 1 wie bei tsMuxeR
        self.assertEqual(ext[36:], bytes(24))


class Index(unittest.TestCase):
    def test_uhd_index(self):
        data = build_index_bdmv(num_titles=1, uhd=UhdDisc(hdr10=True))
        self.assertEqual(data[:8], b"INDX0300")
        self.assertEqual(len(data), 156)
        self.assertEqual(_u32(data, 12), 0x78)
        self.assertEqual(data[0x78:], TSMUXER_INDEX_EXT)
        v2 = build_index_bdmv(num_titles=1)
        self.assertEqual(data[8:12] + data[16:0x78], v2[8:12] + v2[16:])   # sonst wie Blu-ray

    def test_bluray_index_unchanged(self):
        data = build_index_bdmv(num_titles=3)
        self.assertEqual(data[:8], b"INDX0200")
        self.assertEqual(_u32(data, 12), 0)
        self.assertEqual(len(data), 120 + 2 * 12)


class OtherFiles(unittest.TestCase):
    def test_movie_object(self):
        v2 = build_standard_movie_objects(num_titles=2)
        v3 = build_standard_movie_objects(num_titles=2, version3=True)
        self.assertEqual(v2[:8], b"MOBJ0200")
        self.assertEqual(v3, b"MOBJ0300" + v2[8:])

    def test_igs_clip_info(self):
        v2 = build_igs_clpi(100, duration_sec=30.0, fps=25.0)
        v3 = build_igs_clpi(100, duration_sec=30.0, fps=25.0, version3=True)
        self.assertEqual(v2[:8], b"HDMV0200")
        self.assertEqual(v3, b"HDMV0300" + v2[8:])


class MenuPlaylist(unittest.TestCase):
    def test_uhd_menu_playlist(self):
        data = build_menu_mpls(fps=25.0, uhd_video=HDR_BG)
        self.assertEqual(data[:8], b"MPLS0300")
        self.assertEqual(data[48:56], UO_MASK_V3)                          # AppInfoPlayList
        item = _u32(data, 8) + 4 + 2 + 4 + 2                                # erstes PlayItem (nach dem Längenfeld)
        self.assertEqual(data[item + 5:item + 9], b"M2TS")
        self.assertEqual(data[item + 20:item + 28], UO_MASK_V3)            # PlayItem
        self.assertIn(bytes([5, 0x24, 0x83, 0x12, 0, 0]), data)             # Video HEVC 2160p25 HDR10
        ext = _u32(data, 16)
        self.assertEqual(data[ext:], TSMUXER_PLAYLIST_EXT)

    def test_rest_like_bluray(self):
        """Außer Kennung, UO-Maske, Video-Attributen und Erweiterung ist die Playlist die der Blu-ray."""
        v2 = bytearray(build_menu_mpls(fps=25.0))
        v3 = build_menu_mpls(fps=25.0, uhd_video=SDR_BG)
        ext = _u32(v3, 16)
        self.assertEqual(ext, len(v2))
        v2[:8] = b"MPLS0300"
        v2[16:20] = struct.pack(">I", ext)
        v2[48:56] = UO_MASK_V3
        item = _u32(v2, 8) + 4 + 2 + 4 + 2
        v2[item + 20:item + 28] = UO_MASK_V3
        attr = v2.index(bytes([5, 0x1B]))
        v2[attr + 1:attr + 4] = bytes([0x24, 0x83, 0x00])
        self.assertEqual(bytes(v2), v3[:ext])
        self.assertEqual(v3[ext:], playlist_hdr_extension(None))

    def test_movie_playlist(self):
        data = build_movie_mpls(fps=25.0, audio_pid=0x1100, uhd_video=SDR_BG)
        self.assertEqual(data[:8], b"MPLS0300")
        self.assertEqual(data[_u32(data, 16):], playlist_hdr_extension(None))

    def test_bluray_playlists_unchanged(self):
        for data in (build_menu_mpls(), build_movie_mpls()):
            self.assertEqual(data[:8], b"MPLS0200")
            self.assertEqual(_u32(data, 16), 0)
            self.assertEqual(data[48:56], bytes(8))


def _clip_info_v3(video_attrs: bytes, magic=b"HDMV0300") -> bytes:
    """Clip-Info mit ProgramInfo wie von tsMuxeR (Video 0x1011, Ton 0x1100); andere Blöcke leer."""
    streams = (struct.pack(">HB", 0x1011, len(video_attrs)) + video_attrs
               + struct.pack(">HB", 0x1100, 5) + bytes([0x81, 0x31]) + b"deu")
    body = bytes([0, 1]) + struct.pack(">IHBB", 0, 0x0100, 2, 0) + streams
    program = struct.pack(">I", len(body)) + body
    header = magic + struct.pack(">IIIII", 40, 40, 40 + len(program), 40 + len(program), 0) + bytes(12)
    return header + program


class ReadClipVideo(unittest.TestCase):
    def read(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "00001.clpi")
            with open(path, "wb") as f:
                f.write(data)
            return read_clip_video(path)

    def test_hevc_hdr10(self):
        attrs = bytes([0x24, 0x83, 0x30, 0x12]) + bytes(17)                 # tsMuxeR: 21 Bytes
        self.assertEqual(self.read(_clip_info_v3(attrs)), ClipVideo(0x24, 0x83, 0x12))

    def test_not_version3_or_not_hevc(self):
        attrs = bytes([0x24, 0x83, 0x30, 0x00]) + bytes(17)
        self.assertIsNone(self.read(_clip_info_v3(attrs, magic=b"HDMV0200")))
        self.assertIsNone(self.read(_clip_info_v3(bytes([0x1B, 0x61, 0x30]) + bytes(18))))
        self.assertIsNone(read_clip_video("gibt_es_nicht.clpi"))


if __name__ == "__main__":
    unittest.main()
