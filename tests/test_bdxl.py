"""UHD-Plan, Phase 6 – BDXL ohne Hardware: Disc-Größe BD-100 (nur UHD), Vorschlag der kleinsten passenden Disc,
BDXL-Rohling erkennen, ISO als Ultra HD erkennen, Restzeit beim Brennen und Prüfen."""

import os
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.disc_model import (DISC_BLURAY, DISC_SIZE_BYTES, DISC_UHD, DiscSettings, START_NODE_ID, disc_sizes,
                             smallest_fitting_size)
from modules.burn import checks
from modules.burn.fake import FakeBackend, blank_bd_r
from modules.burn.iso_info import BD50_BYTES, BD100_BYTES, IsoInfo, read_iso_info
from modules.burn.model import SPEED_AUTO, Drive, Media, bdxl_speed_too_fast, resolve_speed
from modules.prepare import uhd

app_instance = QApplication.instance() or QApplication(sys.argv)

BD100_BLOCKS = 48_878_592


def blank_bd_r_xl() -> Media:
    return Media(present=True, media_class="BD", kind="BD-R", blank=True, free_blocks=BD100_BLOCKS, speeds=["4x"])


class TestSizes(unittest.TestCase):
    def test_bd100_only_on_uhd(self):
        self.assertEqual(disc_sizes(DISC_BLURAY), ("bd25", "bd50"))
        self.assertEqual(disc_sizes(DISC_UHD), ("bd25", "bd50", "bd100"))

    def test_size_key_per_type(self):
        self.assertEqual(DiscSettings(disc_type=DISC_UHD, disc_size="bd100").disc_size_key(), "bd100")
        self.assertEqual(DiscSettings(disc_type=DISC_BLURAY, disc_size="bd100").disc_size_key(), "bd50")
        self.assertEqual(DiscSettings(disc_type=DISC_UHD, disc_size="bd66").disc_size_key(), "bd25")
        self.assertEqual(DiscSettings(disc_type=DISC_UHD).disc_size_key(), "bd25")

    def test_smallest_fitting(self):
        def fits(need):
            return lambda cap: need <= cap
        self.assertEqual(smallest_fitting_size(DISC_UHD, fits(30e9)), "bd50")
        self.assertEqual(smallest_fitting_size(DISC_UHD, fits(70e9)), "bd100")
        self.assertIsNone(smallest_fitting_size(DISC_BLURAY, fits(70e9)))
        self.assertIsNone(smallest_fitting_size(DISC_UHD, fits(120e9)))


class TestStudio(unittest.TestCase):
    def setUp(self):
        from gui.studio.main_window import StudioWindow
        self.win = StudioWindow(persist_layout=False)
        self.win.confirm_disc_type = lambda text: True
        self.ctrl = self.win.controller

    def tearDown(self):
        self.ctrl.undo_stack.setClean()
        self.win.close()

    def sizes_offered(self):
        self.win.scene.select_node(START_NODE_ID)
        app_instance.processEvents()
        combo = self.win.inspector.start_page.combo_size
        return [combo.itemData(i) for i in range(combo.count())]

    def test_combo_offers_bd100_only_for_uhd(self):
        self.assertEqual(self.sizes_offered(), ["bd25", "bd50"])
        self.assertTrue(self.win.change_disc_type(DISC_UHD))
        self.win.inspector.start_page.refresh()
        self.assertEqual(self.sizes_offered(), ["bd25", "bd50", "bd100"])
        self.assertIn("BDXL", self.win.inspector.start_page.combo_size.toolTip())

    def test_back_to_bluray_turns_bd100_into_bd50_in_one_step(self):
        self.win.change_disc_type(DISC_UHD)
        self.ctrl.set_settings("Disc-Größe ändern", disc_size="bd100")
        self.assertIn("BD-100", self.win.btn_format.text())
        self.assertTrue(self.win.change_disc_type(DISC_BLURAY))
        s = self.ctrl.project.settings
        self.assertEqual((s.disc_type, s.disc_size), (DISC_BLURAY, "bd50"))
        self.ctrl.undo_stack.undo()
        s = self.ctrl.project.settings
        self.assertEqual((s.disc_type, s.disc_size), (DISC_UHD, "bd100"))

    def test_gauge_names_the_disc_it_fits_on(self):
        page = self.win.prepare_page
        self.win.change_disc_type(DISC_UHD)
        with mock.patch.object(page, "disc_bytes", return_value=int(70e9)):
            page._refresh_header()
            self.assertIn("BD-100", page.lbl_gauge.text())
        with mock.patch.object(page, "disc_bytes", return_value=int(30e9)):
            page._refresh_header()
            self.assertIn("BD-50", page.lbl_gauge.text())
        with mock.patch.object(page, "disc_bytes", return_value=int(10e9)):
            page._refresh_header()
            self.assertNotIn("·", page.lbl_gauge.text())

    def test_gauge_mentions_the_edge_of_a_full_bd100(self):
        page = self.win.prepare_page
        self.win.change_disc_type(DISC_UHD)
        self.ctrl.set_settings("Disc-Größe ändern", disc_size="bd100")
        edge = page.t("prep_gauge_bd100_edge")
        with mock.patch.object(page, "disc_bytes", return_value=int(98.7e9)):    # wie beim Linux-Tester
            page._refresh_header()
            self.assertIn(edge, page.lbl_gauge.text())
            self.assertIn(page.t("prep_gauge_bd100_edge_tip"), page.lbl_gauge.toolTip())
            self.assertNotIn("#F87171", page.lbl_gauge.styleSheet())           # keine Warnfarbe
        with mock.patch.object(page, "disc_bytes", return_value=int(90e9)):
            page._refresh_header()
            self.assertNotIn(edge, page.lbl_gauge.text())
        with mock.patch.object(page, "disc_bytes", return_value=int(110e9)):     # zu voll: das sagt schon Rot
            page._refresh_header()
            self.assertNotIn(edge, page.lbl_gauge.text())
        self.ctrl.set_settings("Disc-Größe ändern", disc_size="bd50")
        with mock.patch.object(page, "disc_bytes", return_value=int(49e9)):
            page._refresh_header()
            self.assertNotIn(edge, page.lbl_gauge.text())

    def test_rate_hint_names_a_bigger_disc(self):
        page = self.win.prepare_page
        self.win.change_disc_type(DISC_UHD)
        task = SimpleNamespace(duration=3 * 3600, uhd_bitrate=60, uhd_mode=uhd.MODE_EXACT, status="new")
        need = uhd.estimated_size(task.duration, task.uhd_bitrate, task.uhd_mode)     # 81 GB
        self.assertGreater(need, DISC_SIZE_BYTES["bd50"])
        with mock.patch.object(page, "disc_bytes", return_value=0):
            self.assertEqual(page.inspector._bigger_disc_for(task), "BD-100")
            task.duration = 2 * 3600                                                    # 54 GB
            self.assertEqual(page.inspector._bigger_disc_for(task), "BD-100")
            task.duration = 3600                                                        # 27 GB
            self.assertEqual(page.inspector._bigger_disc_for(task), "BD-50")
            task.duration = 5 * 3600
            self.assertEqual(page.inspector._bigger_disc_for(task), "")


class TestIsoInfo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bdxl_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def make_iso(self, index_magic: bytes) -> str:
        from modules.iso_tools import create_udf_iso
        src = os.path.join(self.tmp, "src")
        os.makedirs(os.path.join(src, "BDMV", "STREAM"))
        with open(os.path.join(src, "BDMV", "STREAM", "00000.m2ts"), "wb") as f:
            f.write(os.urandom(300_000))
        with open(os.path.join(src, "BDMV", "index.bdmv"), "wb") as f:
            f.write(index_magic + b"\0" * 112)
        iso = os.path.join(self.tmp, "a.iso")
        self.assertTrue(create_udf_iso(src, iso, "A", log_callback=lambda *_: None))
        return iso

    def test_version_3_index_is_ultra_hd(self):
        self.assertTrue(read_iso_info(self.make_iso(b"INDX0300")).is_uhd)

    def test_version_2_index_is_not(self):
        self.assertFalse(read_iso_info(self.make_iso(b"INDX0200")).is_uhd)

    def test_found_at_the_end_of_a_large_image(self):
        """Unser Schreiber legt index.bdmv hinter die Videos: auch jenseits der ersten SCAN_BYTES gefunden."""
        from modules.burn import iso_info
        iso = self.make_iso(b"INDX0300")
        with mock.patch.object(iso_info, "SCAN_BYTES", 512 * 2048):       # ISO ~990 Sektoren, index.bdmv bei ~595
            self.assertTrue(read_iso_info(iso).is_uhd)

    def test_fits_bd100(self):
        self.assertEqual(IsoInfo("a", BD50_BYTES + 2048).fits, "bd100")
        self.assertEqual(IsoInfo("a", BD100_BYTES).fits, "bd100")
        self.assertEqual(IsoInfo("a", BD100_BYTES + 2048).fits, "too_large")


class TestMediaAndChecks(unittest.TestCase):
    drive = Drive(key="1", name="BD", can_write_bd=True)

    def keys(self, iso, media):
        return [(i.level, i.key) for i in checks.check_burn(iso, self.drive, media)]

    def test_bdxl_recognized_by_size(self):
        self.assertTrue(blank_bd_r_xl().is_bdxl)
        self.assertEqual(blank_bd_r_xl().kind_label, "BD-R XL")
        self.assertFalse(blank_bd_r(50).is_bdxl)
        self.assertEqual(blank_bd_r(50).kind_label, "BD-R")
        used_re_xl = Media(present=True, media_class="BD", kind="BD-RE", erasable=True, used_blocks=10 ** 6,
                           overwritable_blocks=BD100_BLOCKS)
        self.assertEqual(used_re_xl.kind_label, "BD-RE XL")

    def test_uhd_iso_on_bdxl(self):
        iso = IsoInfo("a", 70 * 10 ** 9, has_bdmv=True, is_uhd=True)
        self.assertEqual(self.keys(iso, blank_bd_r_xl()), [])

    def test_too_large_for_bd50_asks_for_bdxl(self):
        iso = IsoInfo("a", 70 * 10 ** 9, has_bdmv=True, is_uhd=True)
        self.assertIn((checks.ERROR, "burn_err_too_large_bdxl"), self.keys(iso, blank_bd_r(50)))
        self.assertIn((checks.ERROR, "burn_err_too_large"),
                      self.keys(IsoInfo("a", 30 * 10 ** 9, has_bdmv=True), blank_bd_r(25)))

    def test_bluray_over_50_gb_warns(self):
        iso = IsoInfo("a", 70 * 10 ** 9, has_bdmv=True, is_uhd=False)
        self.assertEqual(self.keys(iso, blank_bd_r_xl()), [(checks.WARNING, "burn_warn_bdxl_bluray")])


class TestBurnPage(unittest.TestCase):
    def make_page(self, media):
        from gui.burn.page import BurnPage
        page = BurnPage(backend=FakeBackend(media=media), persist=False)
        page.refresh_devices(sync=True)
        return page

    def test_media_text_says_xl(self):
        page = self.make_page(blank_bd_r_xl())
        self.assertIn("BD-R XL", page.media_text("de"))

    def test_no_disc_with_bdxl_iso_explains_bdxl(self):
        page = self.make_page(Media())
        page.iso = IsoInfo("a", 70 * 10 ** 9, has_bdmv=True, is_uhd=True)
        self.assertIn("BDXL", page.media_text("de"))
        page.iso = IsoInfo("a", 20 * 10 ** 9, has_bdmv=True)
        self.assertNotIn("BDXL", page.media_text("de"))

    def test_speed_hint_above_2x_on_bdxl(self):
        """Volle BD-100: mit 8x Ruckeln am Rand, mit 2x sauber (LG UP970, 2026-12-11/19): Hinweis über 2x."""
        media = blank_bd_r_xl()
        media.speeds = ["2x", "4x", "6x", "8x"]
        page = self.make_page(media)
        self.assertTrue(page.lbl_speed_hint.isHidden())               # „Automatisch“ = 2x
        self.assertIn("2×", page.combo_speed.itemText(0))
        page.speed = "4x"
        page._update_speed_combo()
        self.assertFalse(page.lbl_speed_hint.isHidden())
        self.assertEqual(page.lbl_speed_hint.text(), page.t("burn_hint_bdxl_speed"))
        self.assertEqual(page.state_level(), "ready")                  # der Punkt bleibt grün
        page.speed = "2x"
        page._update_speed_combo()
        self.assertTrue(page.lbl_speed_hint.isHidden())

    def test_no_speed_hint_on_bd50(self):
        page = self.make_page(blank_bd_r(50))
        page.speed = "8x"
        page._update_speed_combo()
        self.assertTrue(page.lbl_speed_hint.isHidden())

    def test_bdxl_speed_rule(self):
        media = blank_bd_r_xl()
        media.speeds = ["2x", "4x", "8x"]
        self.assertTrue(bdxl_speed_too_fast("4x", media))
        self.assertFalse(bdxl_speed_too_fast("2x", media))
        self.assertFalse(bdxl_speed_too_fast(SPEED_AUTO, media))
        media.speeds = ["4x", "8x"]                                      # nur schnellere Stufen: Automatisch = 4x
        self.assertTrue(bdxl_speed_too_fast(SPEED_AUTO, media))
        media.speeds = []                                                # das Laufwerk wählt: nichts zu wählen
        self.assertFalse(bdxl_speed_too_fast(SPEED_AUTO, media))
        self.assertFalse(bdxl_speed_too_fast("8x", None))

    def test_auto_burns_bdxl_at_2x(self):
        media = blank_bd_r_xl()
        media.speeds = ["2x", "4x", "6x", "8x"]
        self.assertEqual(resolve_speed(SPEED_AUTO, media), "2x")
        self.assertEqual(resolve_speed("6x", media), "6x")               # eine ausdrückliche Wahl bleibt
        bd50 = blank_bd_r(50)
        bd50.speeds = ["2x", "4x", "6x"]
        self.assertEqual(resolve_speed(SPEED_AUTO, bd50), "4x")          # sonst weiterhin höchstens 4x


class TestRemainingTime(unittest.TestCase):
    def test_estimate_after_a_while(self):
        from gui.burn.page import RemainingTime
        now = [0.0]
        eta = RemainingTime(clock=lambda: now[0])
        self.assertIsNone(eta.update("verify", 0.0))
        now[0] = 5.0
        self.assertIsNone(eta.update("verify", 0.05))         # zu früh
        now[0] = 60.0
        self.assertAlmostEqual(eta.update("verify", 0.25), 180.0)
        self.assertIsNone(eta.update("write", 0.5))           # neue Phase: neu anfangen
        self.assertIsNone(eta.update("write", None))

    def test_text(self):
        from gui.burn.page import remaining_text
        from core.translations import tr

        def t(key):
            return tr(key, "de")
        self.assertEqual(remaining_text(30, t), "unter 1 min")
        self.assertEqual(remaining_text(61, t), "2 min")
        self.assertEqual(remaining_text(3900, t), "1 h 05 min")


if __name__ == "__main__":
    unittest.main()
