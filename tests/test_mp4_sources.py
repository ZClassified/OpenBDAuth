# tests/test_mp4_sources.py
"""
MP4/MOV und AAC auf der Disc-Seite (Issue #4, Rückmeldung): Eine .mp4 gilt nur als Tonspur, wenn sie allein Dolby-Ton
(AC-3/E-AC-3) enthält. Eine MP4 mit Bild oder AAC ging sonst unverändert an tsMuxeR („For streams inside MOV/MP4
container need track parameter“). Solche Dateien, auch über „Alle Dateien“ im Inspektor gewählt, landen bei Vorbereiten.
"""

import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from core.media_import import disc_kind, needs_preparing, mp4_is_dolby_audio, KIND_AUDIO
from tests.prepare_util import ffmpeg, needs_ffmpeg

VIDEO = ['-f', 'lavfi', '-i', "testsrc2=s=640x360:r=24:d=0.5"]
H264 = ['-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'ultrafast']
TONE = ['-f', 'lavfi', '-i', "sine=frequency=440:sample_rate=48000:duration=0.5"]


@needs_ffmpeg
class TestMp4Content(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.video_aac = os.path.join(cls.tmp, "familie.mp4")
        ffmpeg(*VIDEO, *TONE, *H264, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-shortest', cls.video_aac)
        cls.aac_only = os.path.join(cls.tmp, "ton_aac.mp4")
        ffmpeg(*TONE, '-c:a', 'aac', cls.aac_only)
        cls.eac3_only = os.path.join(cls.tmp, "ton_eac3.mp4")
        ffmpeg(*TONE, '-c:a', 'eac3', '-b:a', '192k', cls.eac3_only)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_eac3_mp4_stays_audio(self):
        self.assertTrue(mp4_is_dolby_audio(self.eac3_only))
        self.assertEqual(disc_kind(self.eac3_only), KIND_AUDIO)
        self.assertFalse(needs_preparing(self.eac3_only))

    def test_mp4_with_video_or_aac_needs_preparing(self):
        for path in (self.video_aac, self.aac_only):
            self.assertIsNone(disc_kind(path), path)
            self.assertTrue(needs_preparing(path), path)

    def test_picked_files_go_to_prepare(self):
        """Inspektor „Alle Dateien“: MP4 mit Bild, AAC und MOV werden nicht übernommen, sondern Vorbereiten angeboten."""
        from gui.studio.importer import FilmImporter
        controller = MagicMock()
        importer = FilmImporter(controller, lambda: "deu")
        offered = []
        importer.needs_prepare.connect(lambda film, paths: offered.extend(paths))
        picked = [self.video_aac, os.path.join(self.tmp, "ton.aac"), os.path.join(self.tmp, "clip.mov")]
        for path in picked:
            importer.import_files("film1", [path])
        self.assertEqual(offered, picked)
        controller.add_track.assert_not_called()
        controller.set_film_fields.assert_not_called()


if __name__ == "__main__":
    unittest.main()
