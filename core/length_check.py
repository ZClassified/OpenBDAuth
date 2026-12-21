# core/length_check.py
"""
Längenprüfung (Issue #7, docs/plaene/filmlaenge.md Teil B): Hinweise, wenn Ton, Untertitel oder Kapitel nicht zur
Länge des Bildes passen. Rein informativ, die Disc bleibt unverändert.

- Ton: Bild und Ton sollen gleich lang sein; ein Hinweis kommt in beide Richtungen.
- Untertitel und Kapitel: nur, wenn etwas nach dem Filmende liegt. Vorher aufzuhören ist normal.
- Liegt etwas nach dem Ende und passt es mit einer Stunde weniger in den Film, nennt der Hinweis die
  wahrscheinliche Ursache: die Startzeit 01:00:00 der Timeline. Korrigiert wird nicht.

Solange die Länge des Bildes nicht bekannt ist (noch nicht gemessen), gibt es keine Hinweise.
"""

from dataclasses import dataclass
from typing import List, Optional

from core.disc_model import FilmNode
from core import media_length
from core.media_length import LengthCache
from core.translations import tr, ui_language

THRESHOLD = 1.0      # Sekunden Unterschied, ab denen ein Hinweis kommt
HOUR = 3600.0

AUDIO, SUBTITLE, CHAPTERS = "audio", "subtitle", "chapters"


@dataclass
class LengthHint:
    kind: str                   # AUDIO, SUBTITLE oder CHAPTERS
    ref: Optional[str]          # Spur-ID; None bei Kapiteln
    number: int                 # Nummer der Spur bzw. des ersten Kapitels nach dem Ende (ab 1)
    delta: float                # Ton: Spur − Bild; sonst: wie weit das Letzte nach dem Ende liegt
    count: int = 1              # Kapitel nach dem Ende
    hour_offset: bool = False   # passt mit einer Stunde weniger in den Film
    path: str = ""

    def short_text(self) -> str:
        """Kurze Zeile für den Inspektor, z. B. „4,2 s kürzer als das Bild“."""
        span = format_span(abs(self.delta))
        if self.kind == AUDIO:
            return tr("len_audio_shorter" if self.delta < 0 else "len_audio_longer", d=span)
        if self.kind == SUBTITLE:
            text = tr("len_sub_after", d=span)
        elif self.count == 1:
            text = tr("len_chapter_after", n=self.number)
        else:
            text = tr("len_chapters_after", count=self.count, n=self.number)
        return text + (tr("len_hour_short") if self.hour_offset else "")

    def message(self, film: FilmNode) -> str:
        """Meldung für den Preflight-Check, mit Film und Spur."""
        import os
        span = format_span(abs(self.delta))
        if self.kind == AUDIO:
            text = tr("len_audio_shorter" if self.delta < 0 else "len_audio_longer", d=span)
            msg = tr("pf_len_audio", film=film.name, n=self.number, file=os.path.basename(self.path), text=text)
        elif self.kind == SUBTITLE:
            msg = tr("pf_len_sub", film=film.name, n=self.number, file=os.path.basename(self.path),
                     text=tr("len_sub_after", d=span))
        else:
            text = tr("len_chapter_after", n=self.number) if self.count == 1 else \
                tr("len_chapters_after", count=self.count, n=self.number)
            msg = tr("pf_len_chapters", film=film.name, text=text)
        return msg + (" " + tr("len_hour_hint") if self.hour_offset else "")


def format_span(seconds: float) -> str:
    """Unter einer Minute „4,2 s“, sonst „12:05“ bzw. „1:02:13“."""
    if seconds < 60:
        text = f"{seconds:.1f} s"
        return text.replace(".", ",") if ui_language() == "de" else text
    total = int(round(seconds))
    h, rest = divmod(total, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def film_length(film: FilmNode, cache: Optional[LengthCache] = None) -> Optional[float]:
    """Länge des Bildes in Sekunden oder None, solange sie nicht gemessen ist. Ohne cache: media_length.LENGTHS."""
    cache = cache if cache is not None else media_length.LENGTHS
    return cache.video_seconds(film.video_base, float(film.fps)) if film.video_base else None


def _fits_one_hour_earlier(first: float, last: float, length: float) -> bool:
    return first >= HOUR and last - HOUR <= length + THRESHOLD


def film_hints(film: FilmNode, cache: Optional[LengthCache] = None) -> List[LengthHint]:
    cache = cache if cache is not None else media_length.LENGTHS
    length = film_length(film, cache)
    if length is None:
        return []
    hints: List[LengthHint] = []
    for i, track in enumerate(film.audio_tracks, start=1):
        seconds = cache.audio_seconds(track.path)
        if seconds is not None and abs(seconds - length) >= THRESHOLD:
            hints.append(LengthHint(AUDIO, track.id, i, seconds - length, path=track.path))
    for i, track in enumerate(film.subtitle_tracks, start=1):
        span = cache.subtitle_span(track.path)
        if span is None:
            continue
        first, last = span
        if last - length >= THRESHOLD:
            hints.append(LengthHint(SUBTITLE, track.id, i, last - length, path=track.path,
                                    hour_offset=_fits_one_hour_earlier(first, last, length)))
    hints.extend(_chapter_hints(film, length))
    return hints


def _chapter_hints(film: FilmNode, length: float) -> List[LengthHint]:
    from modules.mpls.mpls_reader import parse_chapter_time
    times = [parse_chapter_time(c.time) for c in film.chapters]
    numbered = [(i, t) for i, t in enumerate(times, start=1) if t is not None]
    beyond = [(i, t) for i, t in numbered if t > length]
    if not beyond:
        return []
    seconds = [t for _i, t in numbered]
    hour = _fits_one_hour_earlier(min(seconds), max(seconds), length)
    latest = max(t for _i, t in beyond)
    return [LengthHint(CHAPTERS, None, beyond[0][0], latest - length, count=len(beyond), hour_offset=hour)]


def track_hint(hints: List[LengthHint], kind: str, ref: Optional[str]) -> Optional[LengthHint]:
    return next((h for h in hints if h.kind == kind and h.ref == ref), None)
