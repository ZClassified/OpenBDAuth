# gui/error_report.py
"""
Fenster für unerwartete Fehler (Issue #12). Im fertigen Paket gibt es keine Konsole: Ein Fehler in der Oberfläche
blieb bisher unsichtbar, nur der letzte Schritt fehlte. Jetzt erscheint ein Fenster mit dem Bericht, „Bericht kopieren“
und „Fehler melden …“ (öffnet das Fehlerformular auf GitHub, ausgefüllt, siehe core/error_report.py).

- Fängt Fehler aus dem Hauptprogramm (sys.excepthook, auch Fehler in Qt-Slots) und aus Threads (threading.excepthook).
  Die Ausgabe auf der Konsole bleibt wie bisher.
- Derselbe Fehler (gleiche Art an gleicher Stelle) erscheint je Sitzung nur einmal; tritt er z. B. beim Zeichnen
  immer wieder auf, flutet er nicht den Bildschirm. Ist das Fenster offen, zählt es weitere Fehler mit.
"""

import sys
import threading
import traceback
from typing import Optional

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QFont, QGuiApplication
from PySide6.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from core.error_report import build_report, error_summary, issue_url
from core.translations import tr


def _signature(exc_type, tb) -> tuple:
    frames = traceback.extract_tb(tb)[-3:] if tb is not None else []
    return (getattr(exc_type, "__name__", str(exc_type)),) + tuple((f.filename, f.lineno) for f in frames)


class ErrorDialog(QDialog):
    def __init__(self, report: str, summary: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.report, self.summary, self.more = report, summary, 0
        self.setWindowTitle(tr("err_title"))
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.resize(640, 460)
        layout = QVBoxLayout(self)
        intro = QLabel(tr("err_intro"))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        error = QLabel(summary)
        error.setWordWrap(True)
        error.setTextInteractionFlags(Qt.TextSelectableByMouse)
        error.setStyleSheet("color: #F87171; font-weight: 600;")
        layout.addWidget(error)
        self.text = QPlainTextEdit(report)
        self.text.setReadOnly(True)
        self.text.setFont(QFont("Consolas" if sys.platform == "win32" else "Monospace", 9))
        layout.addWidget(self.text, stretch=1)
        self.lbl_more = QLabel()
        self.lbl_more.setVisible(False)
        layout.addWidget(self.lbl_more)
        hint = QLabel(tr("err_report_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #A1A1AA;")
        layout.addWidget(hint)
        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet("color: #4ADE80;")
        buttons = QHBoxLayout()
        buttons.addWidget(self.lbl_status, stretch=1)
        self.btn_copy = QPushButton(tr("err_copy"))
        self.btn_copy.clicked.connect(self.copy)
        self.btn_report = QPushButton(tr("err_report"))
        self.btn_report.clicked.connect(self.report_issue)
        self.btn_close = QPushButton(tr("err_close"))
        self.btn_close.clicked.connect(self.close)
        self.btn_close.setDefault(True)
        for b in (self.btn_copy, self.btn_report, self.btn_close):
            buttons.addWidget(b)
        layout.addLayout(buttons)

    def add_error(self, report: str):
        """Weiterer Fehler, solange das Fenster offen ist: an den Bericht anhängen."""
        self.more += 1
        self.report += "\n\n" + "=" * 40 + "\n\n" + report
        self.text.setPlainText(self.report)
        self.lbl_more.setText(tr("err_more", n=self.more))
        self.lbl_more.setVisible(True)

    def copy(self):
        QGuiApplication.clipboard().setText(self.report)
        self.lbl_status.setText(tr("err_copied"))

    def report_issue(self):
        self.copy()
        QDesktopServices.openUrl(QUrl(issue_url(self.report, self.summary)))


class ErrorReporter(QObject):
    """Hängt sich in sys.excepthook und threading.excepthook; zeigt die Fehler im GUI-Thread an."""
    _caught = Signal(str, str, tuple)    # (Bericht, Kurzfassung, Signatur)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.dialog: Optional[ErrorDialog] = None
        self.seen = set()
        self._caught.connect(self._show, Qt.QueuedConnection)
        self._old_hook = None
        self._old_thread_hook = None

    def install(self):
        self._old_hook, sys.excepthook = sys.excepthook, self._hook
        self._old_thread_hook, threading.excepthook = threading.excepthook, self._thread_hook

    def uninstall(self):
        if self._old_hook is not None:
            sys.excepthook = self._old_hook
            threading.excepthook = self._old_thread_hook
            self._old_hook = self._old_thread_hook = None

    def _hook(self, exc_type, exc, tb):
        if self._old_hook is not None:
            self._old_hook(exc_type, exc, tb)      # Konsole wie bisher
        if issubclass(exc_type, KeyboardInterrupt):
            return
        self.report(exc_type, exc, tb)

    def _thread_hook(self, args):
        if self._old_thread_hook is not None:
            self._old_thread_hook(args)
        if args.exc_type is SystemExit:
            return
        name = getattr(args.thread, "name", "") if args.thread is not None else ""
        self.report(args.exc_type, args.exc_value, args.exc_traceback, f"Thread {name}".strip())

    def report(self, exc_type, exc, tb, where: str = ""):
        """Kann aus jedem Thread kommen; das Fenster entsteht im GUI-Thread."""
        try:
            text = build_report(exc_type, exc, tb, where)
            self._caught.emit(text, error_summary(exc_type, exc), _signature(exc_type, tb))
        except Exception:        # der Fehlerbericht selbst darf nie einen weiteren Fehler auslösen
            pass

    def _show(self, report: str, summary: str, signature: tuple):
        if signature in self.seen:
            return
        self.seen.add(signature)
        if self.dialog is not None:
            self.dialog.add_error(report)
            return
        self.dialog = ErrorDialog(report, summary, QApplication.activeWindow())
        self.dialog.destroyed.connect(self._dialog_closed)
        self.dialog.show()
        self.dialog.raise_()

    def _dialog_closed(self, *_):
        self.dialog = None
