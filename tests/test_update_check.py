# tests/test_update_check.py
"""
Hinweis auf neue Versionen (v1.50): Auswertung der Release-Liste, Abfrage höchstens einmal am Tag, Startbildschirm,
Punkt in der oberen Leiste und Schalter im Info-Fenster. Ohne Internet: Die Abfrage wird ersetzt.
"""

import os
import sys
import tempfile
import time
import unittest
from unittest import mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from core.constants import APP_URL
from core.update_check import Update, is_newer, newest_update, release_title, tls_context
from gui.updates import KEY_CHECKED, KEY_FOUND, UpdateNotifier

app_instance = QApplication.instance() or QApplication(sys.argv)

NEWER = Update("99.1.0", "Menu buttons <b>on</b> Samsung players")
IMPORTANT = Update("99.1.0", "Menu buttons", True)


def release(tag, name="", body="", **fields):
    return dict({"tag_name": tag, "name": name, "body": body, "draft": False, "prerelease": False}, **fields)


class TestReleases(unittest.TestCase):
    def test_versions(self):
        for new, old, expected in (("1.41.0", "1.40.2", True), ("1.40.2", "1.40.2", False), ("1.9.0", "1.10.0", False),
                                   ("2.0.0", "1.50.0", True), ("1.50.0", "1.50.0-beta.4", True),
                                   ("1.41.0", "1.50.0-beta.4", False), ("v1.41.0", "1.40.2", True),
                                   ("neu", "1.40.2", False), ("1.41", "1.40.2", False)):
            self.assertEqual(is_newer(new, old), expected, (new, old))

    def test_title(self):
        self.assertEqual(release_title("OpenBDAuth 1.41.0 - Choose audio and subtitles"), "Choose audio and subtitles")
        self.assertEqual(release_title("OpenBDAuth 1.50.0-beta.4: 4K"), "4K")
        self.assertEqual(release_title("Ultra HD is here"), "Ultra HD is here")
        self.assertEqual(release_title("OpenBDAuth 1.41.0"), "")
        self.assertEqual(len(release_title("x" * 500)), 120)

    def test_newest_finished_release(self):
        releases = [release("v1.60.0-beta.1", prerelease=True), release("v1.60.0-beta.2"), release("v1.70.0", draft=True),
                    release("v1.42.0", "OpenBDAuth 1.42.0 - B"), release("v1.43.0", "OpenBDAuth 1.43.0 - C"),
                    release("unsinn"), release("v1.41.0")]
        self.assertEqual(newest_update(releases, "1.41.0"), Update("1.43.0", "C"))
        self.assertIsNone(newest_update(releases, "1.43.0"))
        self.assertEqual(newest_update(releases, "1.41.0").url, APP_URL + "/releases/tag/v1.43.0")

    def test_important_survives_later_releases(self):
        box = "Intro\r\n\r\n> [!IMPORTANT]\r\n> Update and export again."
        releases = [release("v1.43.0"), release("v1.42.0", body=box)]
        self.assertTrue(newest_update(releases, "1.41.0").important)
        self.assertFalse(newest_update(releases, "1.42.0").important)      # den Fix hat man schon

    def test_unexpected_answers(self):
        for answer in (None, {}, {"message": "API rate limit exceeded"}, [], [None, 1, {}], [{"tag_name": None}]):
            self.assertIsNone(newest_update(answer, "1.41.0"))

    def test_tls_verifies(self):
        self.assertTrue(tls_context().check_hostname)


class NotifierCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.settings = QSettings(os.path.join(tmp.name, "test.ini"), QSettings.IniFormat)
        self.calls = 0

    def notifier(self, answer):
        def fetch():
            self.calls += 1
            if isinstance(answer, Exception):
                raise answer
            return answer
        return UpdateNotifier(self.settings, fetch=fetch)

    @staticmethod
    def ask(notifier):
        notifier.start()
        end = time.time() + 5
        while notifier._running and time.time() < end:
            app_instance.processEvents()
            time.sleep(0.005)


class TestNotifier(NotifierCase):
    def test_once_a_day_and_remembered(self):
        first = self.notifier(NEWER)
        self.ask(first)
        self.assertEqual(first.banner, NEWER)
        again = self.notifier(NEWER)                      # nächster Start am selben Tag
        self.assertEqual(again.banner, NEWER)
        self.ask(again)
        self.assertEqual(self.calls, 1)
        self.settings.setValue(KEY_CHECKED, str(time.time() - 25 * 3600))
        self.ask(again)
        self.assertEqual(self.calls, 2)
        self.settings.setValue(KEY_CHECKED, str(time.time() + 1e6))       # Uhr wurde zurückgestellt
        self.assertTrue(again.due())

    def test_failure_is_silent_and_retried(self):
        for error in (OSError("offline"), ValueError("kein JSON")):
            n = self.notifier(error)
            self.ask(n)
            self.assertIsNone(n.banner)
            self.assertTrue(n.due())

    def test_dismiss_only_this_version(self):
        n = self.notifier(NEWER)
        self.ask(n)
        n.dismiss()
        self.assertIsNone(n.banner)
        self.assertEqual(n.update, NEWER)                 # Punkt und Info-Fenster bleiben
        self.settings.setValue(KEY_CHECKED, "0")
        later = self.notifier(Update("99.2.0", "Mehr"))
        self.ask(later)
        self.assertEqual(later.banner.version, "99.2.0")

    def test_switched_off(self):
        n = self.notifier(NEWER)
        self.ask(n)
        n.set_enabled(False)
        self.assertIsNone(n.update)
        self.settings.setValue(KEY_CHECKED, "0")
        self.ask(n)
        self.assertEqual(self.calls, 1)
        n.set_enabled(True)
        self.ask(n)
        self.assertEqual(self.calls, 2)

    def test_gone_after_updating(self):
        for stored in ('{"version": "1.0.0", "title": "", "important": false}', "kaputt", "{}", "[1]"):
            self.settings.setValue(KEY_FOUND, stored)
            self.assertIsNone(self.notifier(None).update)

    def test_never_without_settings(self):
        n = UpdateNotifier(None, fetch=lambda: self.fail("darf nicht fragen"))
        n.start()
        self.assertFalse(n._running)


class TestWindow(NotifierCase):
    def setUp(self):
        super().setUp()
        from gui.studio.main_window import StudioWindow
        self.win = StudioWindow(persist_layout=False, welcome=True)
        self.addCleanup(self.win.close)
        self.win.set_ui_lang("de")
        self.banner = self.win.welcome.update_banner
        self.assertTrue(self.banner.isHidden())
        self.assertTrue(self.win.brand.dot.isHidden())
        self.win.updates.settings = self.settings

    def found(self, update):
        self.win.updates._fetch = lambda: update
        self.ask(self.win.updates)

    def test_banner_and_dot(self):
        self.found(NEWER)
        self.assertFalse(self.banner.isHidden())
        self.assertFalse(self.win.brand.dot.isHidden())
        self.assertEqual(self.banner.label.text(), "Version 99.1.0 ist da: Menu buttons <b>on</b> Samsung players")
        self.win.set_ui_lang("en")
        self.assertTrue(self.banner.label.text().startswith("Version 99.1.0 is available: "))
        with mock.patch("gui.updates.QDesktopServices.openUrl") as opened:
            self.banner.btn_show.click()
        self.assertEqual(opened.call_args[0][0].toString(), NEWER.url)
        self.banner.btn_close.click()
        self.assertTrue(self.banner.isHidden())
        self.assertFalse(self.win.brand.dot.isHidden())

    def test_important(self):
        self.found(IMPORTANT)
        self.assertEqual(self.banner.property("important"), "true")
        self.assertTrue(self.banner.label.text().startswith("Wichtiges Update 99.1.0"))

    def test_about_dialog(self):
        self.found(NEWER)
        dialog = self.win.about_dialog(0)
        self.assertFalse(dialog.lbl_update.isHidden())
        self.assertIn(NEWER.url, dialog.lbl_update.text())
        self.assertIn("&lt;b&gt;", dialog.lbl_update.text())
        self.assertTrue(dialog.chk_updates.isChecked())
        dialog.chk_updates.click()
        self.assertFalse(self.win.updates.enabled)
        self.assertTrue(dialog.lbl_update.isHidden())
        self.assertTrue(self.win.brand.dot.isHidden())
        self.assertTrue(self.banner.isHidden())


if __name__ == "__main__":
    unittest.main()
