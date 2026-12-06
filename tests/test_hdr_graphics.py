"""
Grafik über HDR10 (UHD-Plan Phase 5): Paletten von Buttons (IG) und Untertiteln (PG) und SDR-Hintergründe werden nach
BT.2020/PQ umgerechnet, mit den Weißwerten aus der Gegenprobe auf dem Sony UBP-X700 (Buttons 300, Untertitel 203
cd/m²). Ohne HDR10-Film und auf Blu-ray bleibt alles wie bisher.
"""

import os
import struct
import tempfile
import unittest

from core.disc_adapter import build_export_plan, hdr_graphics
from core.disc_edit import add_film, starter_project
from core.meta_builder import MetaBuilder
from modules.igs.hdr_graphics import (
    HdrGraphics, MENU_WHITE_DEFAULT, SUBTITLE_WHITE_DEFAULT, graphics_to_pq_ycbcr, pq_encode, write_cube_lut,
)
from modules.igs.palette import PaletteBuilder, rgba_to_ycrcba
from modules.subtitles.srt_to_sup import convert_srt_to_sup


def pds_entries(sup: bytes):
    """Alle Paletteneinträge (id, Y, Cr, Cb, T) aus den PDS einer .sup-Datei."""
    entries, pos = [], 0
    while pos + 13 <= len(sup) and sup[pos:pos + 2] == b"PG":
        seg_type, length = sup[pos + 10], struct.unpack(">H", sup[pos + 11:pos + 13])[0]
        payload = sup[pos + 13:pos + 13 + length]
        if seg_type == 0x14:
            entries += [tuple(payload[i:i + 5]) for i in range(2, len(payload) - 4, 5)]
        pos += 13 + length
    return entries


class Conversion(unittest.TestCase):
    def test_pq_reference_points(self):
        self.assertAlmostEqual(pq_encode(100), 0.5081, places=3)
        self.assertAlmostEqual(pq_encode(1000), 0.7518, places=3)
        self.assertAlmostEqual(pq_encode(10000), 1.0, places=6)
        self.assertEqual(pq_encode(0), pq_encode(-5))

    def test_white_values_from_hardware_test(self):
        """Weiß 100 / 203 / 300 cd/m² → Y = 127 / 143 / 152 (Gegenprobe 2026-12-06, X700)."""
        for white, y in ((100, 127), (203, 143), (300, 152)):
            self.assertEqual(graphics_to_pq_ycbcr(255, 255, 255, white), (y, 128, 128))
        self.assertEqual(graphics_to_pq_ycbcr(0, 0, 0, 300), (16, 128, 128))

    def test_colours_stay_in_range_and_hue(self):
        y, cr, cb = graphics_to_pq_ycbcr(255, 215, 0, 300)                # Gold der ausgewählten Buttons
        self.assertEqual((y, cr, cb), (142, 133, 103))
        for rgb in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
            y, cr, cb = graphics_to_pq_ycbcr(*rgb, 300)
            self.assertTrue(16 <= y <= 235 and 16 <= cr <= 240 and 16 <= cb <= 240)

    def test_cube_lut(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_cube_lut(os.path.join(tmp, "x.cube"), 300, size=5)
            with open(path) as f:
                lines = f.read().splitlines()
        self.assertEqual(lines[0], "LUT_3D_SIZE 5")
        self.assertEqual(len(lines), 3 + 5 ** 3)
        self.assertEqual(lines[3], " ".join(["%.6f" % pq_encode(0)] * 3))  # Schwarz (PQ von 0 ist knapp über 0)
        white = [float(v) for v in lines[-1].split()]
        for v in white:
            self.assertAlmostEqual(v, pq_encode(300), places=4)


class Palettes(unittest.TestCase):
    def test_ig_palette(self):
        sdr, hdr = PaletteBuilder(), PaletteBuilder(hdr_white=300)
        i, j = sdr.get_color_index(255, 255, 255, 255), hdr.get_color_index(255, 255, 255, 255)
        self.assertEqual(sdr.palette.entries[i], rgba_to_ycrcba(255, 255, 255, 255))
        self.assertEqual(hdr.palette.entries[j], (152, 128, 128, 255))
        self.assertEqual(hdr.get_color_index(0, 0, 0, 0), 0)                # transparent bleibt Index 0

    def test_pg_palette(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = os.path.join(tmp, "a.srt")
            with open(srt, "w", encoding="utf-8") as f:
                f.write("1\n00:00:01,000 --> 00:00:02,000\nWeiß\n\n")
            for white, top in ((None, 254), (203, 143), (300, 152)):     # SDR wie bisher (voller Bereich)
                sup = os.path.join(tmp, f"a_{white}.sup")
                convert_srt_to_sup(srt, sup, fps=25.0, hdr_white=white)
                with open(sup, "rb") as f:
                    entries = pds_entries(f.read())
                opaque = [e for e in entries if e[4] == 255]
                self.assertEqual(max(e[1] for e in opaque), top, white)


def uhd_project(hdr=True, bright=False, nits=SUBTITLE_WHITE_DEFAULT):
    project = starter_project()
    project.settings.disc_type = "uhd"
    project.settings.uhd_menu_bright, project.settings.uhd_subtitle_nits = bright, nits
    film = project.films[0]
    film.video_base, film.fps = "film_2160p.hevc", 25.0
    film.video_details = {"width": 3840, "height": 2160, "fps": 25.0, "dynamic_range": "hdr10" if hdr else "sdr709"}
    return project


class Settings(unittest.TestCase):
    def test_hdr10_disc(self):
        self.assertEqual(hdr_graphics(uhd_project()),
                         HdrGraphics(MENU_WHITE_DEFAULT, MENU_WHITE_DEFAULT, SUBTITLE_WHITE_DEFAULT))
        self.assertIsNone(hdr_graphics(uhd_project(bright=True)).menu_white)          # „Hell“
        self.assertEqual(hdr_graphics(uhd_project(nits=300)).subtitle_white, 300)
        self.assertEqual(hdr_graphics(uhd_project(nits=5000)).subtitle_white, 400)     # begrenzt

    def test_no_hdr(self):
        self.assertIsNone(hdr_graphics(uhd_project(hdr=False)))
        project = uhd_project()
        project.settings.disc_type = "bluray"
        self.assertIsNone(hdr_graphics(project))

    def test_in_export_state(self):
        self.assertEqual(build_export_plan(uhd_project()).project_state.hdr_graphics.menu_white, 300)

    def test_saved_with_project(self):
        from core.disc_model import DiscProject
        loaded = DiscProject.from_dict(uhd_project(bright=True, nits=250).to_dict())
        self.assertTrue(loaded.settings.uhd_menu_bright)
        self.assertEqual(loaded.settings.uhd_subtitle_nits, 250)
        data = uhd_project().to_dict()
        for key in ("uhd_menu_bright", "uhd_subtitle_nits"):                # Projekte von vor Phase 5
            del data["settings"][key]
        self.assertEqual(DiscProject.from_dict(data).settings.uhd_subtitle_nits, SUBTITLE_WHITE_DEFAULT)


class SubtitlesInMeta(unittest.TestCase):
    def test_srt_of_hdr_film_converted(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = os.path.join(tmp, "film.srt")
            with open(srt, "w", encoding="utf-8") as f:
                f.write("1\n00:00:01,000 --> 00:00:02,000\nWeiß\n\n")
            project = uhd_project()
            extra = add_film(project, "SDR", (700.0, 300.0))
            extra.video_base, extra.fps = "extra.264", 25.0
            extra.video_details = {"width": 1920, "height": 1080, "fps": 25.0}
            state = build_export_plan(project).project_state
            builder = MetaBuilder(state)
            hdr_sup = builder._ensure_sup_path(srt, lang="deu", sup_dir=tmp, title=state.titles[0])
            sdr_sup = builder._ensure_sup_path(srt, lang="deu", sup_dir=tmp, title=state.titles[1])
            self.assertIn("_hdr203", hdr_sup)
            self.assertNotIn("_hdr", sdr_sup)
            with open(hdr_sup, "rb") as f:
                self.assertEqual(max(e[1] for e in pds_entries(f.read()) if e[4] == 255), 143)


if __name__ == "__main__":
    unittest.main()
