# core/release_notes.py
"""
Neuerungen für das Info-Fenster (v1.28.0): je Version eine Überschrift und wenige Stichpunkte aus Sicht der Nutzer,
auf Deutsch und Englisch, neueste zuerst. Gehört zu jedem Release wie der CHANGELOG-Eintrag; der bleibt die
ausführliche, technische Fassung. tests/test_release_notes.py prüft, dass jede Version ab 1.26.0 aus dem CHANGELOG
hier steht, mit demselben Datum und in beiden Sprachen.
"""

from dataclasses import dataclass
from typing import Tuple

# Einzelne Einträge ab dieser Version, alles davor steht im Sammeleintrag
FIRST_SINGLE_VERSION = "1.26.0"


@dataclass(frozen=True)
class Notes:
    title: str
    points: Tuple[str, ...]


@dataclass(frozen=True)
class Release:
    version: str              # "1.27.4", beim Sammeleintrag ein Bereich („0.1 – 1.25“)
    date: str                 # ISO-Datum; beim Sammeleintrag der Beginn des Zeitraums
    de: Notes
    en: Notes
    until: str = ""           # nur beim Sammeleintrag: Ende des Zeitraums

    def notes(self, lang: str) -> Notes:
        return self.de if lang == "de" else self.en


_MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def format_date(iso: str, lang: str) -> str:
    """2026-10-30 → „30.10.2026“ bzw. „30 Oct 2026“."""
    year, month, day = iso.split("-")
    if lang == "de":
        return f"{day}.{month}.{year}"
    return f"{int(day)} {_MONTHS_EN[int(month) - 1]} {year}"


def date_text(release: Release, lang: str) -> str:
    text = format_date(release.date, lang)
    return f"{text} – {format_date(release.until, lang)}" if release.until else text


RELEASES: Tuple[Release, ...] = (
    Release("1.50.0-beta.12", "2026-12-14",
            de=Notes("Untertitel auf Samsung-Playern", (
                "Wechselt unten der Untertitel, während oben einer stehen bleibt, erscheint der neue jetzt auch auf "
                "Samsung-Playern.",
            )),
            en=Notes("Subtitles on Samsung players", (
                "When the bottom subtitle changes while one stays at the top, the new one now shows on Samsung "
                "players too.",
            ))),
    Release("1.50.0-beta.11", "2026-12-13",
            de=Notes("Untertitel auf Samsung-Playern, MP4 und AAC", (
                "Untertitel, die sich überschneiden (z. B. oben ein Schild, unten der Dialog), erscheinen jetzt auch "
                "auf Samsung-Playern alle. Bisher blieben dort die oberen ({\\an8}) unsichtbar.",
                "Eine MP4 mit Bild oder AAC-Ton bricht den Export nicht mehr ab: Das Programm bietet sie zum "
                "Vorbereiten an.",
                "Über „Alle Dateien“ gewähltes Video und gewählter Ton werden geprüft wie hineingezogene Dateien; AAC, "
                "MP3 oder MOV landen bei Vorbereiten statt ungeprüft auf der Disc.",
            )),
            en=Notes("Subtitles on Samsung players, MP4 and AAC", (
                "Overlapping subtitles (e.g. a sign at the top while dialogue runs at the bottom) now all show on "
                "Samsung players too. The top ones ({\\an8}) used to stay invisible there.",
                "An MP4 with video or AAC audio no longer stops the export: the program offers it to Prepare.",
                "Video and audio picked via \"All files\" are checked like dropped files; AAC, MP3 or MOV go to "
                "Prepare instead of onto the disc unchecked.",
            ))),
    Release("1.50.0-beta.10", "2026-12-13",
            de=Notes("Video aus .m2ts und .mts", (
                "Filme mit Video aus einer .m2ts-Datei brechen den Export nicht mehr ab. Übernommen wird nur das "
                "Video; Ton und Untertitel kommen wie bisher als eigene Dateien dazu.",
                ".mts-Dateien vom Camcorder lassen sich jetzt wie .m2ts als Video verwenden.",
            )),
            en=Notes("Video from .m2ts and .mts", (
                "Movies with video from an .m2ts file no longer stop the export. Only the video is used; audio and "
                "subtitles are added as separate files, as before.",
                ".mts files from camcorders can now be used as video, like .m2ts.",
            ))),
    Release("1.50.0-beta.9", "2026-12-11",
            de=Notes("Hinweise für BD-100", (
                "Bei BD-100 weist OpenBDAuth darauf hin, dass eine sehr volle oder schnell gebrannte Disc am Rand "
                "auf manchen Playern ruckeln kann.",
            )),
            en=Notes("Hints for BD-100", (
                "For BD-100, OpenBDAuth points out that a very full or fast-burned disc may stutter at the edge on "
                "some players.",
            ))),
    Release("1.50.0-beta.8", "2026-12-11",
            de=Notes("Filme auf strengen Playern, Untertitel oben", (
                "Filme laufen jetzt auch auf strengen Playern, auf denen sie bisher ruckelten oder nicht starteten, zum "
                "Beispiel auf dem Panasonic DMP-BDT111.",
                "Untertitel aus SRT-Dateien stehen jetzt dort, wo die Datei es vorgibt, zum Beispiel mit {\\an8} oben.",
                "Am Film lässt sich einstellen, ob Untertitel aus SRT-Dateien unten oder oben stehen.",
                "Überschneiden sich zwei Untertitel, sind beide zu sehen. Bisher verschwand der zweite zu früh.",
                "Untertitel mit drei oder mehr langen Zeilen brechen den Export nicht mehr ab.",
                "Auf einer Ultra HD Blu-ray dürfen jetzt HDR- und SDR-Filme zusammen liegen.",
                "Unter Linux lässt sich die Brenngeschwindigkeit jetzt wirklich auswählen.",
            )),
            en=Notes("Movies on strict players, subtitles at the top", (
                "Movies now also play on strict players where they used to stutter or did not start, for example the "
                "Panasonic DMP-BDT111.",
                "Subtitles from SRT files now appear where the file puts them, for example at the top with {\\an8}.",
                "For each movie you can choose whether subtitles from SRT files appear at the bottom or the top.",
                "When two subtitles overlap, both are shown. Before, the second one disappeared too early.",
                "Subtitles with three or more long lines no longer stop the export.",
                "An Ultra HD Blu-ray can now hold HDR and SDR movies together.",
                "On Linux the burning speed can now really be chosen.",
            ))),
    Release("1.50.0-beta.7", "2026-12-10",
            de=Notes("Brenngeschwindigkeit unter Linux", (
                "Unter Linux lässt sich die Brenngeschwindigkeit jetzt auswählen. „Automatisch“ brennt auch dort mit "
                "höchstens 4×.",
                "Während des Brennens steht beim Rohling nicht mehr „leer“.",
            )),
            en=Notes("Burning speed on Linux", (
                "On Linux you can now choose the burning speed. “Automatic” burns at 4× at most there, too.",
                "The disc is no longer shown as “blank” while it is being burned.",
            ))),
    Release("1.50.0-beta.6", "2026-12-09",
            de=Notes("Projekte sicher speichern", (
                "Geht beim Speichern etwas schief, etwa weil die Festplatte voll ist oder der Strom ausfällt, bleibt "
                "der zuletzt gespeicherte Stand des Projekts erhalten.",
            )),
            en=Notes("Safer project saving", (
                "If something goes wrong while saving, for example because the disk is full or the power fails, the "
                "last saved state of the project is kept.",
            ))),
    Release("1.50.0-beta.5", "2026-12-09",
            de=Notes("Hinweis auf neue Versionen", (
                "Gibt es eine neue Version von OpenBDAuth, steht das jetzt auf dem Startbildschirm, mit Link zur "
                "Release-Seite. Wichtige Korrekturen fallen stärker auf.",
                "Gefragt wird höchstens einmal am Tag bei GitHub, ohne Angaben über dich oder deine Projekte. "
                "Abschalten lässt es sich unten in diesem Fenster.",
                "Enthält alles aus 1.41.0: Ton und Untertitel beim Filmstart.",
            )),
            en=Notes("Notice about new versions", (
                "When a new version of OpenBDAuth is available, the start screen now tells you, with a link to the "
                "release page. Important fixes stand out more.",
                "GitHub is asked at most once a day, without any information about you or your projects. You can "
                "switch it off at the bottom of this window.",
                "Includes everything from 1.41.0: audio and subtitles at movie start.",
            ))),
    Release("1.50.0-beta.4", "2026-12-07",
            de=Notes("Ultra HD auf BD-100", (
                "Für Ultra HD Blu-ray gibt es die Disc-Größe BD-100 (BD-R XL oder BD-RE XL). Der Brenner muss BDXL "
                "können; Blu-ray-Player ohne UHD lesen solche Discs nicht.",
                "Wird die Disc zu voll, nennt Vorbereiten die kleinste Disc, auf die alles passt.",
                "Brennen erkennt BDXL-Rohlinge und Ultra-HD-ISOs und zeigt beim Schreiben und Prüfen die Restzeit.",
                "Noch ungetestet: Brennen auf echte BDXL-Rohlinge. Rückmeldungen sind willkommen.",
            )),
            en=Notes("Ultra HD on BD-100", (
                "Ultra HD Blu-ray now offers the disc size BD-100 (BD-R XL or BD-RE XL). The burner must support "
                "BDXL; Blu-ray players without UHD do not read such discs.",
                "If the disc gets too full, Prepare names the smallest disc everything fits on.",
                "Burning recognizes BDXL blanks and Ultra HD ISOs and shows the remaining time while writing and "
                "verifying.",
                "Not yet tested: burning real BDXL blanks. Feedback is welcome.",
            ))),
    Release("1.50.0-beta.3", "2026-12-07",
            de=Notes("Linux: Auswerfen nach dem Brennen", (
                "Unter Linux blieb die Disc nach erfolgreicher Prüfung manchmal im Laufwerk, und der Brenner "
                "verschwand bis zum Neustart aus der Auswahl. Eine eingehängte Disc wird jetzt vor dem Auswerfen "
                "ausgehängt, und das Laufwerk bleibt in der Liste.",
                "Das Protokoll zeigt das Auswerfen mit Befehl und, wenn es scheitert, mit dem Grund.",
            )),
            en=Notes("Linux: ejecting after burning", (
                "On Linux the disc sometimes stayed in the drive after a successful verification, and the burner "
                "disappeared from the list until the program was restarted. A mounted disc is now unmounted before "
                "ejecting, and the drive stays in the list.",
                "The log shows the eject step with its command and, if it fails, the reason.",
            ))),
    Release("1.50.0-beta.2", "2026-12-06",
            de=Notes("Ultra HD: Prüfung des ffmpeg", (
                "Kann das ffmpeg kein HEVC in 10 Bit (x265), sagt Vorbereiten das gleich beim Hinzufügen eines "
                "Ultra-HD-Videos, und die Vorprüfung meldet es vor dem Export einer UHD-Disc mit Menü – statt "
                "eines Abbruchs beim Kodieren.",
                "Jedes Paket prüft beim Bauen auch einen kurzen Ultra-HD-Auftrag.",
            )),
            en=Notes("Ultra HD: ffmpeg check", (
                "If ffmpeg cannot encode 10-bit HEVC (x265), Prepare says so as soon as an Ultra HD video is added, "
                "and the preflight reports it before exporting a UHD disc with a menu – instead of failing while "
                "encoding.",
                "Every package now also checks a short Ultra HD job while it is built.",
            ))),
    Release("1.50.0-beta.1", "2026-12-06",
            de=Notes("Ultra HD Blu-ray (Vorabversion)", (
                "Neu: Ultra HD Blu-ray in 4K, SDR und HDR10, mit Menüs, mehreren Filmen, Kapitel- und Sprachmenüs. "
                "Eine UHD-Disc spielt nur auf UHD-Playern und kennt kein 3D.",
                "Vorbereiten kodiert 4K-Quellen (ProRes, DNxHR) für die UHD-Disc; fertige HEVC-Ströme lassen sich "
                "direkt in einen Film ziehen und werden geprüft.",
                "Menü-Buttons und Untertitel erscheinen über HDR10 in der richtigen Helligkeit (einstellbar im "
                "Start-Knoten).",
                "Beim Start und bei „Neu …“ wählst du das Format: Blu-ray oder Ultra HD Blu-ray. Oben in der Leiste "
                "steht immer, was für eine Disc es wird; ein Klick darauf ändert es.",
                "Der Simulator spielt auch UHD-Discs ab.",
                "Brennen: Zwei gleiche Laufwerke sind in der Liste unterscheidbar; unter Linux wird die Disc nach "
                "dem Brennen zuverlässiger geprüft.",
                "Das Info-Fenster nennt den Urheber und verlinkt die Projektseite auf GitHub.",
                "Vorabversion zum Testen: Bisher auf einem UHD-Player geprüft, BDXL-Rohlinge (66/100 GB) noch "
                "nicht. Rückmeldungen sind willkommen.",
            )),
            en=Notes("Ultra HD Blu-ray (pre-release)", (
                "New: Ultra HD Blu-ray in 4K, SDR and HDR10, with menus, several movies, chapter and language menus. "
                "A UHD disc only plays on UHD players and has no 3D.",
                "Prepare encodes 4K sources (ProRes, DNxHR) for the UHD disc; ready-made HEVC streams can be dragged "
                "straight into a movie and are checked.",
                "Menu buttons and subtitles appear at the right brightness over HDR10 (adjustable in the start "
                "node).",
                "At start and with “New …” you choose the format: Blu-ray or Ultra HD Blu-ray. The top bar always "
                "shows what kind of disc it will be; clicking it changes it.",
                "The simulator plays UHD discs too.",
                "Burning: two identical drives can be told apart in the list; on Linux the disc is verified more "
                "reliably after burning.",
                "The About window names the author and links to the project page on GitHub.",
                "Pre-release for testing: checked on one UHD player so far, BDXL blanks (66/100 GB) not yet. "
                "Feedback is welcome.",
            ))),
    Release("1.41.0", "2026-12-09",
            de=Notes("Ton und Untertitel beim Filmstart", (
                "Pro Film lässt sich festlegen, mit welcher Tonspur er startet und welche Untertitel dann "
                "eingeschaltet sind: „Beim Start“ unter den Tonspuren und Untertiteln im Film-Knoten.",
                "Ohne Vorgabe entscheidet wie bisher der Player. Was im Sprachmenü oder mit der Fernbedienung "
                "gewählt wird, geht vor und bleibt beim nächsten Start erhalten.",
                "Behoben: Beim Hinzufügen vieler Spuren wurden die Zeilen im Film-Knoten zusammengedrückt.",
            )),
            en=Notes("Audio and subtitles at movie start", (
                "For each movie you can set which audio track it starts with and which subtitles are switched on: "
                "“At start” below the audio tracks and subtitles in the movie node.",
                "Without a setting, the player decides as before. A choice in the language menu or with the remote "
                "takes priority and is kept for the next start.",
                "Fixed: adding many tracks squeezed the rows in the movie node.",
            ))),
    Release("1.40.2", "2026-12-07",
            de=Notes("Menü-Buttons auf Samsung-Playern", (
                "Auf manchen Samsung-Playern (z. B. BD-E5300) zeigten Menüs nur den Hintergrund ohne Buttons. "
                "Menü-Stream und Farbpalette sind jetzt so aufgebaut, dass die Buttons dort erscheinen.",
                "Brennen: Zwei gleiche Laufwerke sind in der Liste unterscheidbar. Unter Linux wird die Disc nach "
                "dem Brennen bei Bedarf neu eingelesen, damit sie geprüft werden kann.",
            )),
            en=Notes("Menu buttons on Samsung players", (
                "On some Samsung players (e.g. BD-E5300), menus showed only the background without buttons. The "
                "menu stream and color palette are now built so that the buttons appear there.",
                "Burning: two identical drives can be told apart in the list. On Linux, the disc is reloaded after "
                "burning when needed so it can be verified.",
            ))),
    Release("1.40.1", "2026-11-28",
            de=Notes("Untertitel in der Größe des Films", (
                "SRT-Untertitel werden jetzt in der Größe des Films umgewandelt: 720p und SD bekommen passende "
                "Untertitel statt solcher für 1080p, die oft außerhalb des Bildes lagen. Bei SD in 16:9 wird die "
                "Schrift nicht mehr breitgezogen.",
                "Jeder Film bekommt seine Untertitel mit seiner eigenen Bildrate, nicht mehr mit der des ersten "
                "Films.",
                "Fertige .sup-Untertitel in einer anderen Größe als das Video erhalten eine Warnung.",
            )),
            en=Notes("Subtitles at the movie's size", (
                "SRT subtitles are now converted at the movie's size: 720p and SD get matching subtitles instead of "
                "1080p ones, which often ended up outside the picture. With SD in 16:9, the text is no longer "
                "stretched.",
                "Each movie gets its subtitles at its own frame rate, no longer at the first movie's.",
                "Ready-made .sup subtitles in a different size than the video now get a warning.",
            ))),
    Release("1.40.0", "2026-11-28",
            de=Notes("Richtige Bildrate, neue Lizenz", (
                "Die Bildrate roher H.264-Videos (.264, .h264, .avc) wird jetzt aus dem Video selbst gelesen. "
                "Bisher konnte ein Video mit 29,97 fps in 720p doppelt so schnell laufen, und 23,976 fps wurde zu "
                "24 fps.",
                "Ältere Projekte werden beim Öffnen korrigiert; ein Hinweis nennt die betroffenen Filme. Bitte "
                "danach speichern und die Disc neu exportieren.",
                "Neuer Hinweis: 720p ist auf der Blu-ray nur mit 23,976, 24, 50 oder 59,94 fps erlaubt.",
                "OpenBDAuth steht jetzt unter der Apache License 2.0 mit Commons Clause: weiter kostenlos, auch "
                "kommerziell, Discs dürfen verkauft werden, das Programm selbst nicht.",
            )),
            en=Notes("Correct frame rate, new license", (
                "The frame rate of raw H.264 videos (.264, .h264, .avc) is now read from the video itself. Until "
                "now, a 720p video at 29.97 fps could play twice as fast, and 23.976 fps became 24 fps.",
                "Older projects are corrected when opened; a message names the affected movies. Please save "
                "afterwards and export the disc again.",
                "New hint: on Blu-ray, 720p is only allowed at 23.976, 24, 50 or 59.94 fps.",
                "OpenBDAuth is now under the Apache License 2.0 with the Commons Clause: still free, also "
                "commercially, discs may be sold, the program itself may not.",
            ))),
    Release("1.36.0", "2026-11-24",
            de=Notes("Disc-Größe gehört zum Projekt", (
                "Die Disc-Größe (BD-25 oder BD-50) stellst du jetzt im Start-Knoten der Disc ein, neben Name, Titel "
                "und Sprache. Sie wird mit dem Projekt gespeichert.",
                "Vorbereiten zeigt die Größe mit dem Füllstand an; „ändern“ springt zum Start-Knoten. Ältere "
                "Projekte übernehmen beim Öffnen die bisherige Einstellung.",
            )),
            en=Notes("Disc size belongs to the project", (
                "You now set the disc size (BD-25 or BD-50) in the disc's start node, next to name, title and "
                "language. It is saved with the project.",
                "Prepare shows the size with the fill level; “change” jumps to the start node. Older projects take "
                "over the previous setting when opened.",
            ))),
    Release("1.35.0", "2026-11-24",
            de=Notes("Menüs schneller bauen", (
                "„＋ Button“ im Menü-Knoten bietet fertige Buttons an: Film starten, Ton, Untertitel und Kapitel – "
                "mit Ziel und Beschriftung, ein Klick genügt.",
                "Welcher Button beim Öffnen eines Menüs ausgewählt ist, lässt sich jetzt direkt beim Button "
                "festlegen. Automatisch ist es der erste Button, der etwas abspielt oder einstellt – auch "
                "„FILM STARTEN“. Im Viewer zeigt ein ▶ den Start-Button.",
                "Stil und Farben der Buttons stehen beim angeklickten Button. Auch Text-Buttons haben jetzt "
                "einstellbare Farben; bestehende Menüs sehen aus wie bisher.",
            )),
            en=Notes("Build menus faster", (
                "“＋ Button” on a menu node offers ready-made buttons: play film, audio, subtitles and chapters – "
                "with target and label, one click is enough.",
                "Which button is selected when a menu opens can now be set right on the button. Automatically it "
                "is the first button that plays or sets something – including “PLAY MOVIE”. In the viewer a ▶ "
                "marks the start button.",
                "Button style and colours are shown with the clicked button. Text buttons now have adjustable "
                "colours too; existing menus look as before.",
            ))),
    Release("1.34.1", "2026-11-22",
            de=Notes("Hinweis auf andere Brennprogramme", (
                "Der Bereich Brennen erinnert daran, dass sich die ISO auch mit jedem anderen Brennprogramm brennen "
                "lässt – auch im Hinweis nach einem Schreibfehler.",
            )),
            en=Notes("Hint about other burning programs", (
                "The Burn area mentions that the ISO can also be burned with any other burning program – also in "
                "the hint after a write error.",
            ))),
    Release("1.34.0", "2026-11-22",
            de=Notes("Zuverlässiger BD-R brennen unter Windows", (
                "Leere BD-R schreibt OpenBDAuth unter Windows jetzt selbst, ohne die Defektverwaltung von Windows. "
                "Damit brannten Rohlinge zuvor nur langsam und brachen kurz vor dem Ende ab.",
                "Der volle Platz einer BD-R steht zur Verfügung (25 GB statt rund 24,2 GB).",
                "Bei einem Brennfehler nennt das Protokoll den genauen Fehlercode des Laufwerks.",
            )),
            en=Notes("More reliable BD-R burning on Windows", (
                "On Windows, OpenBDAuth now writes blank BD-R discs itself, without Windows' defect management. "
                "With it, discs burned slowly and failed shortly before the end.",
                "The full capacity of a BD-R is available (25 GB instead of about 24.2 GB).",
                "After a burn error, the log shows the drive's exact error code.",
            ))),
    Release("1.33.1", "2026-11-22",
            de=Notes("Klarere Brennfehler", (
                "Unter Windows steht nach einem Brennfehler der echte Fehlercode von Windows in der Meldung, nicht "
                "mehr nur ein allgemeiner.",
                "Der Hinweis nach einem Schreibfehler richtet sich nach der benutzten Geschwindigkeit: Er nennt die "
                "nächst langsamere Stufe oder rät, wenn schon die langsamste lief, zu Rohlingen einer anderen Marke.",
            )),
            en=Notes("Clearer burn errors", (
                "On Windows, a burn error now shows the real error code from Windows instead of only a generic one.",
                "The hint after a write error depends on the speed used: it names the next slower speed or, if the "
                "slowest was already used, suggests discs of a different brand.",
            ))),
    Release("1.33.0", "2026-11-21",
            de=Notes("Sichereres Brennen", (
                "„Automatisch“ brennt jetzt mit höchstens 4× statt mit der höchsten Stufe des Laufwerks. Das schont "
                "Rohling und Brenner; eine ausdrücklich gewählte Stufe bleibt.",
                "Nach einem Schreibfehler sagt das Programm, was das für die Disc heißt und was beim nächsten "
                "Versuch hilft.",
                "Unter Windows zeigt das Protokoll die tatsächliche Geschwindigkeit, Zeit und Restzeit, den echten "
                "Fehlercode und nach einem Fehler, wie weit gebrannt wurde.",
            )),
            en=Notes("Safer burning", (
                "“Automatic” now burns at 4× at most instead of the drive's highest speed. This is easier on disc "
                "and burner; a speed you choose yourself is kept.",
                "After a write error, the app explains what this means for the disc and what helps next time.",
                "On Windows, the log shows the actual speed, elapsed and remaining time, the real error code and, "
                "after an error, how far the burn got.",
            ))),
    Release("1.32.2", "2026-11-12",
            de=Notes("Hinweis im Simulator", (
                "Bei der Simulation aus dem Projekt sagt ein Hinweis, dass keine Filmbilder gezeigt werden. "
                "Standbilder gibt es beim Öffnen der fertigen Disc.",
            )),
            en=Notes("Hint in the simulator", (
                "When simulating from the project, a hint explains that no film images are shown. Stills appear "
                "when you open the finished disc.",
            ))),
    Release("1.32.1", "2026-11-12",
            de=Notes("Korrektur für Linux", (
                "Im Linux-Paket starten Programme vom System wieder zuverlässig, etwa zum Öffnen von ISOs im "
                "Simulator oder zum Brennen.",
            )),
            en=Notes("Fix for Linux", (
                "In the Linux package, system programs start reliably again, for example to open ISOs in the "
                "simulator or to burn.",
            ))),
    Release("1.32.0", "2026-11-11",
            de=Notes("Brennen jetzt auch unter Windows", (
                "Der Bereich Brennen funktioniert unter Windows mit dem eingebauten Brenndienst, ohne "
                "Zusatzprogramm und ohne Admin-Rechte.",
                "Prüfen nach dem Brennen ist robuster: Ein kurzer Lesefehler bricht nicht mehr ab, die Stelle "
                "wird erneut gelesen.",
            )),
            en=Notes("Burning on Windows too", (
                "The Burn workspace works on Windows with the built-in burning service, without extra software "
                "or admin rights.",
                "Verifying after burning is more robust: a brief read error no longer stops it, the spot is read "
                "again.",
            ))),
    Release("1.31.0", "2026-11-11",
            de=Notes("Brennen jetzt auch unter Linux", (
                "Der Bereich Brennen funktioniert unter Linux mit xorriso. Fehlt es, zeigt OpenBDAuth den passenden "
                "Installationsbefehl.",
                "Neu überall: „Diagnose kopieren“ legt alle Angaben zu Laufwerk und Disc in die Zwischenablage, "
                "zum Weitergeben bei Problemen.",
                "Unter Linux öffnet der Simulator jetzt auch ISO-Dateien.",
            )),
            en=Notes("Burning on Linux too", (
                "The Burn workspace works on Linux with xorriso. If it is missing, OpenBDAuth shows the right "
                "install command.",
                "New everywhere: “Copy diagnostics” puts all drive and disc details on the clipboard, to pass on "
                "when something goes wrong.",
                "On Linux the simulator now opens ISO files too.",
            ))),
    Release("1.30.4", "2026-11-11",
            de=Notes("Größen überall gleich", (
                "Alle Größen rechnen jetzt wie BD-25 und BD-50: Eine ISO hat beim Export und beim Brennen dieselbe "
                "Größe, eine leere BD-25 hat 25,0 GB.",
            )),
            en=Notes("Sizes match everywhere", (
                "All sizes are now counted like BD-25 and BD-50: an ISO has the same size when exporting and "
                "burning, an empty BD-25 holds 25.0 GB.",
            ))),
    Release("1.30.3", "2026-11-11",
            de=Notes("Nach dem Export geht es weiter", (
                "Nach einer ISO ist der Hauptknopf „Zum Brennen“, nach einem BDMV-Ordner „Fertig“. "
                "Erneut exportieren bleibt als normaler Knopf daneben.",
                "Ändert sich das Projekt danach, ist wieder „Export starten“ der Hauptknopf.",
            )),
            en=Notes("Carry on after exporting", (
                "After an ISO the main button is “Go to Burn”, after a BDMV folder “Done”. "
                "Export again stays as a normal button next to it.",
                "If the project changes afterwards, “Start Export” is the main button again.",
            ))),
    Release("1.30.2", "2026-11-11",
            de=Notes("Projekt in der Mitte", (
                "Der Projektname mit dem Menü Neu, Öffnen und Speichern steht jetzt in der Mitte der oberen Leiste. "
                "Links die Bereiche, rechts die Aktionen.",
            )),
            en=Notes("Project in the middle", (
                "The project name with its New, Open and Save menu now sits in the middle of the top bar. "
                "Workspaces on the left, actions on the right.",
            ))),
    Release("1.30.1", "2026-11-11",
            de=Notes("Aufgeräumte Oberfläche auf dem Mac", (
                "Die Schrift in den Knoten ist auf dem Mac so groß wie unter Windows.",
                "Zahlenfelder sehen überall aus wie die übrigen Eingabefelder, mit gut greifbaren Pfeilen.",
                "Beim Export steht die Prozentzahl gut lesbar unter dem Balken, der Füllstand in Vorbereiten neben "
                "dem Balken. Die Lizenzliste im Info-Fenster hat mehr Luft.",
            )),
            en=Notes("Tidier interface on the Mac", (
                "Text in the nodes is as large on the Mac as on Windows.",
                "Number fields look like the other input fields everywhere, with easy-to-hit arrows.",
                "During export the percentage is shown legibly below the bar, the fill level in Prepare next to "
                "the bar. The licence list in the info window has more breathing room.",
            ))),
    Release("1.30.0", "2026-11-11",
            de=Notes("Brennen direkt im Programm (macOS)", (
                "Neuer Bereich Brennen: eine fertige ISO auf Blu-ray brennen, so oft du willst, ohne neu zu packen. "
                "Zuletzt verwendete ISOs stehen gleich bereit.",
                "BD-R und BD-RE: eine BD-RE mit Daten wird nach Rückfrage gelöscht. Auf Wunsch wird die Disc danach "
                "geprüft und nach erfolgreichem Brennen ausgeworfen.",
                "Nach dem Export führt „Zum Brennen“ direkt dorthin. Windows und Linux folgen.",
            )),
            en=Notes("Burn right in the app (macOS)", (
                "New Burn workspace: burn a finished ISO to Blu-ray as often as you like, without rebuilding. "
                "Recently used ISOs are right at hand.",
                "BD-R and BD-RE: a BD-RE with data is erased after asking. Optionally the disc is verified "
                "afterwards and ejected after a successful burn.",
                "After exporting, “Go to Burn” takes you there. Windows and Linux will follow.",
            ))),
    Release("1.29.1", "2026-10-30",
            de=Notes("Hinweis zum Ton in Videos", (
                "Hat ein Video unter Vorbereiten eine Tonspur, weist ein kurzer Hinweis darauf hin, dass sie nicht "
                "übernommen wird. Den Ton bitte als eigene Datei in guter Qualität hinzufügen, zum Beispiel als WAV.",
            )),
            en=Notes("Note on audio in videos", (
                "If a video under Prepare has an audio track, a short note says that it is not used. Please add the "
                "audio as a separate file in good quality, for example as WAV.",
            ))),
    Release("1.29.0", "2026-10-30",
            de=Notes("Neue obere Leiste", (
                "Links stehen Logo, Name und Version. Ein Klick darauf öffnet die Neuerungen, F1 weiterhin das "
                "Info-Fenster.",
                "Vorbereiten und Disc sind Reiter, der aktive Bereich ist unterstrichen.",
                "Neu, Öffnen und Speichern stecken im Menü am Projektnamen. Ein Punkt davor zeigt ungespeicherte "
                "Änderungen; die Tastenkürzel bleiben.",
                "Rückgängig und Wiederholen sind nur noch Symbole, der Tooltip nennt den Schritt.",
                "„Arbeitsbereich“ heißt jetzt „Ansicht“. Bei wenig Platz wird erst der Projektname gekürzt, kein Knopf "
                "verschwindet.",
            )),
            en=Notes("New top bar", (
                "The logo, name and version sit on the left. Clicking them opens What's new; F1 still opens the "
                "About window.",
                "Prepare and Disc are tabs, the active area is underlined.",
                "New, Open and Save live in the menu on the project name. A dot in front of it shows unsaved changes; "
                "the shortcuts stay.",
                "Undo and Redo are icons only, the tooltip names the step.",
                "“Workspace” is now called “View”. When space runs short, the project name is shortened first, no "
                "button disappears.",
            ))),
    Release("1.28.0", "2026-10-30",
            de=Notes("Neuerungen im Info-Fenster", (
                "Neuer Reiter „Neuerungen“ im Info-Fenster (ⓘ oder F1): die wichtigsten Änderungen jeder Version, "
                "in der Sprache der Oberfläche.",
            )),
            en=Notes("What's new in the About window", (
                "New tab “What's new” in the About window (ⓘ or F1): the main changes of every version, in the "
                "interface language.",
            ))),
    Release("1.27.4", "2026-10-30",
            de=Notes("Vorbereiten unter Linux", (
                "Beim Hinzufügen unter Vorbereiten nutzt OpenBDAuth jetzt immer das mitgelieferte ffprobe. Unter Linux "
                "hieß es vorher bei jeder Datei „weder Bild noch Ton gefunden“.",
            )),
            en=Notes("Prepare on Linux", (
                "When adding files under Prepare, OpenBDAuth now always uses the bundled ffprobe. On Linux, every file "
                "was reported as having “neither picture nor audio”.",
            ))),
    Release("1.27.3", "2026-10-30",
            de=Notes("Pakete für Windows, Linux und macOS", (
                "Fertige Pakete für Linux (ab Ubuntu 22.04, Debian 12, Mint 21) und macOS (Apple Silicon, ab macOS 13), "
                "mit ffmpeg und tsMuxeR.",
                "Installer für Windows: ohne Admin-Rechte, mit Eintrag im Startmenü und Deinstallation über „Apps“.",
                "Kann ffprobe eine Datei nicht lesen, nennt Vorbereiten jetzt den Grund statt „weder Bild noch Ton "
                "gefunden“.",
                "Projekte von Windows lassen sich unter Linux und macOS öffnen; ihre Dateien können neu verknüpft "
                "werden.",
                "Text-Buttons sind mindestens 20 Pixel hoch. Flachere ließen Vorschau und Export abbrechen.",
            )),
            en=Notes("Packages for Windows, Linux and macOS", (
                "Ready-made packages for Linux (Ubuntu 22.04, Debian 12, Mint 21 or newer) and macOS (Apple Silicon, "
                "macOS 13 or newer), with ffmpeg and tsMuxeR.",
                "Windows installer: no admin rights needed, Start menu entry, uninstall via “Apps”.",
                "If ffprobe cannot read a file, Prepare now names the reason instead of “neither picture nor audio "
                "found”.",
                "Projects from Windows open on Linux and macOS; their files can be relinked.",
                "Text buttons are at least 20 pixels high. Flatter ones made the preview and the export fail.",
            ))),
    Release("1.27.2", "2026-10-23",
            de=Notes("Meldungen in der Sprache der Oberfläche", (
                "Prüfung vor dem Export, Disc-Simulator, Vorbereiten und die Hinweise zu Videos melden sich jetzt in "
                "der eingestellten Sprache.",
            )),
            en=Notes("Messages in the interface language", (
                "The check before export, the disc simulator, Prepare and the notes on videos now speak the selected "
                "language.",
            ))),
    Release("1.27.1", "2026-10-23",
            de=Notes("Kürzerer Fenstertitel", (
                "Der Fenstertitel zeigt OpenBDAuth, die Version und den Namen der Disc.",
            )),
            en=Notes("Shorter window title", (
                "The window title shows OpenBDAuth, the version and the name of the disc.",
            ))),
    Release("1.27.0", "2026-10-23",
            de=Notes("Sprache der Oberfläche und der Disc getrennt", (
                "Neuer Knopf DE / EN in der oberen Leiste. Die Sprache gilt für das Programm, nicht für ein Projekt; "
                "beim ersten Start folgt sie dem System.",
                "Die „Sprache der Disc“ (Start-Knoten) bestimmt die Beschriftungen auf der Disc, etwa KAPITEL 3 oder "
                "CHAPTER 3. Eine deutsche Disc bleibt deutsch, auch wenn das Programm auf Englisch läuft.",
                "Neue Projekte entstehen in der Sprache der Oberfläche.",
            )),
            en=Notes("Separate languages for the interface and the disc", (
                "New DE / EN button in the top bar. The language applies to the program, not to a project; on the "
                "first start it follows the system.",
                "The “disc language” (start node) sets the labels on the disc, such as CHAPTER 3 or KAPITEL 3. A German "
                "disc stays German even when the program runs in English.",
                "New projects are created in the interface language.",
            ))),
    Release("1.26.1", "2026-10-23",
            de=Notes("Eine Version für alles", (
                "Die separate Designer-Edition gibt es nicht mehr. Menü-Designer und Disc-Simulator sind Teil der "
                "normalen Version.",
                "Bilder und MP4-Dateien gelten auf der Disc-Seite nicht mehr als Platzhalter-Video. Solche Dateien "
                "gehen über Vorbereiten.",
            )),
            en=Notes("One edition for everything", (
                "The separate Designer edition is gone. The menu designer and the disc simulator are part of the "
                "regular version.",
                "Pictures and MP4 files no longer count as placeholder video on the disc page. Such files go through "
                "Prepare.",
            ))),
    Release("1.26.0", "2026-10-23",
            de=Notes("Neuer Name: OpenBDAuth", (
                "Das Programm heißt jetzt OpenBDAuth (vorher BDauthMax). Bestehende Projekte lassen sich weiter öffnen.",
                "Fensteranordnung und Einstellungen von Vorbereiten starten einmal frisch.",
            )),
            en=Notes("New name: OpenBDAuth", (
                "The program is now called OpenBDAuth (formerly BDauthMax). Existing projects still open.",
                "The window layout and the Prepare settings start fresh once.",
            ))),
    Release("0.1 – 1.25", "2026-09-08", until="2026-10-23",
            de=Notes("Die Grundlagen", (
                "Blu-ray-Discs in 2D und 3D (MVC) mit echten HDMV-Menüs, als BDMV-Ordner oder ISO.",
                "Die Disc als Knoten-Graph: Start, Filme und Menüs; jede Verbindung ist ein Sprung auf der Disc.",
                "Menü-Designer im Viewer: Buttons frei platzieren, Formen, Hilfslinien, Ausrichten, eigene "
                "Hintergründe pro Menü (Bild oder Video, mit Musik).",
                "Kapitel-, Ton- und Untertitelmenüs aus Vorlagen und mit dem Generator.",
                "Vorbereiten: beliebiges Material Blu-ray-gerecht umwandeln, auch 3D aus Full-TAB und Full-SBS, mit "
                "Warteschlange.",
                "Prüfung vor dem Export und Disc-Simulator, um die Disc ohne Brennen durchzuklicken.",
            )),
            en=Notes("The foundations", (
                "Blu-ray discs in 2D and 3D (MVC) with real HDMV menus, as a BDMV folder or an ISO.",
                "The disc as a node graph: start, films and menus; every connection is a jump on the disc.",
                "Menu designer in the viewer: place buttons freely, shapes, guide lines, alignment, own backgrounds per "
                "menu (picture or video, with music).",
                "Chapter, audio and subtitle menus from templates and with the generator.",
                "Prepare: turn any material into Blu-ray-ready files, including 3D from full TAB and full SBS, with a "
                "queue.",
                "Check before export and a disc simulator to click through the disc without burning.",
            ))),
)
