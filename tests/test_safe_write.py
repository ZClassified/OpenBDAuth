# tests/test_safe_write.py
"""Sicheres Speichern (v1.50): Ein Fehler beim Schreiben darf das vorhandene Projekt nicht beschädigen."""

import os
import stat
import sys
import tempfile
import unittest
from unittest import mock

from core import safe_write
from core.disc_model import DiscProject, load_disc_project


class SafeWriteTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, "Größe.bdproj")
        patcher = mock.patch.object(safe_write, "REPLACE_WAIT", 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def read(self):
        with open(self.path, encoding="utf-8") as f:
            return f.read()

    def assert_only_old(self):
        self.assertEqual(self.read(), "alt")
        self.assertEqual(os.listdir(self.folder), ["Größe.bdproj"])

    def test_new_and_overwrite(self):
        safe_write.write_text(self.path, "alt")
        safe_write.write_text(self.path, "neu ä")
        self.assertEqual(self.read(), "neu ä")
        self.assertEqual(os.listdir(self.folder), ["Größe.bdproj"])

    def test_disk_full_keeps_old_file(self):
        safe_write.write_text(self.path, "alt")
        with mock.patch.object(safe_write.os, "fsync", side_effect=OSError(28, "No space left on device")):
            with self.assertRaises(OSError):
                safe_write.write_text(self.path, "neu")
        self.assert_only_old()

    def test_locked_target_keeps_old_file(self):
        safe_write.write_text(self.path, "alt")
        with mock.patch.object(safe_write.os, "replace", side_effect=PermissionError(13, "locked")) as replace:
            with self.assertRaises(PermissionError):
                safe_write.write_text(self.path, "neu")
        self.assertEqual(replace.call_count, safe_write.REPLACE_TRIES)
        self.assert_only_old()

    def test_briefly_locked_target(self):
        safe_write.write_text(self.path, "alt")
        real, calls = os.replace, []

        def replace(source, target):
            calls.append(target)
            if len(calls) < 3:
                raise PermissionError(13, "locked")
            real(source, target)

        with mock.patch.object(safe_write.os, "replace", side_effect=replace):
            safe_write.write_text(self.path, "neu")
        self.assertEqual(self.read(), "neu")

    def test_write_protected_file(self):
        safe_write.write_text(self.path, "alt")
        os.chmod(self.path, stat.S_IREAD)
        self.addCleanup(os.chmod, self.path, stat.S_IREAD | stat.S_IWRITE)
        if os.access(self.path, os.W_OK):
            self.skipTest("root darf alles schreiben")
        with self.assertRaises(PermissionError):
            safe_write.write_text(self.path, "neu")
        self.assert_only_old()

    @unittest.skipIf(sys.platform == "win32", "Symlinks brauchen unter Windows besondere Rechte")
    def test_symlink_stays(self):
        safe_write.write_text(self.path, "alt")
        link = os.path.join(self.folder, "link.bdproj")
        os.symlink(self.path, link)
        safe_write.write_text(link, "neu")
        self.assertTrue(os.path.islink(link))
        self.assertEqual(self.read(), "neu")


class SaveProjectTest(unittest.TestCase):
    def test_failed_save_keeps_project(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "film.bdproj")
            project = DiscProject()
            project.settings.project_name = "Alt"
            project.save_to_file(path)
            project.settings.project_name = "Neu"
            with mock.patch.object(safe_write.os, "fsync", side_effect=OSError(28, "No space left on device")):
                with self.assertRaises(OSError):
                    project.save_to_file(path)
            self.assertEqual(load_disc_project(path).settings.project_name, "Alt")
            project.save_to_file(path)
            self.assertEqual(load_disc_project(path).settings.project_name, "Neu")


if __name__ == "__main__":
    unittest.main()
