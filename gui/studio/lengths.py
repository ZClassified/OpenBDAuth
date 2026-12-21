# gui/studio/lengths.py
"""
Misst im Hintergrund die Längen der Dateien im Projekt (Issue #7, core/media_length.py): Bild, Tonspuren,
Untertitel. Nach jeder Änderung am Projekt kommen neue oder geänderte Dateien in die Warteschlange; ein einzelner
Arbeits-Thread misst sie nacheinander. Ist eine Datei gemessen, meldet measured() das, damit Graph, Inspektor und
Preflight-Plakette die Hinweise zeigen. Das Projekt selbst ändert sich dabei nicht (kein Rückgängig-Schritt).
"""

import os
import queue
import threading
from typing import Callable, Optional, Set, Tuple

from PySide6.QtCore import QObject, Signal

from core.disc_model import DiscProject
from core.media_length import LENGTHS, LengthCache, VIDEO, AUDIO, SUBTITLE, file_signature, measure

_SUBTITLE_EXTENSIONS = (".srt", ".sup")


class LengthService(QObject):
    measured = Signal()       # eine Datei wurde gemessen (aus dem Arbeits-Thread, kommt im GUI-Thread an)

    def __init__(self, cache: LengthCache = LENGTHS, measure_func: Optional[Callable] = None, parent=None):
        super().__init__(parent)
        self.cache = cache
        self._measure = measure_func or (lambda path, kind: measure(path, kind, cache))
        self._queue: "queue.Queue[Optional[Tuple[str, str, tuple]]]" = queue.Queue()
        self._pending: Set[str] = set()                 # Pfade in der Warteschlange oder in Arbeit
        self._failed: Set[Tuple[str, tuple]] = set()    # nicht messbar (Pfad, Signatur): nicht erneut versuchen
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stopped = False

    # --- Anfragen ---------------------------------------------------------------
    def request(self, project: DiscProject):
        """Alle Dateien des Projekts, deren Länge noch fehlt, zum Messen anmelden."""
        for film in project.films:
            if film.video_base:
                self._want(film.video_base, VIDEO)
            for track in film.audio_tracks:
                self._want(track.path, AUDIO)
            for track in film.subtitle_tracks:
                if str(track.path or "").lower().endswith(_SUBTITLE_EXTENSIONS):
                    self._want(track.path, SUBTITLE)

    def is_pending(self, path: Optional[str]) -> bool:
        with self._lock:
            return bool(path) and os.path.normcase(os.path.abspath(path)) in self._pending

    def _want(self, path: Optional[str], kind: str):
        if self._stopped or not path or self.cache.entry(path, kind) is not None:
            return
        signature = file_signature(path)
        if signature is None:
            return
        key = os.path.normcase(os.path.abspath(path))
        with self._lock:
            if key in self._pending or (key, signature) in self._failed:
                return
            self._pending.add(key)
        self._queue.put((path, kind, signature))
        self._ensure_thread()

    # --- Arbeits-Thread -----------------------------------------------------------
    def _ensure_thread(self):
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._work, name="lengths", daemon=True)
            self._thread.start()

    def _work(self):
        while True:
            item = self._queue.get()
            if item is None or self._stopped:
                return
            path, kind, signature = item
            try:
                ok = self._measure(path, kind)
            except Exception:       # ein fehlendes Werkzeug o. Ä. darf die Oberfläche nicht stören
                ok = False
            key = os.path.normcase(os.path.abspath(path))
            with self._lock:
                self._pending.discard(key)
                if not ok:
                    self._failed.add((key, signature))
            if self._stopped:
                return
            self.measured.emit()

    def wait_idle(self, timeout: float = 10.0) -> bool:
        """Für Tests: warten, bis die Warteschlange leer ist."""
        import time
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            with self._lock:
                if not self._pending:
                    return True
            time.sleep(0.01)
        return False

    def stop(self):
        """Beim Schließen: keine neuen Messungen; eine laufende endet im Hintergrund (Daemon-Thread)."""
        self._stopped = True
        self._queue.put(None)
