"""Echtes 1080i im Vorbereiten (v1.52, docs/plaene/interlaced-und-sd.md): Halbbilder erkennen, unverändert kodieren und
mit dem oberen zuerst auf die Disc bringen. Dazu natives SD (576i/480i)."""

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
        for kw in (dict(width=720, height=608), dict(width=720, height=576, fps_str="24.5"), dict(width=3840, height=2160)):
            with self.assertRaises(ValueError):
                jobs.build_2d_job(self.source(**kw))


class SdCommands(unittest.TestCase):
    def source(self, w=720, h=576, **kw):
        fps = {576: ("25", 25.0, 25), 480: ("29.97", 30000 / 1001, 30), 486: ("29.97", 30000 / 1001, 30)}[h]
        values = dict(path=os.path.join("C:\\Filme", "a.avi"), width=w, height=h, fps_str=fps[0], fps_val=fps[1],
                      gop=fps[2], duration=10.0, field_order="bb")
        values.update(kw)
        return jobs.SourceInfo(**values)

    def test_aspect(self):
        for (w, h, sar), aspect in (((720, 576, "64:45"), "16:9"), ((720, 576, "16:11"), "16:9"),
                                    ((720, 576, "16:15"), "4:3"), ((720, 480, "8:9"), "4:3"),
                                    ((720, 480, "32:27"), "16:9"), ((720, 480, "40:33"), "16:9"),
                                    ((720, 576, ""), "4:3"), ((720, 576, "1:1"), "4:3"), ((704, 576, "16:11"), "16:9"),
                                    ((768, 576, ""), "4:3"), ((768, 576, "1:1"), "4:3"), ((640, 480, "4:3"), "16:9")):
            src = self.source(w, h, sar=sar)
            self.assertEqual(jobs.sd_aspect(src), aspect, (w, h, sar))
            for other in jobs.ASPECTS:
                self.assertEqual(jobs.sd_aspect(jobs.with_aspect(src, other)), other)

    def test_filters(self):
        self.assertEqual(jobs.sd_filters(self.source(sar="64:45"), "bff"),
                         ["setfield=bff", "scale=interl=1", "format=yuv422p", "fieldorder=tff", "scale=interl=1",
                          "format=yuv420p", "setsar=16/11"])
        self.assertEqual(jobs.sd_filters(self.source(704, 576), "tff"),
                         ["setfield=tff", "scale=interl=1", "format=yuv420p", "pad=720:576:(ow-iw)/2:0", "setsar=12/11"])
        self.assertEqual(jobs.sd_filters(self.source(720, 486), "tff")[0], "crop=720:480:0:4")
        # Quadratische Pixel (Capture-Karten): Breite auf 704, die Zeilen bleiben
        self.assertEqual(jobs.sd_filters(self.source(768, 576), "tff"),
                         ["setfield=tff", "scale=704:576:interl=1", "format=yuv420p", "pad=720:576:(ow-iw)/2:0",
                          "setsar=12/11"])
        self.assertFalse(jobs.assumed_4_3(self.source(768, 576)))

    def test_full_range(self):
        """0–255 wird auf 16–235 umgerechnet, Halbbilder bleiben dabei getrennt. MJPEG von Capture-Karten (SD mit
        Halbbildern) enthält schon 16–235 und behält seine Werte."""
        def filters(**kw):
            cmd = jobs.build_2d_job(self.source(768, 576, **kw)).steps[0].cmd
            return cmd[cmd.index('-vf') + 1]
        self.assertTrue(filters(full_range=True).startswith("scale=in_range=pc:out_range=tv:interl=1,setfield=bff"))
        self.assertTrue(filters(full_range=True, codec="MJPEG").startswith("scale=out_range=pc:interl=1,"))
        self.assertTrue(filters(full_range=True, codec="MJPEG", field_order="").startswith(
            "scale=in_range=pc:out_range=tv:interl=0,scale="))
        self.assertNotIn("out_range", filters())

    def test_type_1_dv_avi_rate(self):
        """DV-AVI vom Typ 1: ffprobe nennt als avg_frame_rate seine Zeitbasis (60000), es zählt r_frame_rate."""
        self.assertEqual(jobs.parse_fps({"avg_frame_rate": "60000/1", "r_frame_rate": "25/1"})[1], "25")
        self.assertEqual(jobs.parse_fps({"avg_frame_rate": "28/1", "r_frame_rate": "30/1"})[1], "28.0")

    def test_interlaced_is_always_sd(self):
        for src, name in ((self.source(), "bt470bg"), (self.source(h=480), "smpte170m")):
            cmd = jobs.build_2d_job(src).steps[0].cmd
            self.assertEqual(cmd[cmd.index('-b:v') + 1:cmd.index('-b:v') + 4], ['8M', '-maxrate', '15M'])
            self.assertEqual(cmd[cmd.index('-colorspace') + 1], name)
            self.assertIn(f"colorprim={name}:transfer={name}:colormatrix={name}", cmd[cmd.index('-x264-params') + 1])

    def test_progressive_choice(self):
        src = self.source(field_order="progressive", sar="64:45")
        task = tasks.PrepareTask(id="a", source=src.path, kind=tasks.KIND_2D, video=src)
        self.assertEqual(tasks.resolution_options(task), ("1080", "sd"))
        self.assertIn("scale=1920:1080", " ".join(tasks.build_job(task).steps[0].cmd))      # Vorgabe wie bisher
        tasks.set_resolution(task, "sd")
        cmd = tasks.build_job(task).steps[0].cmd
        self.assertIn("setsar=16/11", cmd[cmd.index('-vf') + 1])
        self.assertIn("fake-interlaced=1", cmd[cmd.index('-x264-params') + 1])
        task.aspect = "4:3"
        cmd = tasks.build_job(task).steps[0].cmd
        self.assertIn("setsar=12/11", cmd[cmd.index('-vf') + 1])
        tasks.set_resolution(task, "1080")
        self.assertIn("scale=1440:1080", " ".join(tasks.build_job(task).steps[0].cmd))      # gilt auch beim Hochrechnen

    def test_wrong_rate_has_no_sd(self):
        src = self.source(field_order="progressive", fps_str="23.976", fps_val=24000 / 1001, gop=24)
        self.assertIsNone(jobs.sd_height(src))
        with self.assertRaises(ValueError):
            jobs.build_2d_job(src, target_sd=True)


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

    def test_fine_patterns_are_no_fields(self):
        """testsrc2 in SD: Die feinen Muster misst idet bei rund zwei Dritteln der Bilder als Halbbilder."""
        ffmpeg('-f', 'lavfi', '-i', 'testsrc2=s=720x576:r=25:d=2', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset',
               'ultrafast', self.clip)
        self.assertEqual(jobs.scan_type(jobs.detect_scan(jobs.probe_video(self.clip))), "prog")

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

    @unittest.skipUnless(find_tsmuxer(), "tsMuxeR nicht gefunden")
    def test_sd_on_the_disc(self):
        """576i und 480i, 16:9 und 4:3, Halbbilder und Vollbilder: Format und Seitenverhältnis in der Clip-Info."""
        cases = [("bff", "720x576", "64/45", "50", 0x23, 0x30), ("bff", "720x576", "16/15", "50", 0x23, 0x20),
                 ("bff", "720x480", "32/27", "60000/1001", 0x14, 0x30), ("tff", "720x480", "8/9", "60000/1001", 0x14, 0x20),
                 ("prog", "720x576", "64/45", "25", 0x23, 0x30), ("bff", "720x486", "9/10", "60000/1001", 0x14, 0x20)]
        for i, (order, size, sar, rate, attribute, aspect) in enumerate(cases):
            with self.subTest(size=size, sar=sar, order=order):
                make_clip(self.clip, order, size=size, sar=sar, rate=rate)
                out = self.encode(target_sd=True)
                if order != "prog":
                    top, bottom, _full = field_counts(out)
                    self.assertGreater(top, 40)
                    self.assertEqual(bottom, 0)
                details = VideoTools().probe_video_details(out)
                self.assertTrue(details["is_interlaced"])
                self.assertEqual((details["width"], details["height"]), (720, 576 if attribute == 0x23 else 480))
                self.assertEqual(details["warnings"], [])
                title = MediaTitle(name="Film")
                title.video_base, title.video_details, title.fps = out, details, details["fps"]
                meta, disc = os.path.join(self.dir, "sd.meta"), os.path.join(self.dir, f"sd{i}")
                with open(meta, "w", encoding="utf-8") as f:
                    f.write(MetaBuilder(ProjectState()).generate_title_meta_content(title))
                subprocess.run([find_tsmuxer(), meta, disc], check=True, capture_output=True,
                               creationflags=jobs.NO_WINDOW)
                folder = os.path.join(disc, "BDMV", "CLIPINF")
                with open(os.path.join(folder, os.listdir(folder)[0]), "rb") as f:
                    self.assertIn(bytes([0x1B, attribute, aspect]), f.read())

    def test_mjpeg_from_a_capture_card(self):
        """768×576, Halbbilder ohne Kennzeichnung, Helligkeit 16–235 in einer als 0–255 gekennzeichneten Datei:
        wird 576i, die Werte bleiben."""
        clip = os.path.join(self.dir, "capture.avi")
        ffmpeg('-f', 'lavfi', '-i', MOTION.format(size="768x576", rate="50", seconds=SECONDS), '-vf',
               'tinterlace=interleave_top,drawbox=0:0:200:200:white:fill,drawbox=0:200:200:200:black:fill,'
               'scale=in_range=tv:out_range=tv:interl=1,format=yuv422p,setparams=range=pc', '-pix_fmt', 'yuvj422p',
               '-c:v', 'mjpeg', '-q:v', '2', clip)
        src = jobs.detect_scan(jobs.probe_video(clip))
        self.assertEqual((src.scan, src.full_range, jobs.sd_height(src)), ("tff", True, 576))
        job = jobs.build_2d_job(src, out_dir=self.dir)
        self.assertEqual(jobs.run_job(job, log=lambda *a, **k: None), 0)
        out = jobs.probe_video(job.outputs[0])
        self.assertEqual((out.width, out.height, out.sar, out.field_order, out.full_range),
                         (720, 576, "12:11", "tt", False))
        for y, expected in ((100, 235), (300, 16)):
            luma = subprocess.run([FFMPEG_PATH, '-v', 'error', '-i', job.outputs[0], '-vf',
                                   f"extractplanes=y,crop=2:2:100:{y}",
                                   '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True,
                                  creationflags=jobs.NO_WINDOW).stdout
            self.assertAlmostEqual(luma[0], expected, delta=3)

    def test_menu_background_video(self):
        """Preflight: Hintergrundvideo in SD oder mit dem unteren Halbbild zuerst passt nicht ins Menü."""
        from core import preflight
        from core.disc_edit import starter_project
        for size, order, expected in (("1920x1080", "tff", 0), ("1920x1080", "bff", 1), ("720x576", "bff", 2)):
            path = os.path.join(self.dir, f"{size}{order}.264")
            weave = "interleave_top" if order == "tff" else "interleave_bottom"
            ffmpeg('-f', 'lavfi', '-i', MOTION.format(size=size, rate="50", seconds=1), '-vf',
                   f'tinterlace={weave},setfield={order}', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset',
                   'ultrafast', '-flags', '+ildct+ilme', '-x264-params', f'{order}=1', path)
            project = starter_project()
            menu = project.main_menu
            menu.background.video = path
            texts = [i.message for i in preflight.run_preflight(project) if "Hintergrundvideo" in i.message]
            self.assertEqual(len(texts), expected, texts)
            self.assertFalse([i for i in preflight.run_preflight(project, check_files=False)
                              if "Hintergrundvideo" in i.message])

    def test_task_from_file(self):
        make_clip(self.clip, "bff")
        task = tasks.create_task(self.clip)
        self.assertEqual((tasks.scan_of(task), tasks.scan_hint(task)), ("bff", "prep_hint_scan_kept"))
        task.scan = "prog"
        self.assertEqual(tasks.scan_hint(task), "prep_hint_scan_manual")
        self.assertEqual(tasks.task_from_dict(tasks.task_to_dict(task)), task)


if __name__ == "__main__":
    unittest.main()
