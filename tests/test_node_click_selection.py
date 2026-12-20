# tests/test_node_click_selection.py
"""
Klick auf einen Menü-Knoten: Kopf oder freie Fläche wählt das Menü selbst und hebt eine Button-Auswahl von früher
auf; eine Button-Zeile wählt den Button. Vorher blieb ein einmal gewählter Button ausgewählt, und der Inspektor
zeigte ihn statt Name und Hintergrund des Menüs.
"""

import os
import sys
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from gui.node_editor.controller import GraphController
from gui.node_editor.scene import HEADER_H, NodeScene
from gui.node_editor.view import NodeView
from tests.test_node_frames import make_graph

app_instance = QApplication.instance() or QApplication(sys.argv)


class TestMenuNodeClick(unittest.TestCase):
    def setUp(self):
        self.ctrl = GraphController(make_graph())
        self.scene = NodeScene(self.ctrl)
        self.view = NodeView(self.scene)
        self.view.resize(1400, 900)
        self.view.show()
        app_instance.processEvents()
        self.view.resetTransform()
        self.view.scale(0.5, 0.5)
        self.view.centerOn(600, 300)
        self.main = self.ctrl.project.menus[0]
        self.node = self.scene.nodes[self.main.id]

    def tearDown(self):
        self.view.close()

    def click(self, local_y: float):
        point = self.view.mapFromScene(self.node.mapToScene(QPointF(40, local_y)))
        viewport = self.view.viewport()
        QTest.mousePress(viewport, Qt.LeftButton, Qt.NoModifier, point)
        QTest.mouseRelease(viewport, Qt.LeftButton, Qt.NoModifier, point)
        app_instance.processEvents()

    def button_row_y(self):
        for index, row in enumerate(self.node.rows):
            if row.button_id and not row.button_ids:
                return self.node.row_center_y(index), row
        self.skipTest("kein einzelner Button im Menü-Knoten")

    def test_header_click_clears_earlier_button(self):
        button = self.main.buttons[0]
        self.ctrl.select_button(self.main.id, button.id)
        self.click(HEADER_H / 2)
        self.assertEqual(self.ctrl.selected_button, ("", ""))
        self.assertEqual(self.ctrl.selection_in(self.main.id), [])

    def test_button_row_still_selects_button(self):
        y, row = self.button_row_y()
        self.click(y)
        self.assertEqual(self.ctrl.selected_button, (self.main.id, row.button_id))


if __name__ == "__main__":
    unittest.main()
