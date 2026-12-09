# gui/updates.py
"""
Hinweis auf neue Versionen in der Oberfläche (v1.50): Zeile auf dem Startbildschirm, Punkt neben der Versionsnummer in
der oberen Leiste, Hinweis und Schalter im Info-Fenster. Die Abfrage steht in core/update_check.py.

Gefragt wird beim Programmstart, höchstens einmal am Tag und im Hintergrund. Gelingt es nicht, passiert nichts; beim
nächsten Start wird es wieder versucht. Das letzte Ergebnis steht in den Programm-Einstellungen, damit der Hinweis
auch ohne neue Abfrage erscheint.
"""

import http.client
import json
import threading
import time
from typing import Callable, Optional

from PySide6.QtCore import QObject, QSettings, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from core.update_check import Update, fetch_update, is_newer
from gui.app_language import SETTINGS_APP, SETTINGS_ORG

KEY_ENABLED = "updates/enabled"
KEY_CHECKED = "updates/last_check"       # Sekunden seit 1970, nur nach einer gelungenen Abfrage
KEY_FOUND = "updates/found"              # JSON {"version", "title", "important"} oder leer
KEY_DISMISSED = "updates/dismissed"      # Version, deren Zeile weggeklickt wurde
CHECK_INTERVAL = 24 * 60 * 60

BANNER_QSS = """
QFrame#update_banner { background-color: #202024; border: 1px solid #854D0E; border-radius: 8px; }
QFrame#update_banner[important="true"] { background-color: #FBBF24; border-color: #FBBF24; }
QFrame#update_banner QLabel { color: #FAFAFA; background: transparent; }
QFrame#update_banner[important="true"] QLabel { color: #18181B; font-weight: 600; }
QPushButton#update_show, QPushButton#update_close {
    background: transparent; border: none; border-radius: 6px; color: #FCD34D; padding: 5px 10px; font-weight: 600;
}
QPushButton#update_show:hover, QPushButton#update_close:hover { background-color: #2E2E33; }
QPushButton#update_close { color: #A1A1AA; padding: 5px 8px; }
QFrame#update_banner[important="true"] QPushButton#update_show {
    background-color: #18181B; color: #FCD34D;
}
QFrame#update_banner[important="true"] QPushButton#update_close { color: #18181B; }
QFrame#update_banner[important="true"] QPushButton#update_close:hover { background-color: #F59E0B; }
"""


def open_release(update: Update):
    QDesktopServices.openUrl(QUrl(update.url))


def update_text(update: Update, t: Callable) -> str:
    key = "update_important" if update.important else "update_available"
    text = t(key, version=update.version)
    return f"{text}: {update.title}" if update.title else text


class UpdateNotifier(QObject):
    """Zustand des Hinweises. settings=None: nichts speichern und nie von selbst fragen (Tests)."""
    changed = Signal()
    _answered = Signal(object)       # Update oder None, aus dem Hintergrund

    def __init__(self, settings: Optional[QSettings] = None, parent=None, fetch: Callable = fetch_update):
        super().__init__(parent)
        self.settings = settings
        self._fetch = fetch
        self._running = False
        self._answered.connect(self._store)

    @classmethod
    def for_app(cls, persist: bool, parent=None) -> "UpdateNotifier":
        return cls(QSettings(SETTINGS_ORG, SETTINGS_APP) if persist else None, parent)

    def _value(self, key: str, default: str = "") -> str:
        return str(self.settings.value(key, default)) if self.settings is not None else default

    # --- Zustand ---------------------------------------------------------------------------------
    @property
    def enabled(self) -> bool:
        return self._value(KEY_ENABLED, "true").lower() != "false"

    @property
    def update(self) -> Optional[Update]:
        """Bekannte neuere Version; nach dem Aktualisieren des Programms oder abgeschaltet None."""
        if not self.enabled:
            return None
        try:
            data = json.loads(self._value(KEY_FOUND) or "null")
            found = Update(str(data["version"]), str(data["title"]), data["important"] is True) if data else None
        except (ValueError, KeyError, TypeError):
            return None
        return found if found is not None and is_newer(found.version) else None

    @property
    def banner(self) -> Optional[Update]:
        """Wie update, solange die Zeile für diese Version nicht weggeklickt wurde."""
        update = self.update
        return update if update is not None and self._value(KEY_DISMISSED) != update.version else None

    def dismiss(self):
        update = self.update
        if update is not None:
            self.settings.setValue(KEY_DISMISSED, update.version)
            self.changed.emit()

    def set_enabled(self, enabled: bool):
        if self.settings is None or enabled == self.enabled:
            return
        self.settings.setValue(KEY_ENABLED, "true" if enabled else "false")
        self.changed.emit()
        self.start()

    # --- Abfrage ---------------------------------------------------------------------------------
    def due(self) -> bool:
        try:
            last = float(self._value(KEY_CHECKED) or 0)
        except ValueError:
            last = 0.0
        return not 0 <= time.time() - last < CHECK_INTERVAL      # auch nach einer zurückgestellten Uhr

    def start(self):
        """Im Hintergrund fragen, wenn eingeschaltet und die letzte Abfrage über einen Tag her ist."""
        if self.settings is None or self._running or not self.enabled or not self.due():
            return
        self._running = True
        threading.Thread(target=self._ask, name="update-check", daemon=True).start()

    def _ask(self):
        try:
            answer = self._fetch()
        except (OSError, ValueError, http.client.HTTPException):
            answer = False                                        # kein Internet, GitHub nicht erreichbar …
        try:
            self._answered.emit(answer)
        except RuntimeError:
            pass                                                  # Programm inzwischen beendet

    def _store(self, answer):
        self._running = False
        if answer is False or not self.enabled:
            return
        self.settings.setValue(KEY_CHECKED, str(int(time.time())))
        found = "" if answer is None else json.dumps(
            {"version": answer.version, "title": answer.title, "important": answer.important})
        self.settings.setValue(KEY_FOUND, found)
        self.changed.emit()


class UpdateBanner(QFrame):
    """Zeile auf dem Startbildschirm: Version, worum es geht, „Ansehen“ und ✕."""
    show_requested = Signal()
    dismissed = Signal()

    def __init__(self, t: Callable, parent=None):
        super().__init__(parent)
        self.t = t
        self._update: Optional[Update] = None
        self.setObjectName("update_banner")
        self.setStyleSheet(BANNER_QSS)
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 8, 8, 8)
        row.setSpacing(6)
        self.label = QLabel()
        self.label.setTextFormat(Qt.PlainText)       # Titel kommt aus dem Netz
        self.label.setWordWrap(True)
        self.btn_show = QPushButton()
        self.btn_show.setObjectName("update_show")
        self.btn_show.setCursor(Qt.PointingHandCursor)
        self.btn_show.clicked.connect(self.show_requested.emit)
        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("update_close")
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.clicked.connect(self.dismissed.emit)
        row.addWidget(self.label, 1)
        row.addWidget(self.btn_show)
        row.addWidget(self.btn_close)
        self.set_update(None)

    def set_update(self, update: Optional[Update]):
        self._update = update
        self.setVisible(update is not None)
        self.setProperty("important", "true" if update is not None and update.important else "false")
        for widget in (self, self.label, self.btn_show, self.btn_close):      # Farben neu anwenden
            widget.style().unpolish(widget)
            widget.style().polish(widget)
        self.retranslate()

    def retranslate(self):
        self.label.setText(update_text(self._update, self.t) if self._update is not None else "")
        self.btn_show.setText(self.t("update_show"))
        self.btn_show.setToolTip(self.t("update_show_tip"))
        self.btn_close.setToolTip(self.t("update_close_tip"))
        self.btn_close.setAccessibleName(self.t("update_close_tip"))
