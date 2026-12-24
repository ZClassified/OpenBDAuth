"""Echtes 1080i im Vorbereiten (v1.52, docs/plaene/interlaced-und-sd.md): Halbbilder erkennen, unverändert kodieren und
mit dem oberen zuerst auf die Disc bringen."""

import os
import shutil
import subprocess
import tempfile
import unittest

from core.meta_builder import MetaBuilder
from core.project_state import MediaTitle, ProjectState
from modules.mux_engine import find_tsmuxer
from modules.prepare import jobs, tasks
from modules.video_tools import VideoTools
from tests.prepare_util import (FFMPEG_PATH, FFPROBE_PATH, ffmpeg, needs_ffmpeg, setUpModule,  # noqa: F401
                                tearDownModule)

SECONDS = 2
MOTION = "testsrc2=s={size}:r={rate}:d={seconds}"


def make_clip(path, order="tff", size="1440x1080", sar="4/3", rate="50", flag=None):
    """Halbbild-Clip aus bewegtem Testbild; order "prog" = Vollbilder. flag: Kennzeichnung (tt/bb/progressive)."""
    source = MOTION.format(size=size, rate=rate, seconds=SECONDS)
    weave = {"tff": "tinterlace=interleave_top,", "bff": "tinterlace=interleave_bottom,", "prog": ""}[order]
    flag = flag or {"tff": "tt", "bff": "bb", "prog": "progressive"}[order]
    field = {"tt": "tff", "bb": "bff", "progressive": "prog"}[flag]
    ffmpeg('-f', 'lavfi', '-i', source, '-vf', f"{weave}setfield={field},setsar={sar}", '-c:v', 'prores_ks',
           '-profile:v', '0', *(['-flags', '+ildct'] if field != "prog" else []), '-field_order', flag, path)


def field_counts(path):
    info = jobs.SourceInfo(path=path, width=1920, height=1080, fps_val=25.0, fps_str="25", gop=25)
    return jobs._count_fields(info, 0, 60)


class Commands(unittest.TestCase):
    def source(self, **kw):
        values = dict(path=os.path.join("C:\\Filme", "a.mov"), width=1920, height=1080, fps_val=25.0, fps_str="25",
                      gop=25, duration=10.0, field_order="tt")
        values.update(kw)
        return jobs.SourceInfo(**values)

    def test_filters(self):
        self.assertEqual(jobs.interlaced_filters(self.source(), "tff"),
                         ["setfield=tff", "scale=1920:1080:interl=1", "format=yuv420p", "setsar=1/1"])
        self.assertEqual(jobs.interlaced_filters(self.source(width=1440, sar="4:3"), "bff"),
                         ["setfield=bff", "scale=interl=1", "format=yuv422p", "fieldorder=tff",
                          "scale=1920:1080:interl=1", "format=yuv420p", "setsar=1/1"])

    def test_height_is_never_scaled(self):
        # auch bei unsinnigem Pixel-Seitenverhältnis (hier 2,37:1) bleiben es 1080 Zeilen
        for kw in (dict(sar="4:3"), dict(width=1440, sar="1:1"), dict(width=1280, sar="3:2")):
            filters = jobs.interlaced_filters(self.source(**kw), "tff")
            self.assertRegex(" ".join(filters), r"scale=\d+:1080:interl=1", kw)

    def test_flag(self):
        for order, scan in (("tt", "tff"), ("tb", "tff"), ("bb", "bff"), ("bt", "bff"), ("progressive", "prog"),
                            ("unknown", "prog"), ("", "prog")):
            self.assertEqual(jobs.flagged_scan(self.source(field_order=order)), scan, order)

    def test_x264_and_override(self):
        cmd = jobs.build_2d_job(self.source()).steps[0].cmd
        params = cmd[cmd.index('-x264-params') + 1]
        self.assertIn(":tff=1:", params)
        self.assertNotIn("fake-interlaced", params)
        self.assertIn("+ildct+ilme", cmd)
        cmd = jobs.build_2d_job(self.source(), scan="prog").steps[0].cmd
        self.assertIn("fake-interlaced=1", cmd[cmd.index('-x264-params') + 1])
        self.assertNotIn("-flags", cmd)

    def test_only_full_hd(self):
        for kw in (dict(width=720, height=576), dict(width=3840, height=2160)):
            with self.assertRaises(ValueError):
                jobs.build_2d_job(self.source(**kw))


@needs_ffmpeg
class Clips(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="openbdauth_1080i_")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.clip = os.path.join(self.dir, "clip.mov")

    def encode(self, **kw):
        lines = []
        job = jobs.build_2d_job(jobs.detect_scan(jobs.probe_video(self.clip)), **kw)
        self.assertEqual(jobs.run_job(job, log=lambda t, is_progress=False: lines.append(t)), 0, "\n".join(lines))
        return job.outputs[0]

    def test_detection(self):
        cases = [(dict(order="tff"), "tff"), (dict(order="bff"), "bff"),
                 (dict(order="prog", rate="25", flag="tt"), "prog"),               # 25p, als interlaced verpackt
                 (dict(order="tff", flag="progressive"), "tff"),                   # falsche Kennzeichnung
                 (dict(order="bff", flag="tt"), "bff"),
                 (dict(order="prog", rate="25"), "prog"),
                 (dict(order="tff", rate="60000/1001", size="1280x1080", sar="3/2"), "tff")]
        for kw, expected in cases:
            make_clip(self.clip, **kw)
            self.assertEqual(jobs.scan_type(jobs.detect_scan(jobs.probe_video(self.clip))), expected, kw)

    def test_film_in_60i_stays_interlaced(self):
        """24p in 60i: Nur zwei von fünf Bildern sind gemischt, trotzdem muss es interlaced bleiben."""
        ffmpeg('-f', 'lavfi', '-i', MOTION.format(size="1440x1080", rate="24000/1001", seconds=SECONDS), '-vf',
               'telecine=pattern=23,setfield=tff', '-c:v', 'prores_ks', '-flags', '+ildct', '-field_order', 'tt',
               self.clip)
        src = jobs.detect_scan(jobs.probe_video(self.clip))
        self.assertEqual((src.fps_str, src.scan), ("29.97", "tff"))

    def test_still_picture_keeps_flag(self):
        ffmpeg('-f', 'lavfi', '-i', 'color=gray:s=1920x1080:r=25:d=1', '-vf', 'setfield=tff', '-c:v', 'prores_ks',
               '-flags', '+ildct', '-field_order', 'tt', self.clip)
        self.assertEqual(jobs.detect_scan(jobs.probe_video(self.clip)).scan, "tff")

    def test_top_field_first_for_both_orders(self):
        for order in ("tff", "bff"):
            make_clip(self.clip, order)
            out = self.encode()
            video = jobs._video_stream(jobs.probe(out))
            self.assertEqual((video['width'], video['height'], video['field_order'], video['sample_aspect_ratio']),
                             (1920, 1080, "tt", "1:1"), order)
            top, bottom, full = field_counts(out)
            self.assertGreater(top, 40, order)              # auch die Bewegung läuft oben zuerst, nicht nur die Angabe
            self.assertEqual((bottom, full), (0, 0), order)

    def test_colours_of_the_fields_stay_apart(self):
        """Oberes Halbbild rot, unteres blau: Nach Skalierung und 4:2:0 darf sich nichts vermischen."""
        ffmpeg('-f', 'lavfi', '-i', 'color=red:s=1440x540:r=25:d=0.4', '-f', 'lavfi', '-i',
               'color=blue:s=1440x540:r=25:d=0.4', '-filter_complex',
               '[0][1]interleave=duration=shortest,format=yuv422p,setpts=N/50/TB,setfield=tff,weave=first_field=top,'
               'setfield=tff,setsar=4/3', '-r', '25', '-c:v', 'prores_ks', '-flags', '+ildct', '-field_order', 'tt',
               self.clip)
        out = self.encode(scan="tff")
        for field, (strong, weak) in (("top", (0, 2)), ("bottom", (2, 0))):
            rgb = subprocess.run([FFMPEG_PATH, '-v', 'error', '-i', out, '-vf',
                                  f"field={field},crop=2:2:960:270,format=yuv444p,format=rgb24", '-frames:v', '1',
                                  '-f', 'rawvideo', '-'], capture_output=True, creationflags=jobs.NO_WINDOW).stdout
            self.assertGreater(rgb[strong], 200, (field, list(rgb[:3])))
            self.assertLess(rgb[weak], 50, (field, list(rgb[:3])))

    @unittest.skipUnless(find_tsmuxer(), "tsMuxeR nicht gefunden")
    def test_on_the_disc(self):
        """Nach dem Muxen: 1080i in der Clip-Info und jedes Bild im gleichen Abstand (Quelle: unteres zuerst)."""
        for rate, attribute, step in (("50", 0x43, 0.04), ("60000/1001", 0x44, 1001 / 30000)):
            make_clip(self.clip, "bff", rate=rate)
            out = self.encode()
            title = MediaTitle(name="Film")
            title.video_base = out
            title.video_details = VideoTools().probe_video_details(out)
            title.fps = title.video_details["fps"]
            self.assertTrue(title.video_details["is_interlaced"])
            self.assertEqual(title.video_details["warnings"], [])
            meta = os.path.join(self.dir, "film.meta")
            with open(meta, "w", encoding="utf-8") as f:
                f.write(MetaBuilder(ProjectState()).generate_title_meta_content(title))
            disc = os.path.join(self.dir, "disc" + rate[:2])
            subprocess.run([find_tsmuxer(), meta, disc], check=True, capture_output=True, creationflags=jobs.NO_WINDOW)
            with open(os.path.join(disc, "BDMV", "CLIPINF", os.listdir(os.path.join(disc, "BDMV", "CLIPINF"))[0]),
                      "rb") as f:
                self.assertIn(bytes([0x1B, attribute, 0x30]), f.read())
            stream = os.path.join(disc, "BDMV", "STREAM")
            text = subprocess.run([FFPROBE_PATH, '-v', 'error', '-select_streams', 'v', '-show_entries',
                                   'packet=pts_time', '-of', 'csv=p=0',
                                   os.path.join(stream, next(n for n in os.listdir(stream) if n.endswith(".m2ts")))],
                                  capture_output=True, text=True, creationflags=jobs.NO_WINDOW).stdout
            times = sorted(float(line.strip(", ")) for line in text.split() if line.strip(", "))
            self.assertGreaterEqual(len(times), SECONDS * 25)
            for a, b in zip(times, times[1:]):
                self.assertAlmostEqual(b - a, step, delta=0.001)

    def test_task_from_file(self):
        make_clip(self.clip, "bff")
        task = tasks.create_task(self.clip)
        self.assertEqual((tasks.scan_of(task), tasks.scan_hint(task)), ("bff", "prep_hint_scan_kept"))
        task.scan = "prog"
        self.assertEqual(tasks.scan_hint(task), "prep_hint_scan_manual")
        self.assertEqual(tasks.task_from_dict(tasks.task_to_dict(task)), task)


if __name__ == "__main__":
    unittest.main()
