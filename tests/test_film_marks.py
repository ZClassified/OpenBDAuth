# tests/test_film_marks.py
"""Kapitelmarken am Filmanfang und kurz vor dem Ende (Issues #5 und #20): „Nächstes Kapitel“ führt immer weiter."""

import os
import struct
import subprocess
import tempfile
import unittest

from core.disc_edit import add_film, add_nav_button
from core.disc_model import Chapter, Track
from core.meta_builder import MetaBuilder
from core.project_state import MediaTitle, ProjectState
from modules.bdsim.disc import read_playlist
from modules.bdsim.player import Player, STATE_FILM
from modules.external_tools import FFMPEG, find_tool
from modules.mpls.film_marks import add_end_mark, with_start_mark
from modules.mux_engine import find_tsmuxer
from modules.sim_disc import build_film_mpls
from tests.test_sim_disc import SimDiscTestCase, make_project


class TestStartMark(unittest.TestCase):
    def test_missing_start_is_added(self):
        self.assertEqual(with_start_mark(["00:00:20.500"]), ["00:00:00.000", "00:00:20.500"])

    def test_existing_or_no_chapters_stay(self):
        for chapters in (["00:00:00.000", "00:10:00.000"], ["00:00:00.040"], []):
            self.assertEqual(with_start_mark(chapters), chapters)

    def test_meta_file(self):
        title = MediaTitle()
        title.video_base = "film.264"
        title.chapters = ["00:00:20.500"]
        meta = MetaBuilder(ProjectState()).generate_title_meta_content(title)
        self.assertIn("--custom-chapters=00:00:00.000;00:00:20.500", meta)


class TestEndMark(unittest.TestCase):
    def marks(self, seconds, chapters, is_3d=False):
        data = add_end_mark(build_film_mpls("00000", seconds, 23.976, [(0x81, "deu")], [], chapters, is_3d))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "00001.mpls")
            with open(path, "wb") as f:
                f.write(data)
            pl = read_playlist(path, 1)
        self.assertEqual(pl.is_3d, is_3d)
        return [round((m.time - pl.items[0].in_time) / 45000, 3) for m in pl.marks]

    def test_added_one_second_before_the_end(self):
        self.assertEqual(self.marks(22.0, [0.0]), [0.0, 21.0])
        self.assertEqual(self.marks(600.0, [0.0, 300.0]), [0.0, 300.0, 599.0])

    def test_own_chapter_near_the_end_is_enough(self):
        self.assertEqual(self.marks(22.0, [0.0, 20.5]), [0.0, 20.5])

    def test_short_film_stays(self):
        self.assertEqual(self.marks(4.0, [0.0]), [0.0])

    def test_extension_data_moves_along(self):
        before = build_film_mpls("00000", 60.0, 23.976, [], [], [0.0], is_3d=True)
        after = add_end_mark(before)
        old, new = (struct.unpack(">I", d[16:20])[0] for d in (before, after))
        self.assertEqual(before[old:], after[new:])
        self.assertEqual(new, old + 14)          # wie tsMuxeR, ohne Auffüllen
        self.assertEqual(self.marks(60.0, [0.0], is_3d=True), [0.0, 59.0])

    def test_applied_once_and_garbage_untouched(self):
        once = add_end_mark(build_film_mpls("00000", 60.0, 23.976, [], [], [0.0]))
        self.assertEqual(add_end_mark(once), once)
        for data in (b"", b"MPLS0200", b"nope" * 20):
            self.assertEqual(add_end_mark(data), data)


class TestNextChapterInSimulator(SimDiscTestCase):
    def two_films(self, chapters):
        project, film = make_project(audio=("deu",), subs=())
        film.chapters = [Chapter(f"c{i}", t) for i, t in enumerate(chapters)]
        film.video_details = {"duration_s": 22.0}
        second = add_film(project, "Zweiter", (0.0, 0.0))
        second.video_base = "zweiter.264"
        second.audio_tracks = [Track(id="b1", path="b.ac3", lang="deu")]
        film.end_target = second.id
        add_nav_button(project, project.main_menu.id, "ZWEI", second.id)
        _, disc = self.simulate(project)
        self.assert_clean(disc)
        p = Player(disc)
        p.insert_disc()
        p.activate_button(1)
        self.assertEqual((p.state, p.playlist_id), (STATE_FILM, 1))
        return p

    def test_next_leads_to_the_next_film(self):
        """Eckis Fall: ein Kapitel kurz vor dem Ende; dazu ganz ohne Kapitel."""
        for chapters in (["00:00:20.500"], []):
            p = self.two_films(chapters)
            self.assertEqual(p.chapter_position(), (1, 2))
            p.skip_chapter(1)
            self.assertEqual((p.state, p.playlist_id), (STATE_FILM, 2))

    def test_chapters_in_between(self):
        p = self.two_films(["00:00:10.000"])
        p.skip_chapter(1)
        self.assertEqual((p.playlist_id, p.chapter_position()), (1, (2, 3)))
        p.skip_chapter(1)
        self.assertEqual(p.playlist_id, 2)


@unittest.skipUnless(find_tsmuxer() and find_tool(FFMPEG), "tsMuxeR und ffmpeg werden benötigt")
class TestRealExport(unittest.TestCase):
    def test_both_films_on_the_disc(self):
        from core.disc_adapter import build_export_plan
        from modules.disc_export import export_disc
        with tempfile.TemporaryDirectory() as tmp:
            video = os.path.join(tmp, "film.264")
            subprocess.run([find_tool(FFMPEG), "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            "testsrc2=size=1920x1080:rate=24000/1001", "-t", "12", "-c:v", "libx264",
                            "-preset", "veryfast", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
                            "-x264-params", "keyint=24:min-keyint=1:bframes=0", "-f", "h264", video], check=True)
            project, film = make_project(audio=(), subs=())
            film.video_base, film.chapters = video, [Chapter("c1", "00:00:06.000")]
            second = add_film(project, "Zweiter", (0.0, 0.0))
            second.video_base = video
            add_nav_button(project, project.main_menu.id, "ZWEI", second.id)
            root = os.path.join(tmp, "DISC")
            os.makedirs(root)
            project.settings.output_path, project.settings.export_format = root, "folder"
            project.main_menu.background.duration = 5.0
            plan = build_export_plan(project)
            ok, msg = export_disc(plan.project_state, lambda m: None, lambda p: None, plan.pages_specs)
            self.assertTrue(ok, msg)
            for folder in ("PLAYLIST", os.path.join("BACKUP", "PLAYLIST")):
                for number, starts in ((1, [0.0, 6.0]), (2, [0.0])):
                    pl = read_playlist(os.path.join(root, "BDMV", folder, f"{number:05d}.mpls"), number)
                    times = [(m.time - pl.items[0].in_time) / 45000 for m in pl.marks]
                    self.assertEqual([round(t, 2) for t in times[:-1]], starts)
                    self.assertAlmostEqual(pl.seconds_to_end(len(times) - 1), 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
