# gui/studio/welcome.py
"""
Disc-Format wählen (nach dem UHD-Plan, Phase 7): Blu-ray oder Ultra HD Blu-ray ist die folgenreichste Entscheidung
eines Projekts – sie legt fest, auf welchen Playern die Disc läuft. Sie wird darum bewusst getroffen, an genau einer
Stelle, mit den Folgen in Alltagssprache:

- Startbildschirm (WelcomePage): beim Programmstart und bei „Neu“ statt eines stillen Starter-Projekts. Zwei Karten
  für das Format, darunter die zuletzt geöffneten Projekte und „Öffnen …“.
- Format ändern (FormatDialog): dieselben Karten, über das Format-Abzeichen in der oberen Leiste oder im Start-Knoten.

Die zuletzt geöffneten Projekte stehen in den Programm-Einstellungen (QSettings, „recent_projects“).
"""

import json
import os
from typing import Callable, List, Optional, Tuple

from PySide6.QtCore import Qt, Signal, QSettings
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from core.disc_model import DISC_BLURAY, DISC_UHD

RECENT_KEY = "recent_projects"
RECENT_MAX = 8          # gespeichert
RECENT_SHOWN = 6        # angezeigt (nur vorhandene Dateien)

DISC_TYPES = (DISC_BLURAY, DISC_UHD)

# Folgen je Format: (gut?, Text-Schlüssel)
FORMAT_POINTS = {
    DISC_BLURAY: ((True, "fmt_bluray_players"), (True, "fmt_bluray_content")),
    DISC_UHD: ((True, "fmt_uhd_content"), (True, "fmt_uhd_hd_too"), (False, "fmt_uhd_players"),
               (False, "fmt_uhd_no_3d")),
}

CARD_QSS = """
QPushButton#format_card {
    background-color: #202024; border: 1px solid #2E2E33; border-radius: 12px; text-align: left;
}
QPushButton#format_card:hover { background-color: #27272A; border-color: #3F3F46; }
QPushButton#format_card:focus { border-color: #FBBF24; }
QPushButton#format_card:checked { border: 2px solid #FBBF24; background-color: #241F14; }
QPushButton#format_card QLabel { background: transparent; }
QLabel#format_title { color: #FAFAFA; font-size: 18px; font-weight: 700; }
QLabel#format_point_good { color: #D4D4D8; }
QLabel#format_point_bad { color: #A1A1AA; }
"""

WELCOME_QSS = CARD_QSS + """
QWidget#welcome { background-color: #18181B; }
QLabel#welcome_title { color: #FAFAFA; font-size: 24px; font-weight: 700; }
QLabel#welcome_hint { color: #A1A1AA; }
QLabel#welcome_section { color: #71717A; font-size: 12px; font-weight: 700; }
QPushButton#recent_entry {
    background: transparent; border: none; border-radius: 6px; padding: 7px 10px; text-align: left;
}
QPushButton#recent_entry:hover { background-color: #232327; }
QPushButton#recent_entry:focus { background-color: #232327; }
QPushButton#recent_entry QLabel { background: transparent; }
QLabel#recent_name { color: #FAFAFA; font-weight: 600; }
QLabel#recent_folder { color: #71717A; }
QLabel#recent_type { color: #FBBF24; font-size: 11px; font-weight: 700; }
QPushButton#welcome_link {
    background: transparent; border: none; color: #FCD34D; padding: 4px 6px;
}
QPushButton#welcome_link:hover { text-decoration: underline; }
QPushButton#welcome_back {
    background: transparent; border: 1px solid #3F3F46; border-radius: 6px; color: #D4D4D8; padding: 6px 14px;
}
QPushButton#welcome_back:hover { background-color: #232327; color: #FAFAFA; }
"""


# --- Zuletzt geöffnet --------------------------------------------------------------------------
def _settings():
    from gui.app_language import SETTINGS_ORG, SETTINGS_APP
    return QSettings(SETTINGS_ORG, SETTINGS_APP)


def _same(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def load_recent() -> List[str]:
    value = _settings().value(RECENT_KEY, [])
    if isinstance(value, str):          # QSettings liefert eine Liste mit einem Eintrag als Text
        value = [value]
    return [p for p in (value or []) if isinstance(p, str) and p]


def remember_recent(path: str):
    """Projekt an den Anfang der Liste (doppelte Einträge fallen weg)."""
    paths = [path] + [p for p in load_recent() if not _same(p, path)]
    _settings().setValue(RECENT_KEY, paths[:RECENT_MAX])


def project_disc_type(path: str) -> Optional[str]:
    """Disc-Typ eines gespeicherten Projekts, ohne es ganz zu laden; None, wenn die Datei nicht lesbar ist."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return (data.get("settings") or {}).get("disc_type") or DISC_BLURAY
    except (OSError, ValueError, AttributeError):
        return None


# --- Format-Karte ------------------------------------------------------------------------------
def _transparent(label: QLabel) -> QLabel:
    label.setAttribute(Qt.WA_TransparentForMouseEvents)
    return label


class FormatCard(QPushButton):
    """Große Karte für ein Disc-Format: Name und die Folgen (✓ / ✗). Klick oder Eingabetaste wählt sie."""

    def __init__(self, disc_type: str, t: Callable, parent=None):
        super().__init__(parent)
        self.disc_type = disc_type
        self.t = t
        self.setObjectName("format_card")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(260, 170)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(6)
        self.lbl_title = _transparent(QLabel())
        self.lbl_title.setObjectName("format_title")
        layout.addWidget(self.lbl_title)
        layout.addSpacing(6)
        self.points = []
        for good, key in FORMAT_POINTS[disc_type]:
            label = _transparent(QLabel())
            label.setObjectName("format_point_good" if good else "format_point_bad")
            label.setWordWrap(True)
            self.points.append((good, key, label))
            layout.addWidget(label)
        layout.addStretch(1)
        self.retranslate()

    def retranslate(self):
        self.lbl_title.setText(self.t(f"studio_disc_type_{self.disc_type}"))
        for good, key, label in self.points:
            label.setText(("✓  " if good else "✗  ") + self.t(key))
        self.setAccessibleName(self.lbl_title.text())
        self.setAccessibleDescription(", ".join(self.t(key) for _g, key, _l in self.points))

    def sizeHint(self):
        hint = self.layout().sizeHint()
        return hint.expandedTo(self.minimumSize())


def _card_row(t: Callable, on_choose: Callable[[str], None]) -> Tuple[QHBoxLayout, dict]:
    row = QHBoxLayout()
    row.setSpacing(20)
    cards = {}
    for disc_type in DISC_TYPES:
        card = FormatCard(disc_type, t)
        card.clicked.connect(lambda _c=False, d=disc_type: on_choose(d))
        cards[disc_type] = card
        row.addWidget(card)
    return row, cards


# --- Startbildschirm ---------------------------------------------------------------------------
class WelcomePage(QWidget):
    """Statt eines stillen Starter-Projekts: Format wählen, zuletzt geöffnetes Projekt oder Öffnen …"""
    create_requested = Signal(str)       # Disc-Typ
    open_requested = Signal()
    recent_requested = Signal(str)       # Pfad
    back_requested = Signal()            # zurück zum offenen Projekt (nur nach „Neu“)

    def __init__(self, t: Callable, parent=None):
        super().__init__(parent)
        self.t = t
        self.setObjectName("welcome")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(WELCOME_QSS)
        outer = QHBoxLayout(self)
        outer.addStretch(1)
        column = QVBoxLayout()
        column.setSpacing(14)
        outer.addLayout(column, 0)
        outer.addStretch(1)

        column.addStretch(2)
        from gui.updates import UpdateBanner
        self.update_banner = UpdateBanner(t)           # neue Version (v1.50), sonst unsichtbar
        column.addWidget(self.update_banner)
        column.addSpacing(10)
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("welcome_title")
        column.addWidget(self.lbl_title, 0, Qt.AlignHCenter)
        self.lbl_hint = QLabel()
        self.lbl_hint.setObjectName("welcome_hint")
        column.addWidget(self.lbl_hint, 0, Qt.AlignHCenter)
        column.addSpacing(14)
        row, self.cards = _card_row(t, self.create_requested.emit)
        column.addLayout(row)
        column.addSpacing(26)

        self.recent_box = QWidget()
        recent_layout = QVBoxLayout(self.recent_box)
        recent_layout.setContentsMargins(0, 0, 0, 0)
        recent_layout.setSpacing(2)
        self.lbl_recent = QLabel()
        self.lbl_recent.setObjectName("welcome_section")
        recent_layout.addWidget(self.lbl_recent)
        self.recent_list = QVBoxLayout()
        self.recent_list.setSpacing(0)
        recent_layout.addLayout(self.recent_list)
        column.addWidget(self.recent_box)
        self.recent_buttons: List[QPushButton] = []

        links = QHBoxLayout()
        self.btn_open = QPushButton()
        self.btn_open.setObjectName("welcome_link")
        self.btn_open.setCursor(Qt.PointingHandCursor)
        self.btn_open.clicked.connect(self.open_requested.emit)
        links.addWidget(self.btn_open)
        links.addStretch(1)
        self.btn_back = QPushButton()
        self.btn_back.setObjectName("welcome_back")
        self.btn_back.setCursor(Qt.PointingHandCursor)
        self.btn_back.clicked.connect(self.back_requested.emit)
        self.btn_back.setVisible(False)
        links.addWidget(self.btn_back)
        column.addLayout(links)
        column.addStretch(3)
        for card in self.cards.values():
            card.setMinimumWidth(300)
        self.set_recent([])
        self.retranslate()

    def set_back_visible(self, visible: bool):
        self.btn_back.setVisible(visible)

    def set_recent(self, entries: List[Tuple[str, Optional[str]]]):
        """entries: (Pfad, Disc-Typ oder None) der zuletzt geöffneten Projekte, die es noch gibt."""
        for button in self.recent_buttons:
            self.recent_list.removeWidget(button)
            button.deleteLater()
        self.recent_buttons = []
        for path, disc_type in entries[:RECENT_SHOWN]:
            button = QPushButton()
            button.setObjectName("recent_entry")
            button.setCursor(Qt.PointingHandCursor)
            button.setToolTip(path)
            button.path = path
            line = QHBoxLayout(button)
            line.setContentsMargins(10, 6, 10, 6)
            line.setSpacing(12)
            name = _transparent(QLabel(os.path.splitext(os.path.basename(path))[0]))
            name.setObjectName("recent_name")
            folder = _transparent(QLabel(os.path.dirname(path)))
            folder.setObjectName("recent_folder")
            folder.setMinimumWidth(10)
            folder.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            line.addWidget(name)
            line.addWidget(folder, 1)
            if disc_type == DISC_UHD:
                tag = _transparent(QLabel(self.t("fmt_tag_uhd")))
                tag.setObjectName("recent_type")
                line.addWidget(tag)
            button.setMinimumHeight(line.sizeHint().height())
            button.clicked.connect(lambda _c=False, p=path: self.recent_requested.emit(p))
            self.recent_list.addWidget(button)
            self.recent_buttons.append(button)
        self.recent_box.setVisible(bool(self.recent_buttons))

    def retranslate(self):
        self.lbl_title.setText(self.t("welcome_title"))
        self.lbl_hint.setText(self.t("welcome_hint"))
        self.lbl_recent.setText(self.t("welcome_recent").upper())
        self.btn_open.setText(self.t("welcome_open"))
        self.btn_back.setText(self.t("welcome_back"))
        self.update_banner.retranslate()
        for card in self.cards.values():
            card.retranslate()
        for button in self.recent_buttons:
            tag = button.findChild(QLabel, "recent_type")
            if tag is not None:
                tag.setText(self.t("fmt_tag_uhd"))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self.btn_back.isVisible():
            self.back_requested.emit()
            return
        super().keyPressEvent(event)


# --- Format ändern -----------------------------------------------------------------------------
class FormatDialog(QDialog):
    """Dieselben Karten wie beim Start, das aktuelle Format markiert. Ein Klick auf eine Karte wählt und schließt."""

    def __init__(self, current: str, t: Callable, parent=None):
        super().__init__(parent)
        self.t = t
        self.chosen: Optional[str] = None
        self.setWindowTitle(t("fmt_change_title"))
        self.setStyleSheet(CARD_QSS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(14)
        hint = QLabel(t("fmt_change_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #A1A1AA;")
        layout.addWidget(hint)
        row, self.cards = _card_row(t, self._choose)
        for disc_type, card in self.cards.items():
            card.setCheckable(True)
            card.setChecked(disc_type == current)
            card.setAutoExclusive(False)
        layout.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Cancel).setText(t("fmt_cancel"))
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.cards[current].setFocus()

    def _choose(self, disc_type: str):
        self.chosen = disc_type
        for key, card in self.cards.items():
            card.setChecked(key == disc_type)
        self.accept()
