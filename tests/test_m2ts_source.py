# tests/test_m2ts_source.py
"""
Video aus .m2ts/.mts (Issue #4, z. B. AVCHD-Camcorder): tsMuxeR nimmt eine Spur aus einem TS-Container nur mit
track=<PID>, sonst bricht es mit „For streams inside TS/M2TS container need track parameter“ ab. Der Codec kommt aus
der Datei. Übernommen wird nur das Video; Ton und Untertitel im Container bleiben außen vor (kein Demux).
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.media_import import classify_file, KIND_VIDEO
from core.meta_builder import MetaBuilder
from modules.external_tools import find_tool, TSMUXER
from tests.prepare_util import ffmpeg, needs_ffmpeg, needs_x265

TSMUXER_PATH = find_tool(TSMUXER)
needs_tsmuxer = unittest.skipUnless(TSMUXER_PATH, "tsMuxeR nicht gefunden")


def make_m2ts(path, codec="libx264", pid=None):
    args = ['-f', 'lavfi', '-i', "testsrc2=s=1920x1080:r=24000/1001:d=0.5", '-pix_fmt', 'yuv420p',
            '-c:v', codec, '-preset', 'ultrafast']
    if codec == "libx265":
        args += ['-x265-params', 'log-level=error']
    if pid is not None:
        args += ['-streamid', f'0:{pid}']
    ffmpeg(*args, '-f', 'mpegts', '-mpegts_m2ts_mode', '1', path)


class TestImport(unittest.TestCase):
    def test_camcorder_extensions_are_video(self):
        for name in ("clip.m2ts", "00001.MTS", "clip.mts"):
            self.assertEqual(classify_file(name), KIND_VIDEO, name)


class TestTrackFallback(unittest.TestCase):
    def test_unreadable_pid_uses_bd_video_pid(self):
        with patch("modules.video_tools.VideoTools.probe_ts_video_track",
                   return_value={"pid": None, "codec_name": ""}):
            line = MetaBuilder._video_line("C:\\x\\clip.mts", "23.976")
        self.assertEqual(line, 'V_MPEG4/ISO/AVC, "C:/x/clip.mts", fps=23.976, insertSEI, contSPS, track=4113')

    def test_elementary_streams_unchanged(self):
        self.assertEqual(MetaBuilder._video_line("a.264", "25"), 'V_MPEG4/ISO/AVC, "a.264", fps=25, insertSEI, contSPS')
        self.assertEqual(MetaBuilder._video_line("a.hevc", "25"), 'V_MPEGH/ISO/HEVC, "a.hevc", fps=25')


@needs_ffmpeg
class TestRealFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_pid_from_file(self):
        path = os.path.join(self.tmp, "cam.mts")
        make_m2ts(path, pid=0x1011)
        line = MetaBuilder._video_line(path, "23.976")
        self.assertTrue(line.startswith("V_MPEG4/ISO/AVC, "), line)
        self.assertTrue(line.endswith(", track=4113"), line)

    def test_other_pid(self):
        path = os.path.join(self.tmp, "other.m2ts")
        make_m2ts(path, pid=0x1100)
        self.assertTrue(MetaBuilder._video_line(path, "23.976").endswith(", track=4352"))

    @needs_x265
    def test_hevc_codec_from_file(self):
        path = os.path.join(self.tmp, "uhd.m2ts")
        make_m2ts(path, codec="libx265")
        line = MetaBuilder._video_line(path, "23.976")
        self.assertTrue(line.startswith("V_MPEGH/ISO/HEVC, "), line)
        self.assertIn(", track=", line)

    @needs_tsmuxer
    def test_tsmuxer_accepts_meta(self):
        """Gegenprobe mit tsMuxeR: ohne track= der Fehler aus Issue #4, mit der neuen Zeile eine Disc."""
        src = os.path.join(self.tmp, "cam.m2ts")
        make_m2ts(src)
        title = SimpleNamespace(video_base=src, fps=23.976, video_details={"height": 1080}, audio_tracks=[],
                                subtitle_tracks=[], chapters=[])
        state = SimpleNamespace(uhd=False, project_name="", enable_menu=True, titles=[title])
        meta = os.path.join(self.tmp, "film.meta")
        MetaBuilder(state).save_meta_file(meta)
        out = os.path.join(self.tmp, "disc")
        result = subprocess.run([TSMUXER_PATH, meta, out], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(os.path.isfile(os.path.join(out, "BDMV", "STREAM", "00000.m2ts")))


if __name__ == "__main__":
    unittest.main()
