"""
Kann das ffmpeg HEVC in 10 Bit (x265)? Ohne geht keine Ultra HD Blu-ray zu kodieren (Aufträge in Vorbereiten,
Menü-Hintergründe beim Export). Deshalb:
- Erkennung an der Hilfe von libx265 (yuv420p10le angeboten), ein Aufruf je ffmpeg
- Vorbereiten: UHD-Auftrag wird gleich beim Anlegen mit Begründung abgelehnt, eine 4K-Quelle auf einer Blu-ray
  bekommt dann kein „ginge als Ultra HD“
- Vorprüfung: UHD-Disc mit Menü → Fehler (nur mit Dateiprüfung, wie der Export)
Der Selbsttest des Pakets kodiert zusätzlich einen kurzen UHD-Auftrag (tests/test_selftest.py).
"""

import subprocess
import unittest
from types import SimpleNamespace
from unittest import mock

from core import preflight
from core.disc_edit import starter_project
from core.translations import tr
from modules.prepare import jobs, tasks

HELP_10BIT = ("Encoder libx265 [libx265 H.265 / HEVC]:\n"
              "    Supported pixel formats: yuv420p yuvj420p yuv422p gbrp yuv420p10le yuv422p10le gray10le\n")
HELP_8BIT = ("Encoder libx265 [libx265 H.265 / HEVC]:\n"
             "    Supported pixel formats: yuv420p yuvj420p yuv422p yuv444p gbrp gray\n")
HELP_MISSING = "Codec 'libx265' is not recognized by FFmpeg.\n"


def fake_ffmpeg(stdout):
    return mock.patch.object(jobs.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout, ""))


class TestDetection(unittest.TestCase):
    def setUp(self):
        jobs._x265_10bit_cache.clear()
        self.addCleanup(jobs._x265_10bit_cache.clear)

    def test_help_output(self):
        for help_text, expected in ((HELP_10BIT, True), (HELP_8BIT, False), (HELP_MISSING, False)):
            jobs._x265_10bit_cache.clear()
            with self.subTest(expected=expected), fake_ffmpeg(help_text):
                self.assertEqual(jobs.ffmpeg_has_libx265_10bit("ffmpeg-test"), expected)

    def test_asked_once_per_ffmpeg(self):
        with fake_ffmpeg(HELP_10BIT) as run:
            for _ in range(3):
                jobs.ffmpeg_has_libx265_10bit("ffmpeg-a")
            jobs.ffmpeg_has_libx265_10bit("ffmpeg-b")
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args[0][0], ["ffmpeg-b", "-hide_banner", "-h", "encoder=libx265"])

    def test_ffmpeg_does_not_start(self):
        with mock.patch.object(jobs.subprocess, "run", side_effect=OSError("fehlt")):
            self.assertFalse(jobs.ffmpeg_has_libx265_10bit("ffmpeg-kaputt"))


class TestPrepare(unittest.TestCase):
    def test_uhd_job_refused_without_x265(self):
        task = SimpleNamespace(video=None)          # die Quelle wird gar nicht erst angesehen
        with mock.patch.object(jobs, "ffmpeg_has_libx265_10bit", return_value=False):
            self.assertEqual(tasks._uhd_problems(task), [("uhd_no_x265", {})])
        self.assertIn("x265", tr("prep_problem_uhd_no_x265", "de"))
        self.assertIn("x265", tr("prep_problem_uhd_no_x265", "en"))


class TestPreflight(unittest.TestCase):
    def errors(self, project, has_x265, check_files=True):
        with mock.patch("modules.external_tools.find_tool", return_value="ffmpeg-test"), \
                mock.patch.object(jobs, "ffmpeg_has_libx265_10bit", return_value=has_x265):
            return [i.message for i in preflight.run_preflight(project, check_files=check_files)
                    if i.level == preflight.ERROR]

    def test_uhd_menu_needs_x265(self):
        project = starter_project("de", "uhd")                       # Starter: Hauptmenü → Hauptfilm
        message = tr("pf_uhd_no_x265")
        self.assertIn(message, self.errors(project, has_x265=False))
        self.assertNotIn(message, self.errors(project, has_x265=True))
        self.assertNotIn(message, self.errors(project, has_x265=False, check_files=False))   # Simulator

    def test_not_asked_for_blu_ray_or_without_menu(self):
        message = tr("pf_uhd_no_x265")
        self.assertNotIn(message, self.errors(starter_project("de", "bluray"), has_x265=False))
        project = starter_project("de", "uhd")
        project.menus.clear()
        project.start_target = project.films[0].id
        self.assertNotIn(message, self.errors(project, has_x265=False))


if __name__ == "__main__":
    unittest.main()
