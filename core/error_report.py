# core/error_report.py
"""
Fehlerbericht für unerwartete Fehler (Issue #12): Text zum Kopieren und Link zum Fehlerformular auf GitHub.

Der Bericht enthält Version, System und den Ablauf des Fehlers (Traceback). Der eigene Benutzerordner wird durch „~“
ersetzt, damit der Name nicht im öffentlichen Issue landet; andere Pfade bleiben, der Nutzer sieht den Text vorher.
"""

import os
import platform
import sys
import traceback
from datetime import datetime
from urllib.parse import urlencode

from core.constants import APP_NAME, APP_URL, APP_VERSION

ISSUE_TEMPLATE = "bug-report.yml"
MAX_URL_REPORT = 5000      # so viel vom Bericht kommt in den Link (Browser und GitHub begrenzen die Länge)


def _system_name() -> str:
    return {"win32": "Windows", "darwin": "macOS"}.get(sys.platform, "Linux")


def hide_home(text: str) -> str:
    home = os.path.expanduser("~")
    if not home or home in ("~", os.sep):
        return text
    for variant in {home, home.replace("\\", "/"), home.replace("/", "\\")}:
        text = text.replace(variant, "~")
    return text


def error_summary(exc_type, exc) -> str:
    """Eine Zeile, z. B. „ValueError: falscher Wert“."""
    message = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
    name = getattr(exc_type, "__name__", str(exc_type))
    return hide_home(f"{name}: {message}" if message else name)


def build_report(exc_type, exc, tb, where: str = "") -> str:
    try:
        from PySide6 import __version__ as pyside
    except ImportError:          # pragma: no cover
        pyside = "–"
    lines = [
        f"{APP_NAME} {APP_VERSION}",
        f"System: {platform.platform()} ({platform.machine()})",
        f"Python {platform.python_version()} · PySide6 {pyside}" + (" · Paket" if getattr(sys, "frozen", False) else ""),
        f"Zeit: {datetime.now().isoformat(timespec='seconds')}",
    ]
    if where:
        lines.append(f"Ort: {where}")
    lines += ["", "".join(traceback.format_exception(exc_type, exc, tb)).rstrip()]
    return hide_home("\n".join(lines))


def issue_url(report: str, summary: str) -> str:
    """Link zum ausgefüllten Fehlerformular (.github/ISSUE_TEMPLATE/bug-report.yml). Ein sehr langer Bericht wird
    gekürzt; vollständig steht er in der Zwischenablage."""
    text = report if len(report) <= MAX_URL_REPORT else \
        report[:MAX_URL_REPORT] + "\n[…] (gekürzt – vollständig in der Zwischenablage / shortened, full text copied)"
    params = {
        "template": ISSUE_TEMPLATE,
        "title": f"Fehler / Error: {summary}"[:120],
        "version": APP_VERSION,
        "system": _system_name(),
        "files": "```\n" + text + "\n```",
    }
    return f"{APP_URL}/issues/new?{urlencode(params)}"
