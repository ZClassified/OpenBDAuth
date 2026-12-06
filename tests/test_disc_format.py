"""
Disc-Format wählen (gui/studio/welcome.py): Blu-ray oder Ultra HD Blu-ray wird bewusst gewählt, an einer Stelle.
- Startbildschirm beim Programmstart: Disc und Vorbereiten zeigen die Format-Karten, Brennen geht ohne Projekt;
  ohne Projekt keine Disc-Aktionen, kein Projekt-Knopf, kein Speichern
- Karte → Starter-Projekt in diesem Format; „Neu“ aus einem Projekt mit „Zurück zum Projekt“ (auch Esc);
  ungespeicherte Änderungen werden erst beim Anlegen abgefragt
- Zuletzt geöffnet: Liste in den Einstellungen, UHD-Projekte markiert, Öffnen per Klick
- Abzeichen in der Leiste: Format und Größe, Klick öffnet die Format-Karten
- Import: HEVC in einem Blu-ray-Projekt → Umstellen anbieten (sonst nicht übernommen); MVC in einem UHD-Projekt
  → nicht übernommen, mit Begründung
"""

import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QUndoCommand
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from core.disc_edit import starter_project
from core.translations import tr

app_instance = QApplication.instance() or QApplication(sys.argv)


def settle():
    for _ in range(3):
        app_instance.processEvents()


class WindowCase(unittest.TestCase):
    welcome = True

    def setUp(self):
        from gui.studio.main_window import StudioWindow
        self.win = StudioWindow(persist_layout=False, welcome=self.welcome)
        self.win.set_ui_lang("de")
        self.addCleanup(self.win.close)
        self.addCleanup(lambda: self.win.controller.undo_stack.setClean())
        self.win.show()
        self.win.resize(3000, 900)
        settle()

    @property
    def ctrl(self):
        return self.win.controller

    def visible(self, action) -> bool:
        return action.isVisible()


class TestWelcome(WindowCase):
    def test_start_shows_format_cards(self):
        win = self.win
        self.assertIs(win.pages.currentWidget(), win.welcome)
        self.assertEqual(set(win.welcome.cards), {"bluray", "uhd"})
        self.assertFalse(win.welcome.btn_back.isVisibleTo(win.welcome))          # nichts, wohin man zurück könnte
        self.assertFalse(win.dock_viewer.isVisible() or win.dock_inspector.isVisible())
        for act in win._disc_actions + [win._project_action, win._format_action]:
            self.assertFalse(act.isVisible())
        self.assertFalse(win.act_save.isEnabled())
        for act in win.page_actions.values():                                    # Bereiche bleiben erreichbar
            self.assertTrue(act.isVisible())
        texts = [label.text() for _g, _k, label in win.welcome.cards["uhd"].points]
        self.assertIn("✗  " + tr("fmt_uhd_players", "de"), texts)

    def test_card_creates_project_in_that_format(self):
        win = self.win
        win.welcome.cards["uhd"].click()
        settle()
        self.assertTrue(self.ctrl.project.settings.is_uhd)
        self.assertIs(win.pages.currentWidget(), win.view)
        self.assertTrue(win.dock_viewer.isVisible() and win.dock_inspector.isVisible())
        self.assertTrue(win.btn_format.isVisible() and win.btn_project.isVisible())
        self.assertEqual(win.btn_format.text(), "Ultra HD Blu-ray · BD-25")
        self.assertTrue(win.act_save.isEnabled())
        self.assertTrue(self.ctrl.undo_stack.isClean())
        self.assertEqual(len(self.ctrl.project.films), 1)                       # Starter: Menü → Hauptfilm

    def test_blu_ray_card(self):
        self.win.welcome.cards["bluray"].click()
        settle()
        self.assertFalse(self.ctrl.project.settings.is_uhd)
        self.assertEqual(self.win.btn_format.text(), "Blu-ray · BD-25")

    def test_prepare_needs_a_project_burn_does_not(self):
        win = self.win
        win.page_actions["prepare"].trigger()
        self.assertIs(win.pages.currentWidget(), win.welcome)
        self.assertFalse(win.prepare_page.act_start.isVisible())
        win.page_actions["burn"].trigger()
        self.assertIs(win.pages.currentWidget(), win.burn_page)
        self.assertTrue(win.burn_page.act_burn.isVisible())
        self.assertFalse(win._project_action.isVisible())
        win.page_actions["prepare"].trigger()
        win.welcome.cards["bluray"].click()                                     # in Vorbereiten angelegt
        self.assertIs(win.pages.currentWidget(), win.prepare_page)
        self.assertTrue(win.prepare_page.act_start.isVisible())

    def test_starter_project_has_the_format(self):
        self.assertEqual(starter_project("de", "uhd").settings.disc_type, "uhd")
        self.assertEqual(starter_project().settings.disc_type, "bluray")


class TestNewProject(WindowCase):
    welcome = False

    def test_new_offers_back_and_keeps_project(self):
        win = self.win
        project = self.ctrl.project
        win.act_new.trigger()
        self.assertIs(win.pages.currentWidget(), win.welcome)
        self.assertTrue(win.welcome.btn_back.isVisible())
        win.welcome.btn_back.click()
        settle()
        self.assertIs(win.pages.currentWidget(), win.view)
        self.assertIs(self.ctrl.project, project)
        self.assertTrue(win.btn_project.isVisible())

    def test_escape_goes_back(self):
        win = self.win
        win.page_actions["prepare"].trigger()
        win.act_new.trigger()
        QTest.keyClick(win.welcome, Qt.Key_Escape)
        self.assertIs(win.pages.currentWidget(), win.prepare_page)

    def test_unsaved_changes_asked_only_when_creating(self):
        win = self.win
        self.ctrl.undo_stack.push(QUndoCommand("Button verschieben"))
        asked = []
        win._confirm_discard = lambda: asked.append(True) or False              # „Abbrechen“
        win.act_new.trigger()
        self.assertEqual(asked, [])
        win.welcome.cards["uhd"].click()
        self.assertEqual(asked, [True])
        self.assertFalse(self.ctrl.project.settings.is_uhd)                    # nichts verworfen
        self.assertIs(win.pages.currentWidget(), win.welcome)
        win._confirm_discard = lambda: True
        win.welcome.cards["uhd"].click()
        self.assertTrue(self.ctrl.project.settings.is_uhd)


class TestRecent(WindowCase):
    def setUp(self):
        super().setUp()
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        ini = os.path.join(self.folder.name, "settings.ini")
        patcher = mock.patch("gui.studio.welcome._settings", lambda: QSettings(ini, QSettings.IniFormat))
        patcher.start()
        self.addCleanup(patcher.stop)

    def save(self, name, disc_type):
        path = os.path.join(self.folder.name, name)
        starter_project("de", disc_type).save_to_file(path)
        return path

    def test_list_and_type(self):
        from gui.studio.welcome import load_recent, remember_recent, project_disc_type, RECENT_MAX
        a, b = self.save("A.bdproj", "bluray"), self.save("B.bdproj", "uhd")
        remember_recent(a)
        remember_recent(b)
        remember_recent(a)
        self.assertEqual(load_recent(), [a, b])                                # zuletzt geöffnet zuerst, ohne Doppel
        self.assertEqual((project_disc_type(a), project_disc_type(b)), ("bluray", "uhd"))
        self.assertIsNone(project_disc_type(os.path.join(self.folder.name, "fehlt.bdproj")))
        for i in range(RECENT_MAX + 2):
            remember_recent(os.path.join(self.folder.name, f"{i}.bdproj"))
        self.assertEqual(len(load_recent()), RECENT_MAX)

    def test_entries_and_open(self):
        win = self.win
        path = self.save("Konzert.bdproj", "uhd")
        win.welcome.set_recent([(path, "uhd")])
        (button,) = win.welcome.recent_buttons
        self.assertIsNotNone(button.findChild(type(win.welcome.lbl_title), "recent_type"))
        button.click()
        settle()
        self.assertEqual(win.current_file, path)
        self.assertTrue(self.ctrl.project.settings.is_uhd)
        self.assertIs(win.pages.currentWidget(), win.view)

    def test_saving_and_opening_remember(self):
        from gui.studio.welcome import load_recent
        win = self.win
        win._persist_layout = True                    # Liste führen (Einstellungen hier in einer Testdatei)
        self.addCleanup(setattr, win, "_persist_layout", False)
        path = self.save("Urlaub.bdproj", "bluray")
        win.open_project_file(path)
        self.assertEqual(load_recent(), [path])
        other = os.path.join(self.folder.name, "Kopie.bdproj")
        win._write(other)
        self.assertEqual(load_recent(), [other, path])
        self.assertEqual([p for p, _t in win.recent_entries()], [other, path])


class TestBadgeAndImport(WindowCase):
    welcome = False

    def setUp(self):
        super().setUp()
        self.offers, self.refused = [], []
        self.offer_answer = True
        self.win.confirm_offer_uhd = lambda text: self.offers.append(text) or self.offer_answer
        self.win.refuse_3d_on_uhd = lambda names: self.refused.append(names)
        self.win.importer.refuse_3d = self.win.refuse_3d_on_uhd
        importer = self.win.importer
        importer.probe = lambda path, is_3d: {"fps": 23.976}
        importer.check_hevc = lambda path: {}
        # Hinweise öffnen sonst das (modale) Fenster mit den Kompatibilitätshinweisen
        patcher = mock.patch("gui.widgets.compliance_dialog.ComplianceWarningDialog.exec", return_value=0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_badge_click_changes_format(self):
        win = self.win
        win.ask_disc_format = lambda current: "uhd"
        win.confirm_disc_type = lambda text: True
        self.assertEqual(win.btn_format.text(), "Blu-ray · BD-25")
        self.assertEqual(win.btn_format.toolTip(), tr("fmt_badge_tip_bluray", "de"))
        win.btn_format.click()
        self.assertTrue(self.ctrl.project.settings.is_uhd)
        self.assertEqual(win.btn_format.text(), "Ultra HD Blu-ray · BD-25")
        self.assertTrue(win.btn_format.property("uhd"))
        self.ctrl.undo_stack.undo()
        self.assertEqual(win.btn_format.text(), "Blu-ray · BD-25")

    def test_hevc_on_blu_ray_offers_uhd(self):
        film_id = self.win.importer.import_files(None, ["C:/Filme/Konzert_2160p.hevc"])
        self.assertEqual(len(self.offers), 1)
        self.assertIn("Konzert_2160p.hevc", self.offers[0])
        self.assertTrue(self.ctrl.project.settings.is_uhd)
        self.assertEqual(self.ctrl.project.film(film_id).video_base, "C:/Filme/Konzert_2160p.hevc")

    def test_hevc_declined_is_not_added(self):
        self.offer_answer = False
        films = len(self.ctrl.project.films)
        self.assertIsNone(self.win.importer.import_files(None, ["C:/Filme/Konzert_2160p.hevc"]))
        self.assertEqual(len(self.ctrl.project.films), films)
        self.assertFalse(self.ctrl.project.settings.is_uhd)
        film = self.ctrl.project.films[0]                                       # „Video wählen“ im Film-Knoten
        self.win.importer.set_video(film.id, "C:/Filme/Konzert_2160p.hevc")
        self.assertIsNone(self.ctrl.project.film(film.id).video_base)
        self.assertEqual(len(self.offers), 2)

    def test_mvc_on_uhd_is_refused(self):
        self.ctrl.set_settings("Disc-Typ ändern", disc_type="uhd")
        film_id = self.win.importer.import_files(None, ["C:/Filme/Film_3D.264", "C:/Filme/Film_3D.mvc"])
        film = self.ctrl.project.film(film_id)
        self.assertEqual(self.refused, [["Film_3D.mvc"]])
        self.assertEqual(film.video_base, "C:/Filme/Film_3D.264")                # das Bild für das linke Auge bleibt
        self.assertFalse(film.video_mvc)
        self.win.importer.set_mvc(film_id, "C:/Filme/Film_3D.mvc")
        self.assertFalse(self.ctrl.project.film(film_id).video_mvc)
        self.assertEqual(self.offers, [])

    def test_mvc_on_blu_ray_unchanged(self):
        film_id = self.win.importer.import_files(None, ["C:/Filme/Film_3D.264", "C:/Filme/Film_3D.mvc"])
        self.assertEqual(self.ctrl.project.film(film_id).video_mvc, "C:/Filme/Film_3D.mvc")
        self.assertEqual(self.refused, [])


if __name__ == "__main__":
    unittest.main()
