"""
Ultra HD Blu-ray exportieren. Ohne Menü: Start-Knoten direkt auf den einzigen Film, tsMuxeR schreibt die ganze Disc in
Version 3 (--blu-ray-v3, HEVC-Spur). Mit Menü (UHD-Plan Phase 4): Hintergrund HEVC 2160p, alle eigenen Dateien in
Version 3 (Anhang A). Blu-ray-Projekte bleiben unverändert.
"""

import os
import shutil
import struct
import tempfile
import unittest

from core import preflight
from core.disc_adapter import build_export_plan
from core.disc_edit import add_film, starter_project
from core.meta_builder import MetaBuilder
from core.translations import tr
from modules.mux_engine import find_tsmuxer
from tests.prepare_util import make_hevc, needs_x265, setUpModule, tearDownModule  # noqa: F401


def uhd_project(video="film_2160p.hevc"):
    project = starter_project()
    project.settings.disc_type = "uhd"
    film = project.films[0]
    film.video_base, film.fps = video, 24000 / 1001
    film.video_details = {"width": 3840, "height": 2160, "fps": film.fps, "dynamic_range": "hdr10"}
    project.start_target = film.id
    project.menus = []
    return project


def uhd_menu_project(video="film_2160p.hevc"):
    """Startprojekt (Start → Hauptmenü → Film) als UHD-Disc; Menü-Hintergrund 2 s (kurze 4K-Kodierung)."""
    project = starter_project()
    project.settings.disc_type = "uhd"
    film = project.films[0]
    film.video_base, film.fps = video, 24000 / 1001
    film.video_details = {"width": 3840, "height": 2160, "fps": film.fps, "dynamic_range": "hdr10"}
    project.main_menu.background.duration = 2.0
    return project


def ig_palette_white(m2ts_path, pid=0x1400):
    """Höchstes Y der deckenden Einträge je PDS im IG-Strom (192-Byte-Pakete, PES über mehrere TS-Pakete)."""
    with open(m2ts_path, "rb") as f:
        data = f.read()
    payload = bytearray()
    for i in range(0, len(data), 192):
        pkt = data[i + 4:i + 192]
        if ((pkt[1] & 0x1F) << 8 | pkt[2]) != pid or not pkt[3] & 0x10:
            continue
        pos = 4 + (1 + pkt[4] if pkt[3] & 0x20 else 0)
        body = pkt[pos:]
        if pkt[1] & 0x40 and body[:3] == b"\x00\x00\x01":
            body = body[9 + body[8]:]
        payload += body
    whites, pos = [], 0
    while pos + 3 <= len(payload):
        seg_type, length = payload[pos], struct.unpack(">H", payload[pos + 1:pos + 3])[0]
        if seg_type == 0x14:
            seg = payload[pos + 3:pos + 3 + length]
            whites.append(max(seg[i + 1] for i in range(2, len(seg) - 4, 5) if seg[i + 4] == 255))
        pos += 3 + length
    return whites


def errors(project):
    return [i.message for i in preflight.run_preflight(project, check_files=False) if i.level == preflight.ERROR]


class Rules(unittest.TestCase):
    def test_without_menu_allowed(self):
        self.assertNotIn(tr("pf_uhd_not_ready"), errors(uhd_project()))

    def test_menu_and_several_films_allowed(self):
        project = uhd_menu_project()                                         # Start → Hauptmenü
        extra = add_film(project, "Extra", (700.0, 300.0))
        extra.video_base = "extra_2160p.hevc"
        extra.video_details = {"width": 3840, "height": 2160, "fps": extra.fps, "dynamic_range": "hdr10"}
        self.assertEqual(errors(project), [])

    def test_meta_file(self):
        state = build_export_plan(uhd_project()).project_state
        meta = MetaBuilder(state).generate_meta_content()
        self.assertTrue(meta.startswith("MUXOPT --no-pcr-on-video-pid --new-audio-pes --blu-ray-v3"))
        self.assertIn('V_MPEGH/ISO/HEVC, "film_2160p.hevc", fps=23.976', meta)
        self.assertNotIn("insertSEI", meta.splitlines()[1])

    def test_bluray_meta_unchanged(self):
        project = starter_project()
        project.films[0].video_base = "film.264"
        state = build_export_plan(project).project_state
        meta = MetaBuilder(state).generate_meta_content()
        self.assertTrue(meta.startswith("MUXOPT --no-pcr-on-video-pid --new-audio-pes --blu-ray "))
        self.assertIn("V_MPEG4/ISO/AVC", meta)


@needs_x265
@unittest.skipUnless(find_tsmuxer(), "tsMuxeR nicht gefunden")
class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="uhd_export_")
        cls.clip = os.path.join(cls.dir, "Film_2160p.hevc")
        make_hevc(cls.clip, seconds=1, size="3840x2160", colour="hdr10")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def export(self, fmt, project=None):
        from modules.disc_export import export_disc
        project = project or uhd_project(self.clip)
        out = os.path.join(self.dir, fmt)
        os.makedirs(out, exist_ok=True)
        project.settings.output_path, project.settings.export_format = out, fmt
        plan = build_export_plan(project)
        logs, self.ready = [], []
        ok, _msg = export_disc(plan.project_state, logs.append, lambda _r: None, plan.pages_specs,
                               on_disc_ready=self.ready.append)
        self.assertTrue(ok, "\n".join(logs[-15:]))
        return out, logs

    def test_folder_is_version_3(self):
        out, logs = self.export("folder")
        for rel, magic in (("index.bdmv", b"INDX0300"), ("MovieObject.bdmv", b"MOBJ0300"),
                           ("PLAYLIST/00000.mpls", b"MPLS0300"), ("CLIPINF/00000.clpi", b"HDMV0300")):
            with open(os.path.join(out, "BDMV", rel), "rb") as f:
                self.assertEqual(f.read(8), magic, rel)
        self.assertEqual(len(self.ready), 1)                                # Simulator prüft auch UHD (Phase 7)

    def test_folder_with_menu(self):
        """Menü auf einer UHD-Disc mit HDR10-Film: Film (tsMuxeR), Hintergrund (HEVC 2160p HDR10, tsMuxeR) und die
        eigenen Dateien (Menü-Playlist, IG-Clip, index, MovieObject) alle in Version 3, auch in BACKUP; Palette der
        Buttons mit Weiß bei 300 cd/m² (Phase 5)."""
        from modules.bdmv.version3 import ClipVideo, StaticHdr, UO_MASK_V3, playlist_hdr_extension, read_clip_video
        out, logs = self.export("menu", uhd_menu_project(self.clip))
        bdmv = os.path.join(out, "BDMV")
        for base in (bdmv, os.path.join(bdmv, "BACKUP")):
            for rel, magic in (("index.bdmv", b"INDX0300"), ("MovieObject.bdmv", b"MOBJ0300"),
                               ("PLAYLIST/00000.mpls", b"MPLS0300"), ("PLAYLIST/00001.mpls", b"MPLS0300"),
                               ("CLIPINF/00000.clpi", b"HDMV0300"), ("CLIPINF/00001.clpi", b"HDMV0300"),
                               ("CLIPINF/00002.clpi", b"HDMV0300")):
                with open(os.path.join(base, rel), "rb") as f:
                    self.assertEqual(f.read(8), magic, rel)
        background = read_clip_video(os.path.join(bdmv, "CLIPINF", "00001.clpi"))
        self.assertEqual(background, ClipVideo(0x24, 0x81, 0x12))           # HEVC 2160p23.976, HDR10 BT.2020
        with open(os.path.join(bdmv, "PLAYLIST", "00000.mpls"), "rb") as f:
            menu = f.read()
        self.assertEqual(menu[48:56], UO_MASK_V3)
        self.assertIn(b"00001M2TS", menu)                                   # Hintergrund
        self.assertIn(b"00002M2TS", menu)                                   # IG-Strom
        self.assertIn(bytes([5, 0x24, 0x81, 0x12]), menu)
        hdr = StaticHdr((13250, 34500), (7500, 3000), (34000, 16000), (15635, 16450), 1000, 1, 300, 300)
        self.assertEqual(menu[struct.unpack(">I", menu[16:20])[0]:], playlist_hdr_extension(hdr))
        self.assertEqual(max(ig_palette_white(os.path.join(bdmv, "STREAM", "00002.m2ts"))), 152)
        with open(os.path.join(bdmv, "index.bdmv"), "rb") as f:
            index = f.read()
        self.assertEqual(index[-8:-6], bytes([0x51, 0]))                    # 4K
        self.assertEqual(index[-6], 2)                                      # HDR10 (der Film)
        self.assertEqual(len(self.ready), 1)
        self.check_simulator(out)

    def check_simulator(self, out):
        """Phase 7: der Simulator liest die fertige UHD-Disc, spielt sie ohne Fehler und Warnungen durch und zeigt
        die Buttons in den entworfenen Farben (Weiß bei 300 cd/m² zurückgerechnet)."""
        from modules.bdsim.disc import load_disc
        from modules.bdsim.explore import describe_disc, explore
        from modules.bdsim.graphics import ButtonImages, menu_hdr_white
        disc = load_disc(out)
        self.assertTrue(disc.is_uhd)
        self.assertEqual(set(disc.versions.values()), {"0300"})
        report = explore(disc)
        self.assertTrue(report.ok, [f.text for f in report.findings])
        self.assertIn(tr("sim_uhd_disc", range="HDR10"), describe_disc(disc))
        white = menu_hdr_white(disc.playlists[0])
        self.assertEqual(white, 300.0)
        comp = disc.compositions[0]
        page = comp.pages[0]
        _w, _h, rgba = ButtonImages(comp, white).rgba(page.buttons()[0].normal[0], page.palette_id)
        opaque = [rgba[i:i + 3] for i in range(0, len(rgba), 4) if rgba[i + 3] == 255]
        self.assertGreaterEqual(max(max(px) for px in opaque), 250)

    def test_menu_bright(self):
        """„Hell“: Palette der Buttons wie bisher (BT.709, Weiß Y = 235), Hintergrund trotzdem HDR10."""
        project = uhd_menu_project(self.clip)
        project.settings.uhd_menu_bright = True
        out, _logs = self.export("bright", project)
        stream = os.path.join(out, "BDMV", "STREAM", "00002.m2ts")
        self.assertEqual(max(ig_palette_white(stream)), 235)

    def test_iso_written_by_tsmuxer(self):
        out, logs = self.export("iso")
        self.assertEqual([f for f in os.listdir(out) if f.endswith(".iso")], ["Untitled_Project.iso"])
        self.assertIn(tr("log_uhd_direct", "de"), logs)


if __name__ == "__main__":
    unittest.main()
