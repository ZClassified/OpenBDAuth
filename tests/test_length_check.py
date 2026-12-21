# tests/test_length_check.py
"""Längenprüfung (Issue #7): Ton, Untertitel und Kapitel gegen die Länge des Bildes."""

import os
import shutil
import struct
import subprocess
import tempfile
import unittest

from core.disc_model import Chapter, DiscProject, FilmNode, Track
from core.length_check import AUDIO, CHAPTERS, SUBTITLE, film_hints, format_span
from core.media_length import AUDIO as K_AUDIO, VIDEO as K_VIDEO, SUBTITLE as K_SUB, LengthCache, file_signature, \
    measure, sup_span
from core.preflight import run_preflight, WARNING
from core.translations import set_ui_language
from modules.external_tools import FFMPEG, find_tool


def _srt(cues):
    lines = []
    for i, (start, end) in enumerate(cues, start=1):
        lines += [str(i), f"{_ts(start)} --> {_ts(end)}", "Text", ""]
    return "\n".join(lines)


def _ts(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _sup_segment(pts_seconds, seg_type=0x80, payload=b""):
    pts = int(pts_seconds * 90000)
    return b"PG" + struct.pack(">II", pts, pts) + bytes([seg_type]) + struct.pack(">H", len(payload)) + payload


class LengthTestCase(unittest.TestCase):
    def setUp(self):
        set_ui_language("de")
        self.tmp = tempfile.mkdtemp()
        self.cache = LengthCache()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def file(self, name, content=b"x"):
        path = os.path.join(self.tmp, name)
        with open(path, "wb" if isinstance(content, bytes) else "w", **({} if isinstance(content, bytes)
                                                                       else {"encoding": "utf-8"})) as f:
            f.write(content)
        return path

    def video(self, seconds, fps=25.0):
        path = self.file("film.264")
        self.cache.put(path, K_VIDEO, file_signature(path), frames=int(round(seconds * fps)))
        return path

    def audio(self, name, seconds):
        path = self.file(name)
        self.cache.put(path, K_AUDIO, file_signature(path), seconds=seconds)
        return path

    def subtitle(self, name, cues):
        path = self.file(name, _srt(cues))
        self.assertTrue(measure(path, K_SUB, self.cache))
        return path

    def film(self, seconds=1200.0, audio=(), subs=(), chapters=()):
        film = FilmNode(id="f1", name="Hauptfilm", fps=25.0, video_base=self.video(seconds))
        film.audio_tracks = [Track(f"a{i}", p, "deu") for i, p in enumerate(audio)]
        film.subtitle_tracks = [Track(f"s{i}", p, "deu") for i, p in enumerate(subs)]
        film.chapters = [Chapter(f"c{i}", t) for i, t in enumerate(chapters)]
        return film


class TestAudio(LengthTestCase):
    def test_small_difference_is_fine(self):
        for delta in (0.0, -0.4, 0.4):
            film = self.film(audio=[self.audio(f"t{delta}.ac3", 1200.0 + delta)])
            self.assertEqual(film_hints(film, self.cache), [])

    def test_shorter_and_longer(self):
        film = self.film(audio=[self.audio("short.ac3", 1197.0), self.audio("long.ac3", 1203.0)])
        hints = film_hints(film, self.cache)
        self.assertEqual([(h.kind, h.ref) for h in hints], [(AUDIO, "a0"), (AUDIO, "a1")])
        self.assertEqual(hints[0].short_text(), "3,0 s kürzer als das Bild")
        self.assertEqual(hints[1].short_text(), "3,0 s länger als das Bild")

    def test_trailer_audio_on_main_film(self):
        film = self.film(seconds=7200.0, audio=[self.audio("trailer.ac3", 150.0)])
        self.assertEqual(film_hints(film, self.cache)[0].short_text(), "1:57:30 kürzer als das Bild")

    def test_unknown_lengths_say_nothing(self):
        film = self.film(audio=[self.file("unmeasured.ac3")], chapters=["05:00:00.000"])
        film.video_base = self.file("other.264")          # Bild noch nicht gemessen
        self.assertEqual(film_hints(film, self.cache), [])

    def test_changed_file_is_measured_again(self):
        path = self.audio("t.ac3", 1100.0)
        with open(path, "ab") as f:
            f.write(b"more")
        self.assertIsNone(self.cache.audio_seconds(path))


class TestSubtitles(LengthTestCase):
    def test_ending_early_is_normal(self):
        film = self.film(subs=[self.subtitle("de.srt", [(10, 12), (600, 603)])])
        self.assertEqual(film_hints(film, self.cache), [])

    def test_after_the_end(self):
        film = self.film(subs=[self.subtitle("de.srt", [(10, 12), (1199, 1205)])])
        hint, = film_hints(film, self.cache)
        self.assertEqual((hint.kind, hint.hour_offset), (SUBTITLE, False))
        self.assertEqual(hint.short_text(), "endet 5,0 s nach dem Filmende")

    def test_timeline_start_one_hour(self):
        film = self.film(subs=[self.subtitle("de.srt", [(3610, 3612), (4700, 4703)])])
        hint, = film_hints(film, self.cache)
        self.assertTrue(hint.hour_offset)
        self.assertIn("Startzeit 01:00:00?", hint.short_text())
        self.assertIn("vermutlich die Startzeit der Timeline", hint.message(film))

    def test_hour_times_inside_long_film(self):
        film = self.film(seconds=7200.0, subs=[self.subtitle("de.srt", [(3610, 3612), (4700, 4703)])])
        self.assertEqual(film_hints(film, self.cache), [])

    def test_sup_times(self):
        path = self.file("de.sup", _sup_segment(10.0, 0x16, b"\0" * 4) + _sup_segment(1210.5) +
                         _sup_segment(1300.0, 0x16) + _sup_segment(1300.0))
        self.assertEqual(sup_span(path), {"first": 10.0, "last": 1300.0})
        self.assertTrue(measure(path, K_SUB, self.cache))
        hint, = film_hints(self.film(subs=[path]), self.cache)
        self.assertEqual(hint.short_text(), "endet 1:40 nach dem Filmende")


class TestChapters(LengthTestCase):
    def test_inside_the_film(self):
        self.assertEqual(film_hints(self.film(chapters=["00:00:00.000", "00:19:59.000"]), self.cache), [])

    def test_after_the_end(self):
        hint, = film_hints(self.film(chapters=["00:00:00.000", "00:10:00.000", "00:21:00.000"]), self.cache)
        self.assertEqual((hint.kind, hint.number, hint.count, hint.hour_offset), (CHAPTERS, 3, 1, False))
        self.assertEqual(hint.short_text(), "Kapitel 3 liegt nach dem Filmende")

    def test_resolve_timeline_from_edl(self):
        hint, = film_hints(self.film(chapters=["01:00:00.000", "01:05:00.000", "01:15:00.000"]), self.cache)
        self.assertEqual((hint.number, hint.count, hint.hour_offset), (1, 3, True))
        self.assertEqual(hint.short_text(),
                         "3 Kapitel liegen nach dem Filmende (ab Kapitel 1) – Startzeit 01:00:00?")


class TestPreflight(LengthTestCase):
    def test_warning_names_film_and_track(self):
        from unittest import mock
        film = self.film(audio=[self.audio("trailer.ac3", 150.0)])
        with mock.patch("core.media_length.LENGTHS", self.cache):
            issues = [i for i in run_preflight(DiscProject(films=[film])) if "Tonspur" in i.message]
        self.assertEqual([i.level for i in issues], [WARNING])
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].node_id, "f1")
        self.assertIn("Film „Hauptfilm“, Tonspur 1 (trailer.ac3): 17:30 kürzer als das Bild", issues[0].message)


class TestFormat(unittest.TestCase):
    def test_spans(self):
        set_ui_language("en")
        try:
            self.assertEqual(format_span(4.25), "4.2 s")
            self.assertEqual(format_span(725), "12:05")
            self.assertEqual(format_span(3733), "1:02:13")
        finally:
            set_ui_language("de")


class TestCache(LengthTestCase):
    def test_saved_and_loaded(self):
        store = os.path.join(self.tmp, "cache", "lengths.json")
        cache = LengthCache(store)
        path = self.file("a.ac3")
        cache.put(path, K_AUDIO, file_signature(path), seconds=12.5)
        self.assertEqual(LengthCache(store).audio_seconds(path), 12.5)
        self.assertIsNone(LengthCache(store).video_seconds(path, 25))     # andere Art

    def test_video_seconds_follow_frame_rate(self):
        path = self.video(100.0, fps=25.0)            # 2500 Bilder
        self.assertAlmostEqual(self.cache.video_seconds(path, 24.0), 2500 / 24)


@unittest.skipUnless(find_tool(FFMPEG), "ffmpeg fehlt")
class TestMeasureReal(LengthTestCase):
    def test_audio_and_video(self):
        ffmpeg = find_tool(FFMPEG)
        ac3 = os.path.join(self.tmp, "t.ac3")
        h264 = os.path.join(self.tmp, "t.264")
        subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i", "sine=duration=7", "-c:a", "ac3", ac3],
                       check=True)
        subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i", "testsrc=duration=3:rate=25:size=320x240",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", h264], check=True)
        self.assertTrue(measure(ac3, K_AUDIO, self.cache))
        self.assertTrue(measure(h264, K_VIDEO, self.cache))
        self.assertAlmostEqual(self.cache.audio_seconds(ac3), 7.0, delta=0.1)
        self.assertAlmostEqual(self.cache.video_seconds(h264, 25.0), 3.0, delta=0.05)


class TestService(LengthTestCase):
    def test_measures_each_file_once(self):
        from PySide6.QtWidgets import QApplication
        from gui.studio.lengths import LengthService
        QApplication.instance() or QApplication([])
        calls = []

        def fake(path, kind):
            calls.append((os.path.basename(path), kind))
            if kind == K_AUDIO:
                self.cache.put(path, kind, file_signature(path), seconds=5.0)
                return True
            return False                                 # Untertitel: nicht messbar

        service = LengthService(self.cache, fake)
        film = self.film(audio=[self.file("a.ac3")], subs=[self.file("s.srt", "kaputt")])
        film.audio_tracks.append(Track("x", os.path.join(self.tmp, "fehlt.ac3"), "deu"))
        project = DiscProject(films=[film])
        service.request(project)
        self.assertTrue(service.wait_idle())
        service.request(project)                          # gemessen bzw. nicht messbar: kein zweiter Versuch
        self.assertTrue(service.wait_idle())
        service.stop()
        self.assertEqual(sorted(calls), [("a.ac3", K_AUDIO), ("s.srt", K_SUB)])
        self.assertFalse(service.is_pending(film.audio_tracks[0].path))
