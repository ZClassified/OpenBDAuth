"""2D-Weg mit echtem ffmpeg: Anpassung von 30 fps an 29,97 fps – Laufzeit bleibt, Prüfung schlägt an;
nicht quadratische Pixel (HDV, DV)."""

import os
import shutil
import subprocess
import tempfile
import unittest

from modules.prepare import jobs
from mvctools.stream import StreamParser
from tests.test_prepare_3d import colour
from tests.prepare_util import FFMPEG_PATH, ffmpeg, needs_ffmpeg, needs_x265, setUpModule, tearDownModule

SECONDS = 4


@needs_ffmpeg
class Anamorphic2D(unittest.TestCase):
    """Ein weißes Bild mit nicht quadratischen Pixeln muss auf der Disc die richtige Fläche füllen."""

    def picture_width(self, size, sar):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "src.mov")
            ffmpeg('-f', 'lavfi', '-i', f"color=white:s={size}:r=25:d=0.4,setsar={sar}", '-c:v', 'prores_ks', path)
            job = jobs.build_2d_job(jobs.probe_video(path))
            self.assertEqual(jobs.run_job(job, log=lambda *a, **k: None), 0)
            row = subprocess.run([FFMPEG_PATH, '-v', 'error', '-i', job.outputs[0], '-frames:v', '1', '-vf',
                                  'crop=1920:2:0:540,format=gray', '-f', 'rawvideo', '-'], capture_output=True,
                                 creationflags=jobs.NO_WINDOW).stdout[:1920]
            self.assertEqual(len(row), 1920)
            return sum(v > 128 for v in row)

    def test_widescreen_fills_the_picture(self):
        self.assertEqual(self.picture_width("1440x1080", "4/3"), 1920)
        self.assertEqual(self.picture_width("720x576", "64/45"), 1920)

    def test_4_3_keeps_its_shape(self):
        self.assertAlmostEqual(self.picture_width("720x576", "16/15"), 1440, delta=4)


@needs_x265
class UhdMenuBackground(unittest.TestCase):
    def test_non_square_pixels_fill_the_picture(self):
        """Menü-Hintergrundvideo (Ultra HD) aus HDV: 1440 × 1080 bei 16:9 füllt 3840 × 2160 ohne Balken."""
        from modules.menu_author import uhd_background_command
        with tempfile.TemporaryDirectory() as folder:
            path, out = os.path.join(folder, "src.mov"), os.path.join(folder, "bg.hevc")
            for size, sar, width in (("1440x1080", "4/3", 3840), ("1440x1080", "1/1", 2880)):
                ffmpeg('-f', 'lavfi', '-i', f"color=white:s={size}:r=25:d=0.2,setsar={sar}", '-c:v', 'prores_ks', path)
                subprocess.run(uhd_background_command(path, False, 0.2, 25.0, out), check=True, capture_output=True,
                               creationflags=jobs.NO_WINDOW)
                row = subprocess.run([FFMPEG_PATH, '-v', 'error', '-i', out, '-frames:v', '1', '-vf',
                                      'crop=3840:2:0:1080,format=gray', '-f', 'rawvideo', '-'], capture_output=True,
                                     creationflags=jobs.NO_WINDOW).stdout[:3840]
                self.assertAlmostEqual(sum(v > 128 for v in row), width, delta=8)


@needs_ffmpeg
class Conform2D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="bd3denc_2d_")
        cls.path = os.path.join(cls.dir, "src30.mkv")
        ffmpeg('-f', 'lavfi', '-i', f"testsrc2=s=1920x1080:r=30:d={SECONDS}", '-c:v', 'ffv1', cls.path)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def encode(self, **kw):
        lines = []
        src = jobs.probe_video(self.path)
        job = jobs.build_2d_job(src, **kw)
        ret = jobs.run_job(job, log=lambda text, is_progress=False: lines.append(text))
        self.assertEqual(ret, 0, "\n".join(lines))
        return src, job.outputs[0], lines

    def test_conformed_keeps_duration(self):
        src, out, lines = self.encode()
        self.assertEqual(src.fps_str, "30")
        self.assertTrue(any(l.startswith("[OK] Bildrate 29.97 fps") for l in lines), "\n".join(lines))
        self.assertTrue(jobs.check_fps_conform(out, jobs.NON_BD_FPS["30"], SECONDS, lambda t: None))
        # Farbkennzeichnung BT.709 (Primärfarben, Transfer, Matrix) im SPS
        self.assertEqual(colour(StreamParser(out, "2D").parse().sps[0]), (1, 1, 1))

    def test_check_catches_unconverted_30p(self):
        _, out, _ = self.encode(conform_fps=False)
        msgs = []
        self.assertFalse(jobs.check_fps_conform(out, jobs.NON_BD_FPS["30"], SECONDS, msgs.append))
        self.assertTrue(msgs[0].startswith("[WARNUNG]"))


if __name__ == "__main__":
    unittest.main()
