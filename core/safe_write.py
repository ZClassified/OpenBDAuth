# core/safe_write.py
"""
Dateien sicher überschreiben (v1.50): Der neue Inhalt kommt erst vollständig in eine zweite Datei daneben und ersetzt
die alte dann in einem Schritt. Geht dabei etwas schief (Absturz, Platte voll, Stick abgezogen), bleibt die alte
Datei, wie sie war.
"""

import os
import shutil
import time

REPLACE_TRIES = 5        # Windows: Virenscanner oder Cloud-Ordner halten die Datei kurz offen
REPLACE_WAIT = 0.1       # Sekunden


def write_text(path: str, text: str):
    """Text als UTF-8 nach path schreiben. Bei einem Fehler (OSError) bleibt eine vorhandene Datei unverändert."""
    target = os.path.realpath(path)                  # Verknüpfung behalten, ihr Ziel ersetzen
    exists = os.path.exists(target)
    if exists and not os.access(target, os.W_OK):    # unter Linux/macOS ließe sie sich sonst trotzdem ersetzen
        raise PermissionError(13, "Permission denied", path)
    tmp = target + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())                     # erst auf dem Datenträger, dann tauschen
        if exists:
            try:
                shutil.copymode(target, tmp)
            except OSError:
                pass                                 # z. B. Netzlaufwerk ohne Dateirechte
        _replace(tmp, target)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _replace(source: str, target: str):
    for attempt in range(REPLACE_TRIES):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == REPLACE_TRIES - 1:
                raise
            time.sleep(REPLACE_WAIT)
