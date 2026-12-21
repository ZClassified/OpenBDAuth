# tests/test_error_report.py
"""Fenster für unerwartete Fehler (Issue #12): Bericht, Link zum Fehlerformular, keine Flut gleicher Fehler."""

import os
import sys
import threading
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

from PySide6.QtWidgets import QApplication

from core.constants import APP_VERSION
from core.error_report import build_report, error_summary, hide_home, issue_url, MAX_URL_REPORT
from core.translations import set_ui_language

app = QApplication.instance() or QApplication([])


def _caught(message="kaputt"):
    try:
        raise ValueError(message)
    except ValueError:
        return sys.exc_info()


class TestReport(unittest.TestCase):
    def test_contents(self):
        report = build_report(*_caught(), where="Thread lengths")
        self.assertIn(f"OpenBDAuth {APP_VERSION}", report)
        self.assertIn("System: ", report)
        self.assertIn("Ort: Thread lengths", report)
        self.assertIn("ValueError: kaputt", report)
        self.assertIn("test_error_report.py", report)

    def test_home_folder_hidden(self):
        home = os.path.expanduser("~")
        self.assertEqual(hide_home(os.path.join(home, "Videos", "film.264")), os.path.join("~", "Videos", "film.264"))
        self.assertEqual(error_summary(*_caught(f"{home}/a.srt")[:2]), "ValueError: ~/a.srt")

    def test_issue_form_is_filled(self):
        url = urlparse(issue_url("Bericht\nZeile 2", "ValueError: kaputt"))
        self.assertTrue(url.path.endswith("/issues/new"))
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        self.assertEqual(query["template"], "bug-report.yml")
        self.assertEqual(query["version"], APP_VERSION)
        self.assertIn(query["system"], ("Windows", "macOS", "Linux"))
        self.assertEqual(query["files"], "```\nBericht\nZeile 2\n```")
        self.assertIn("ValueError: kaputt", query["title"])

    def test_long_report_is_shortened_in_link(self):
        query = parse_qs(urlparse(issue_url("x" * (MAX_URL_REPORT * 3), "E")).query)
        self.assertLess(len(query["files"][0]), MAX_URL_REPORT + 200)

    def test_form_fields_exist(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, ".github", "ISSUE_TEMPLATE", "bug-report.yml"), encoding="utf-8") as f:
            form = f.read()
        for field in ("id: version", "id: system", "id: files"):
            self.assertIn(field, form)


class TestReporter(unittest.TestCase):
    def setUp(self):
        set_ui_language("de")
        from gui.error_report import ErrorReporter
        self.reporter = ErrorReporter()

    def tearDown(self):
        self.reporter.uninstall()
        if self.reporter.dialog is not None:
            self.reporter.dialog.close()
        app.processEvents()

    def test_window_once_per_error(self):
        for _ in range(3):
            self.reporter.report(*_caught())
        app.processEvents()
        dialog = self.reporter.dialog
        self.assertIsNotNone(dialog)
        self.assertEqual(dialog.more, 0)
        self.reporter.report(*_caught_elsewhere())
        app.processEvents()
        self.assertIs(self.reporter.dialog, dialog)
        self.assertEqual(dialog.more, 1)
        self.assertIn("KeyError", dialog.report)

    def test_copy_and_report(self):
        self.reporter.report(*_caught())
        app.processEvents()
        with mock.patch("gui.error_report.QDesktopServices.openUrl") as open_url:
            self.reporter.dialog.btn_report.click()
        self.assertIn("ValueError: kaputt", QApplication.clipboard().text())
        self.assertIn("/issues/new?", open_url.call_args[0][0].toString())

    def test_hooks_catch_gui_and_thread_errors(self):
        with mock.patch("sys.excepthook", lambda *a: None), \
                mock.patch("threading.excepthook", lambda a: None):
            self.reporter.install()
            sys.excepthook(*_caught())
            thread = threading.Thread(target=lambda: {}["fehlt"], name="lengths")
            thread.start()
            thread.join()
            app.processEvents()
            self.reporter.uninstall()
        self.assertIsNotNone(self.reporter.dialog)
        self.assertIn("Ort: Thread lengths", self.reporter.dialog.report)


def _caught_elsewhere():
    try:
        {}["fehlt"]
    except KeyError:
        return sys.exc_info()


if __name__ == "__main__":
    unittest.main()
