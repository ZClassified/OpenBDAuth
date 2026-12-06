"""
Disc-Simulator und Ultra HD Blu-ray (UHD-Plan Phase 7): Dateien der Version 3 lesen (UHD-Disc-Info, Video mit
Dynamikbereich, statische HDR-Metadaten), Versionen und Dynamikbereich prüfen, Grafik über HDR10 für den
SDR-Bildschirm zurückrechnen.
"""

import os
import tempfile
import unittest

from core.translations import tr
from modules.bdmv.index_generator import build_index_bdmv
from modules.bdmv.version3 import ClipVideo, StaticHdr, UhdDisc
from modules.bdsim.disc import Composition, Disc, read_index, read_playlist
from modules.bdsim.explore import _Collector, _check_uhd, Report
from modules.bdsim.graphics import (
    menu_hdr_white, palette_rgba, pq_decode, pq_rgb_to_sdr, write_preview_lut, ycrcb_hdr_to_rgba,
)
from modules.igs.hdr_graphics import graphics_to_pq_ycbcr, pq_encode
from modules.mpls.mpls_generator import build_menu_mpls, build_movie_mpls

HDR = StaticHdr((13250, 34500), (7500, 3000), (34000, 16000), (15635, 16450), 1000, 1, 300, 300)
HDR_BG = ClipVideo(0x24, 0x83, 0x12, HDR)
HDR_FILM = ClipVideo(0x24, 0x83, 0x12, StaticHdr((13250, 34500), (7500, 3000), (34000, 16000), (15635, 16450),
                                                 1000, 1))
SDR_FILM = ClipVideo(0x24, 0x83, 0x01)


def write(tmp, name, data):
    path = os.path.join(tmp, name)
    with open(path, "wb") as f:
        f.write(data)
    return path


class Reader(unittest.TestCase):
    def test_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            uhd = read_index(write(tmp, "index.bdmv", build_index_bdmv(2, uhd=UhdDisc(hdr10=True))))
            bd = read_index(write(tmp, "bd.bdmv", build_index_bdmv(2)))
        self.assertEqual((uhd.version, uhd.uhd.disc_type, uhd.uhd.exist_4k, uhd.uhd.hdr_flags), ("0300", 5, True, 2))
        self.assertEqual(len(uhd.titles), 2)
        self.assertEqual((bd.version, bd.uhd), ("0200", None))

    def test_playlists(self):
        with tempfile.TemporaryDirectory() as tmp:
            menu = read_playlist(write(tmp, "0.mpls", build_menu_mpls(fps=25.0, uhd_video=HDR_BG)), 0)
            film = read_playlist(write(tmp, "1.mpls", build_movie_mpls(fps=25.0, uhd_video=SDR_FILM)), 1)
            bd = read_playlist(write(tmp, "2.mpls", build_movie_mpls(fps=25.0)), 2)
        self.assertEqual(menu.version, "0300")
        self.assertEqual((menu.video.coding_type, menu.video.video_format, menu.video.dynamic_range,
                          menu.video.color_space), (0x24, 8, 1, 2))
        self.assertTrue(menu.is_hdr10)
        self.assertEqual(menu.max_cll, 300)
        self.assertEqual(menu_hdr_white(menu), 300.0)
        self.assertFalse(film.is_hdr10)
        self.assertIsNone(film.static_hdr)                      # tsMuxeR-Nullen bei SDR
        self.assertIsNone(menu_hdr_white(film))
        self.assertEqual((bd.version, bd.video.coding_type, bd.is_3d), ("0200", 0x1B, False))


def make_disc(tmp, index, playlists, menus=(0,), versions=None):
    pls = {i: read_playlist(write(tmp, f"{i}.mpls", data), i) for i, data in playlists.items()}
    comps = {i: Composition(1920, 1080, 1, 0, [], {}, {}) for i in menus}
    idx = read_index(write(tmp, "index.bdmv", index))
    if versions is None:
        versions = {"index.bdmv": idx.version, **{f"PLAYLIST/{i:05d}.mpls": p.version for i, p in pls.items()}}
    return Disc(tmp, idx, [], pls, comps, [], versions)


def findings(disc):
    report = Report(tv_3d=False)
    _check_uhd(disc, _Collector(report))
    return {(f.level, f.code) for f in report.findings}


class Checks(unittest.TestCase):
    def test_consistent_hdr_disc(self):
        with tempfile.TemporaryDirectory() as tmp:
            disc = make_disc(tmp, build_index_bdmv(1, uhd=UhdDisc(hdr10=True)),
                             {0: build_menu_mpls(fps=25.0, uhd_video=HDR_BG),
                              1: build_movie_mpls(fps=25.0, uhd_video=HDR_FILM)})
            self.assertEqual(findings(disc), set())

    def test_mixed_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            disc = make_disc(tmp, build_index_bdmv(1, uhd=UhdDisc(hdr10=True)),
                             {0: build_menu_mpls(fps=25.0, uhd_video=HDR_BG),
                              1: build_movie_mpls(fps=25.0, uhd_video=HDR_FILM)})
            disc.versions["CLIPINF/00002.clpi"] = "0200"
            self.assertIn(("fehler", "uhd_versionen"), findings(disc))

    def test_hevc_on_bluray(self):
        with tempfile.TemporaryDirectory() as tmp:
            disc = make_disc(tmp, build_index_bdmv(1), {1: build_movie_mpls(fps=25.0, uhd_video=SDR_FILM)},
                             menus=())
            self.assertEqual(findings(disc), {("fehler", "hevc_ohne_uhd"), ("fehler", "uhd_versionen")})

    def test_flags_and_range_switch(self):
        with tempfile.TemporaryDirectory() as tmp:
            disc = make_disc(tmp, build_index_bdmv(1, uhd=UhdDisc(hdr10=False)),
                             {0: build_menu_mpls(fps=25.0, uhd_video=ClipVideo(0x24, 0x83, 0x01)),
                              1: build_movie_mpls(fps=25.0, uhd_video=HDR_FILM)})
            self.assertEqual(findings(disc), {("warnung", "uhd_hdr_kennung"),
                                              ("hinweis", "uhd_dynamikbereich_wechselt")})
            self.assertTrue(tr("sim_uhd_range_switch"))


class Graphics(unittest.TestCase):
    def test_pq_roundtrip(self):
        for nits in (0.1, 100, 203, 1000, 10000):
            self.assertAlmostEqual(pq_decode(pq_encode(nits)), nits, delta=nits * 1e-6 + 1e-6)

    def test_palette_back_to_design(self):
        """Mit dem Weißwert der Umrechnung kommen die entworfenen Farben zurück (bis auf 8-Bit-Rundung)."""
        for rgb in ((255, 255, 255), (255, 215, 0), (128, 128, 128), (0, 0, 0)):
            back = ycrcb_hdr_to_rgba(*graphics_to_pq_ycbcr(*rgb, 300), 255, 300)
            for a, b in zip(rgb, back):
                self.assertLessEqual(abs(a - b), 3, (rgb, back))
        self.assertEqual(ycrcb_hdr_to_rgba(235, 128, 128, 255, 300), (255, 255, 255, 255))   # „Hell“: weiß

    def test_palette_rgba(self):
        comp = Composition(1920, 1080, 1, 0, [], {0: [(1, 152, 128, 128, 255)]}, {})
        self.assertEqual(palette_rgba(comp, 0, 300.0)[1][:3], (254, 254, 254))
        self.assertEqual(palette_rgba(comp, 0)[1][:3], (158, 158, 158))     # ohne HDR-Umrechnung: grau

    def test_film_shoulder(self):
        """Filmbilder: unter 80 % des Referenzweißes linear, Spitzlichter weich unter Weiß."""
        hi = pq_encode(1000)
        self.assertLess(pq_rgb_to_sdr(hi, hi, hi, 203, shoulder=True)[0], 1.0)
        self.assertEqual(pq_rgb_to_sdr(hi, hi, hi, 203)[0], 1.0)
        mid = pq_encode(100)
        self.assertAlmostEqual(pq_rgb_to_sdr(mid, mid, mid, 203, True)[0], pq_rgb_to_sdr(mid, mid, mid, 203)[0])

    def test_preview_lut(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(write_preview_lut(os.path.join(tmp, "p.cube"), 300, False, size=5)) as f:
                lines = f.read().splitlines()
        self.assertEqual(lines[0], "LUT_3D_SIZE 5")
        self.assertEqual(len(lines), 3 + 125)
        self.assertEqual(lines[3], "0.000000 0.000000 0.000000")
        self.assertEqual(lines[-1], "1.000000 1.000000 1.000000")


if __name__ == "__main__":
    unittest.main()
