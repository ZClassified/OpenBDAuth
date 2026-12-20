# modules/burn/model.py
"""
Gemeinsame Datenklassen für den Arbeitsbereich Brennen (Plan docs/plaene/brennen.md).

Gebrannt wird immer eine fertige ISO, Sektor für Sektor. Die Backends (je System eines) kennen Laufwerke und
Medien und rufen den Brenner des Systems auf; Dateisystem und 3D-Interleaving kommen nur aus unserer UDF-Engine.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

SECTOR = 2048
BD50_SECTORS = 24_438_784        # mehr hat nur ein BDXL-Rohling (100 GB mit drei, 128 GB mit vier Schichten)

# Phasen eines Brennvorgangs (Anzeige, Abbrechen, Fehlermeldung)
PHASE_PREPARE, PHASE_ERASE, PHASE_WRITE, PHASE_VERIFY, PHASE_EJECT = "prepare", "erase", "write", "verify", "eject"

SPEED_AUTO = ""          # „Automatisch“: höchstens AUTO_MAX_FACTOR (auto_speed), sonst wählt das Laufwerk
# „Automatisch“ brennt nicht mit der Höchststufe: Ein BD-R-Brand mit 6x (BP40NS20 unter Windows, 2026-11-21) brach
# bei 98,6 % am äußeren Rand mit einem Schreibfehler des Laufwerks ab. 4x ist kaum langsamer und schont den Rohling.
AUTO_MAX_FACTOR = 4.0
# BD-R XL: höchstens 2x. Dieselbe volle BD-100 ruckelte mit 8x gebrannt am Rand auf einem LG UP970 und lief mit 2x
# gebrannt sauber (HARDWARE_TESTS.md, 2026-12-11 und 2026-12-19). 4x ist dort nicht geprüft.
BDXL_MAX_FACTOR = 2.0


def speed_factor(label: str) -> Optional[float]:
    """„4x“, „4“ (macOS), „4×“ → 4.0; unlesbar → None."""
    try:
        return float(str(label).strip().lower().rstrip("x×").strip())
    except ValueError:
        return None


def auto_limit(media: Optional["Media"]) -> float:
    """Höchste Stufe für „Automatisch“: BDXL_MAX_FACTOR bei BD-R XL/BD-RE XL, sonst AUTO_MAX_FACTOR."""
    return BDXL_MAX_FACTOR if media is not None and media.present and media.is_bdxl else AUTO_MAX_FACTOR


def auto_speed(speeds: List[str], limit: float = AUTO_MAX_FACTOR) -> str:
    """Was „Automatisch“ brennt: die höchste angebotene Stufe bis limit, sonst die langsamste. Ohne Liste
    SPEED_AUTO (dann wählt das Laufwerk)."""
    known = [(f, s) for s in speeds or () for f in (speed_factor(s),) if f is not None and f > 0]
    if not known:
        return SPEED_AUTO
    allowed = [item for item in known if item[0] <= limit]
    return max(allowed)[1] if allowed else min(known)[1]


def slower_speed(used: str, speeds: List[str]) -> str:
    """Für den Hinweis nach einem Schreibfehler: die langsamste angebotene Stufe unter der benutzten. Leer, wenn
    schon mit der langsamsten gebrannt wurde oder nichts bekannt ist. Hat das Laufwerk selbst gewählt (used leer),
    die langsamste Stufe, sofern es mehrere gibt."""
    known = sorted((f, s) for s in speeds or () for f in (speed_factor(s),) if f is not None and f > 0)
    if not known:
        return ""
    used_factor = speed_factor(used) if used else None
    if used_factor is None:
        return known[0][1] if len(known) > 1 else ""
    return known[0][1] if known[0][0] < used_factor else ""


def resolve_speed(choice: str, media: Optional["Media"]) -> str:
    """Die Stufe, mit der gebrannt wird: eine ausdrückliche Wahl bleibt, „Automatisch“ wird über auto_speed
    aufgelöst."""
    if choice:
        return choice
    return auto_speed(media.speeds if media is not None and media.present else [], auto_limit(media))


def bdxl_speed_too_fast(choice: str, media: Optional["Media"]) -> bool:
    """Für den Hinweis beim Brennen: BD-R XL mit mehr als BDXL_MAX_FACTOR. Eine volle BD-100, mit 8x gebrannt
    (Ende der Disc auf Schicht 3 ganz außen), ruckelte dort auf einem LG UP970; mit 2x gebrannt lief sie sauber
    (HARDWARE_TESTS.md, 2026-12-11 und 2026-12-19).
    Wählt das Laufwerk selbst (keine Stufen bekannt), gibt es nichts zu wählen und keinen Hinweis."""
    if media is None or not media.present or not media.is_bdxl:
        return False
    factor = speed_factor(resolve_speed(choice, media))
    return factor is not None and factor > BDXL_MAX_FACTOR


# Meldung des Systems, wenn es das Laufwerk nicht bekommt (EAGAIN): belegt oder, bei externen Brennern, zu wenig
# Strom. Gesehen mit hdiutil an einem M1-MacBook mit USB-Brenner; am Mac Studio lief derselbe Brenner (2026-12-20).
DRIVE_UNAVAILABLE_TEXTS = ("resource temporarily unavailable", "zeitweilig nicht verfügbar")


def drive_unavailable(error: str) -> bool:
    """Fehlertext sagt: Der Brenner war nicht zu bekommen (siehe DRIVE_UNAVAILABLE_TEXTS)."""
    text = str(error or "").lower()
    return any(marker in text for marker in DRIVE_UNAVAILABLE_TEXTS)


class BurnError(Exception):
    """Brennen fehlgeschlagen. phase: in welcher Phase (PHASE_*)."""

    def __init__(self, message: str, phase: str = PHASE_WRITE):
        super().__init__(message)
        self.phase = phase


class BurnCancelled(Exception):
    """Abgebrochen. phase: in welcher Phase."""

    def __init__(self, phase: str = PHASE_PREPARE):
        super().__init__(phase)
        self.phase = phase


@dataclass
class Drive:
    key: str                         # eindeutig je Sitzung, z. B. „1“ (drutil-Index)
    name: str                        # Hersteller und Modell
    can_write_bd: Optional[bool] = None   # None = unbekannt
    device: str = ""                 # Kennung für den Brenner des Systems (z. B. IOService-Pfad)
    interconnect: str = ""           # USB, SATA …

    @property
    def location(self) -> str:
        """Kurze, für Nutzer lesbare Stelle des Laufwerks: „/dev/sr0“ (Linux), „E:“ (Windows); sonst leer."""
        if self.device.startswith("/dev/"):
            return self.device
        if self.device.startswith("\\\\.\\"):
            return self.device[4:]
        return ""


def drive_labels(drives: List[Drive]) -> Dict[str, str]:
    """Anzeigenamen je Laufwerk (key → Text). Haben zwei Laufwerke denselben Namen (zwei gleiche Brenner), kommt die
    Stelle dazu („ASUS BW-16D1HT (/dev/sr0)“), ohne bekannte Stelle eine laufende Nummer („… (#2)“)."""
    counts: Dict[str, int] = {}
    for drive in drives:
        counts[drive.name] = counts.get(drive.name, 0) + 1
    seen: Dict[str, int] = {}
    labels = {}
    for drive in drives:
        parts = [drive.interconnect] if drive.interconnect else []
        if counts[drive.name] > 1:
            seen[drive.name] = seen.get(drive.name, 0) + 1
            parts.append(drive.location or f"#{seen[drive.name]}")
        labels[drive.key] = drive.name + (f" ({', '.join(parts)})" if parts else "")
    return labels


@dataclass
class Media:
    present: bool = False
    media_class: str = ""            # BD, DVD, CD
    kind: str = ""                   # BD-R, BD-RE, BD-ROM, DVD+R …
    blank: bool = False
    appendable: bool = False
    erasable: bool = False
    overwritable: bool = False
    busy: bool = False               # Medium wird gerade erkannt oder ist belegt
    free_blocks: int = 0
    used_blocks: int = 0
    overwritable_blocks: int = 0
    speeds: List[str] = field(default_factory=list)   # z. B. ["2x", "4x"]
    status: str = ""                 # Beschreibung des Systems, z. B. „Finalized Disc“

    @property
    def is_bd(self) -> bool:
        return self.media_class.upper() == "BD" or self.kind.upper().startswith("BD")

    @property
    def is_rewritable(self) -> bool:
        return self.erasable or self.kind.upper().startswith("BD-RE")

    @property
    def needs_erase(self) -> bool:
        """BD-RE mit Daten: vor dem Brennen löschen."""
        return self.is_rewritable and not self.blank

    @property
    def writable(self) -> bool:
        """Leer oder löschbar (eine BD-R mit Daten lässt sich nicht mehr ganz beschreiben)."""
        return self.blank or self.is_rewritable

    @property
    def is_bdxl(self) -> bool:
        """BD-R XL oder BD-RE XL: mehr Sektoren als eine BD-50. Das Profil des Laufwerks ist dasselbe wie bei
        BD-R/BD-RE, erkennbar ist BDXL nur an der Größe."""
        total = max(self.free_blocks + self.used_blocks, self.overwritable_blocks)
        return self.is_bd and total > BD50_SECTORS

    @property
    def kind_label(self) -> str:
        """Für die Anzeige: „BD-R XL“ statt „BD-R“ bei BDXL."""
        kind = self.kind or self.media_class or "?"
        return f"{kind} XL" if self.is_bdxl and "XL" not in kind.upper() else kind

    @property
    def capacity_bytes(self) -> int:
        """Platz für die ISO: bei löschbaren Medien die ganze Disc, sonst der freie Platz."""
        blocks = self.free_blocks
        if self.is_rewritable:
            blocks = max(blocks, self.free_blocks + self.used_blocks, self.overwritable_blocks)
        return blocks * SECTOR


@dataclass
class BurnOptions:
    speed: str = SPEED_AUTO          # "" (Laufwerk wählt) oder z. B. "4x"; die Seite löst „Automatisch“ vorher auf
    verify: bool = False             # Disc nach dem Brennen prüfen (Vorgabe aus, Plan)
    erase: bool = False              # BD-RE vorher löschen (bestätigt)


@dataclass
class BurnResult:
    verified: bool = False
