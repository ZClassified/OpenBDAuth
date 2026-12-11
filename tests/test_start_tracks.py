# tests/test_start_tracks.py
"""
Ton und Untertitel beim Filmstart (v1.41, Issue #2): je Film eine feste Spur oder „Player entscheidet“.
Reihenfolge: Wahl des Zuschauers (Sprachmenü, Fernbedienung), Vorgabe des Films, Player. Geprüft am Player des
Simulators mit der Simulations-Disc, dazu Projektdatei, Meta-Datei für Discs ohne Menü und die Oberfläche.
"""

import os
import tempfile
import unittest

from core import disc_edit
from core.disc_adapter import build_export_plan
from core.disc_edit import add_film, add_nav_button, add_track, TRACK_AUDIO, TRACK_SUBTITLE
from core.disc_model import DiscProject
from core.menu_templates import create_language_menus
from core.meta_builder import MetaBuilder
from modules.bdmv.movie_object_generator import build_standard_movie_objects, StartTracks, cmd_set_stream
from modules.bdsim.explore import explore
from modules.bdsim.hdmv import PSR_PRIMARY_AUDIO, PSR_PG_STREAM
from modules.bdsim.player import Player, STATE_FILM, STATE_MENU
from modules.disc_export import fix_audio_only_start, starts_with_audio_only
from tests.test_inspector_selection import InspectorCase, app_instance, choose
from tests.test_sim_disc import SimDiscTestCase, make_project

SHOWN = 0x80000000


def second_film(project, audio=("deu", "eng"), subs=("deu", "eng")):
    film = add_film(project, "Film 2", (700.0, 300.0))
    film.video_base = "film2.264"
    for lang in audio:
        add_track(film, TRACK_AUDIO, f"b_{lang}.ac3", lang)
    for lang in subs:
        add_track(film, TRACK_SUBTITLE, f"b_{lang}.sup", lang)
    add_nav_button(project, project.main_menu.id, "FILM 2", film.id)
    return film


class TestNavigation(SimDiscTestCase):
    def player(self, project, subtitles_on=False):
        """Disc einlegen; subtitles_on: Player, der Untertitel von sich aus zeigt."""
        _, self.disc = self.simulate(project)
        p = Player(self.disc)
        if subtitles_on:
            p.regs.psr[PSR_PG_STREAM] |= SHOWN
        p.insert_disc()
        self.assertEqual(p.state, STATE_MENU)
        return p

    def start(self, p, button):
        p.activate_button(button)
        self.assertEqual(p.state, STATE_FILM)
        pg = p.regs.psr[PSR_PG_STREAM]
        return p.regs.psr[PSR_PRIMARY_AUDIO], (pg & 0xFFF) if pg & SHOWN else 0

    def two_films(self, **second):
        """Film 1 (Button 1) startet mit Ton 2 und Untertitel 2, Film 2 (Button 2) ohne Vorgabe."""
        project, film = make_project(audio=("deu", "eng"), subs=("deu", "eng"))
        film.start_audio, film.start_subtitle = film.audio_tracks[1].id, film.subtitle_tracks[1].id
        return project, film, second_film(project, **second)

    def test_start_tracks_every_time(self):
        project, film = make_project(audio=("deu", "eng"), subs=("deu", "eng"))
        film.start_audio, film.start_subtitle = film.audio_tracks[1].id, film.subtitle_tracks[1].id
        p = self.player(project)
        self.assertEqual(self.start(p, 1), (2, 2))
        p.press("top_menu")
        self.assertEqual(self.start(p, 1), (2, 2))
        p.playlist_end()                              # Film läuft bis zum Ende
        self.assertEqual(self.start(p, 1), (2, 2))
        self.assert_clean(self.disc)

    def test_remote_choice_wins_until_changed(self):
        project, film = make_project(audio=("deu", "eng"), subs=("deu", "eng"))
        film.start_subtitle = film.subtitle_tracks[1].id
        p = self.player(project)
        self.assertEqual(self.start(p, 1), (1, 2))
        p.press("subtitle")                           # 2 → aus
        p.press("top_menu")
        self.assertEqual(self.start(p, 1), (1, 0))    # bleibt aus
        p.press("subtitle")                           # aus → 1
        p.press("top_menu")
        self.assertEqual(self.start(p, 1), (1, 1))

    def test_each_film_has_its_own_start(self):
        project, film, other = self.two_films()
        other.start_audio, other.start_subtitle = other.audio_tracks[0].id, other.subtitle_tracks[0].id
        p = self.player(project)
        for _ in range(2):
            self.assertEqual(self.start(p, 1), (2, 2))
            p.press("top_menu")
            self.assertEqual(self.start(p, 2), (1, 1))
            p.press("top_menu")
        self.start(p, 1)
        p.press("subtitle")                           # im ersten Film ausgeschaltet: gilt auch im zweiten
        p.press("top_menu")
        self.assertEqual(self.start(p, 2), (1, 0))

    def test_film_without_start_track_follows_the_player(self):
        project, film, _ = self.two_films()
        for subtitles_on, expected in ((False, 0), (True, 2)):
            p = self.player(project, subtitles_on)
            self.assertEqual(self.start(p, 1), (2, 2))
            p.press("top_menu")
            self.assertEqual(self.start(p, 2)[1], expected)
            p.press("top_menu")
            self.assertEqual(self.start(p, 1), (2, 2))   # die Vorgabe gilt danach weiter

    def test_film_order_without_start_track_first(self):
        project, film, other = self.two_films()
        p = self.player(project)
        self.assertEqual(self.start(p, 2), (1, 0))
        p.press("top_menu")
        self.assertEqual(self.start(p, 1), (2, 2))

    def test_film_after_film(self):
        project, film, other = self.two_films()
        film.end_target = other.id
        p = self.player(project)
        self.assertEqual(self.start(p, 1), (2, 2))
        p.playlist_end()
        self.assertEqual(p.playlist_id, 2)
        self.assertFalse(p.regs.psr[PSR_PG_STREAM] & SHOWN)

    def test_film_with_fewer_tracks(self):
        """Film 2 hat weder Untertitel noch eine zweite Tonspur: die Vorgabe von Film 1 bleibt davon unberührt."""
        project, film, other = self.two_films(audio=("deu",), subs=())
        p = self.player(project)
        for _ in range(2):
            self.assertEqual(self.start(p, 1), (2, 2))
            p.press("top_menu")
            self.start(p, 2)
            p.press("top_menu")

    def test_language_menu_wins(self):
        project, film = make_project(audio=("deu", "eng"), subs=("deu", "eng"))
        film.start_audio, film.start_subtitle = film.audio_tracks[1].id, film.subtitle_tracks[1].id
        (language,) = create_language_menus(project, film.id)
        plan = build_export_plan(project)
        start = next(i for i, b in enumerate(language.buttons, start=1) if b.target == film.id)
        # Buttons: Ton 1, Ton 2, UT 1, UT 2, AUS
        for chosen, expected in (((), (2, 2)), ((1,), (1, 2)), ((3,), (2, 1)), ((5,), (2, 0)), ((1, 5), (1, 0))):
            with self.subTest(chosen=chosen):
                p = self.player(project)
                p._select_page(plan.page_ids[language.id])
                for button in chosen:
                    p.activate_button(button)
                self.assertEqual(self.start(p, start), expected)
        self.assert_clean(self.disc)

    def test_audio_only_keeps_subtitle_setting(self):
        project, film = make_project(audio=("deu", "eng"), subs=("deu",))
        film.start_audio = film.audio_tracks[1].id
        p = self.player(project)
        self.assertEqual(self.start(p, 1), (2, 0))
        p = self.player(project, subtitles_on=True)
        self.start(p, 1)
        self.assertTrue(p.regs.psr[PSR_PG_STREAM] & SHOWN)
        self.assertNotIn("ton_schaltet_untertitel_aus", [f.code for f in explore(self.disc).findings])

    def test_chapters_and_3d(self):
        project, film = make_project(audio=("deu",), subs=("deu",))
        film.video_mvc = "film.mvc"
        film.start_subtitle = film.subtitle_tracks[0].id
        from core.menu_templates import create_chapter_menus
        (page,) = create_chapter_menus(project, film.id)
        plan = build_export_plan(project)
        p = self.player(project)
        p._select_page(plan.page_ids[page.id])
        self.assertEqual(self.start(p, 3), (1, 1))
        self.assertEqual((p.start_mark, p.output_3d), (2, True))
        self.assert_clean(self.disc)


class TestUnchangedWithoutStartTracks(unittest.TestCase):
    def test_same_bytes(self):
        none = {1: StartTracks(2, 2), 2: StartTracks(1, 0)}
        for streams in ([], [1]):
            self.assertEqual(build_standard_movie_objects(num_titles=2, stream_titles=streams),
                             build_standard_movie_objects(num_titles=2, stream_titles=streams, start_tracks=none))

    def test_adapter_passes_nothing(self):
        project, _ = make_project()
        self.assertIsNone(build_export_plan(project).project_state.start_tracks)


class TestProject(unittest.TestCase):
    def test_save_and_load(self):
        project, film = make_project()
        film.start_subtitle = film.subtitle_tracks[0].id
        loaded = DiscProject.from_dict(project.to_dict())
        self.assertEqual(loaded.films[0].start_subtitle, film.subtitle_tracks[0].id)
        self.assertIsNone(loaded.films[0].start_audio)
        old = project.to_dict()                       # Projekt aus v1.40
        for key in ("start_audio", "start_subtitle"):
            del old["films"][0][key]
        self.assertIsNone(DiscProject.from_dict(old).films[0].start_subtitle)

    def test_follows_the_track(self):
        project, film = make_project()
        english = film.audio_tracks[1].id
        film.start_audio = english
        disc_edit.move_track(film, TRACK_AUDIO, english, -1)
        self.assertEqual(build_export_plan(project).project_state.start_tracks[1].audio, 1)
        disc_edit.remove_track(film, TRACK_AUDIO, english)
        self.assertIsNone(film.start_audio)


class TestWithoutMenu(unittest.TestCase):
    def _state(self, menu, audio, subtitle):
        project, film = make_project(audio=("deu", "eng"), subs=("deu", "eng"))
        film.start_audio = film.audio_tracks[1].id if audio else None
        film.start_subtitle = film.subtitle_tracks[1].id if subtitle else None
        if not menu:
            project.start_target = film.id
            project.menus.clear()
        return build_export_plan(project).project_state

    def test_meta_only_without_menu(self):
        lines = MetaBuilder(self._state(False, True, True)).generate_meta_content().splitlines()
        self.assertEqual([", default" in line for line in lines if line.startswith(("A_", "S_"))],
                         [False, True, False, True])
        self.assertTrue(lines[-1].endswith("lang=eng, default=all"))
        self.assertNotIn("default", MetaBuilder(self._state(True, True, True)).generate_meta_content())

    def test_audio_only_start_is_fixed(self):
        self.assertTrue(starts_with_audio_only(self._state(False, True, False)))
        for state in (self._state(False, True, True), self._state(False, False, True), self._state(True, True, False)):
            self.assertFalse(starts_with_audio_only(state))
        # tsMuxeR 2.7: SetStream(Ton 2, Untertitel an) bzw. mit gewählter Untertitelspur
        wrong, both = bytes.fromhex("51c000018002400000000000"), bytes.fromhex("51c000018002c00200000000")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "MovieObject.bdmv")
            with open(path, "wb") as f:
                f.write(b"MOBJ" + wrong + both)
            self.assertEqual(fix_audio_only_start(tmp), 1)
            with open(path, "rb") as f:
                self.assertEqual(f.read(), b"MOBJ" + cmd_set_stream(audio_id=2) + both)
            self.assertEqual(fix_audio_only_start(tmp), 0)


class TestInspector(InspectorCase):
    def test_choose_start_track(self):
        film = self.project.films[0]
        self._select_node(film.id)
        page = self.win.inspector.film_page
        page.load(film.id)
        row = page.start_sub
        self.assertTrue(row.isVisibleTo(page))
        self.assertEqual(row.combo.currentData(), "")
        steps = self.ctrl.undo_stack.count()
        choose(row.combo, film.subtitle_tracks[0].id)
        self.assertEqual(self.project.films[0].start_subtitle, film.subtitle_tracks[0].id)
        self.assertEqual(self.ctrl.undo_stack.count(), steps + 1)
        self.ctrl.undo_stack.undo()
        self.assertIsNone(self.project.films[0].start_subtitle)
        self.assertEqual(row.combo.currentData(), "")

    def test_choose_subtitle_position(self):
        film = self.project.films[0]
        film.subtitle_tracks[0].path = "a.srt"
        self._select_node(film.id)
        page = self.win.inspector.film_page
        page.load(film.id)
        row = page.sub_position
        self.assertTrue(row.isVisibleTo(page) and row.isEnabledTo(page))
        self.assertEqual(row.combo.currentData(), 2)
        steps = self.ctrl.undo_stack.count()
        choose(row.combo, 8)
        self.assertEqual(self.project.films[0].subtitle_align, 8)
        self.assertEqual(self.ctrl.undo_stack.count(), steps + 1)
        self.ctrl.undo_stack.undo()
        self.assertEqual(row.combo.currentData(), 2)
        for track in self.project.films[0].subtitle_tracks:         # fertige Bilder: Position steht fest
            track.path = "a.sup"
        page.load(film.id)
        self.assertFalse(row.isEnabledTo(page))

    def test_many_tracks_are_not_squeezed(self):
        """Viele Spuren auf einmal: Jede Zeile behält ihre Höhe, der Rest wird gescrollt."""
        self.win.resize(1500, 900)
        self.win.show()
        self._select_node(self.film_id)
        for i in range(6):
            self.ctrl.add_track(self.film_id, TRACK_SUBTITLE, f"ut{i}.srt", "eng")
        for _ in range(3):
            app_instance.processEvents()
        rows = self.win.inspector.film_page.sub_list.rows
        heights = [(rows.itemAt(i).widget().height(), rows.itemAt(i).widget().sizeHint().height())
                   for i in range(rows.count())]
        self.assertEqual(len(heights), 7)
        for height, needed in heights:
            self.assertGreaterEqual(height, needed)

    def test_hidden_without_a_choice(self):
        film = self.project.films[0]
        page = self.win.inspector.film_page
        page.load(film.id)
        self.assertTrue(page.start_audio.isVisibleTo(page))       # zwei Tonspuren
        self.ctrl.remove_track(film.id, TRACK_AUDIO, film.audio_tracks[0].id)
        self.ctrl.remove_track(film.id, TRACK_SUBTITLE, film.subtitle_tracks[0].id)
        page.load(film.id)
        self.assertFalse(page.start_audio.isVisibleTo(page))
        self.assertFalse(page.start_sub.isVisibleTo(page))


if __name__ == "__main__":
    unittest.main()
