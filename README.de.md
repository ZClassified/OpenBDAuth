# OpenBDAuth

[![English](https://img.shields.io/badge/lang-English-lightgrey)](README.md)
[![Deutsch](https://img.shields.io/badge/lang-Deutsch-1F6FEB)](README.de.md)

[![Version 1.52.0-beta.1](https://img.shields.io/badge/Version-1.52.0--beta.1-orange)](CHANGELOG.md)
[![Plattform Windows | Linux | macOS](https://img.shields.io/badge/Plattform-Windows%20%7C%20Linux%20%7C%20macOS-0078D6)](#plattformen)
[![Download](https://img.shields.io/badge/Download-Releases-2EA44F)](../../releases/latest)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Lizenz Apache 2.0 + Commons Clause](https://img.shields.io/badge/Lizenz-Apache%202.0%20%2B%20Commons%20Clause-007EC6)](LICENSE)

[![Oberfläche: Desktop-Programm](https://img.shields.io/badge/Oberfl%C3%A4che-Desktop--Programm-2EA44F)](#funktionen)
[![Blu-ray 2D + 3D (MVC)](https://img.shields.io/badge/Blu--ray-2D%20%2B%203D%20%28MVC%29-2EA44F)](#funktionen)
[![Ultra HD Blu-ray: 4K · HDR10](https://img.shields.io/badge/Ultra%20HD%20Blu--ray-4K%20%C2%B7%20HDR10-2EA44F)](#ultra-hd-blu-ray)
[![Menüs: HDMV, frei gestaltbar](https://img.shields.io/badge/Men%C3%BCs-HDMV%2C%20frei%20gestaltbar-2EA44F)](#funktionen)
[![Surround 5.1 & 7.1](https://img.shields.io/badge/Surround-5.1%20%26%207.1-2EA44F)](#formate)
[![HD-Ton: TrueHD · DTS-HD 1:1](https://img.shields.io/badge/HD--Ton-TrueHD%20%C2%B7%20DTS--HD%201%3A1-2EA44F)](#formate)
[![Encoder eingebaut](https://img.shields.io/badge/Encoder-eingebaut-2EA44F)](#funktionen)
[![Disc-Simulator eingebaut](https://img.shields.io/badge/Disc--Simulator-eingebaut-2EA44F)](#disc-prüfen)
[![Ausgabe BDMV + ISO](https://img.shields.io/badge/Ausgabe-BDMV%20%2B%20ISO-2EA44F)](#funktionen)

**OpenBDAuth** ist ein freies Blu-ray-Authoring-Programm. Es macht aus eigenem Videomaterial **2D- und 3D-Blu-rays (MVC)** und **Ultra HD Blu-rays (4K, SDR und HDR10)** mit **echten HDMV-Menüs** – Pfeiltasten-Navigation, mehrere Menüseiten, Kapitel-, Ton- und Untertitelmenüs – als BDMV-Ordner oder brennfertige ISO. Ein eingebauter Encoder bereitet beliebiges Material (MP4, MOV, MKV, 3D als Full-TAB/SBS) Blu-ray-gerecht vor.

Alles geschieht in einer grafischen Oberfläche: Die Disc entsteht als Knoten-Graph, die Buttons der Menüs werden direkt im Viewer platziert. Die Oberfläche gibt es auf Deutsch und Englisch.

![Hauptfenster von OpenBDAuth: oben das Tonmenü im Viewer, unten die Disc als Knoten-Graph, rechts der Inspektor](docs/screenshots/main-window.jpg)

*Arbeitsbereich Disc: Menü-Designer mit Hilfslinien und Ziel-Plaketten, Knoten-Graph mit Rahmen, Inspektor.*

![Disc-Simulator: Tonmenü der fertigen Disc, virtuelle Fernbedienung und Protokoll](docs/screenshots/simulator.jpg)

*Disc-Simulator: die Disc vor dem Brennen mit der virtuellen Fernbedienung durchklicken.*

## Stand

OpenBDAuth wird von einer Person entwickelt und auf der vorhandenen Hardware getestet:

- **Player:** Sony UBP-X700, Sony BDP-S4200, PlayStation 3 und ein Panasonic DMP-BDT111EG (2D, 3D, Menüs, Kapitel, Ton- und Untertitelwahl – Einzelheiten in **[HARDWARE_TESTS.md](HARDWARE_TESTS.md)**). Ein Nutzer hat Menüs und Untertitel außerdem auf einem Samsung BD-E5300 bestätigt. Andere Player können sich anders verhalten; der HDMV-Standard lässt Spielraum.
- **Ultra HD Blu-ray:** neu in 1.50. Selbst gebrannte Discs (BD-25) liefen auf dem Sony UBP-X700 in SDR und HDR10 und bei einem Tester auf einem LG UP970; BD-50 hat der Tester ebenfalls gebrannt und abgespielt. Auch eine volle Disc mit 100 GB (BDXL) hat er gebrannt und geprüft: mit 8× gebrannt ruckelte sie am Ende, mit 2× lief sie sauber. BD-R XL deshalb mit 2× brennen.
- **Brennen:** bestätigt unter Windows und macOS mit einem HL-DT-ST BP40NS20 (BD-RE), unter Windows auch mit einem MATSHITA BD-MLT UJ272 S, unter Linux durch einen Tester mit einem ASUS BW-16D1HT, samt Prüfen nach dem Brennen.
- **Software-Player** wie VLC können Blu-ray-Menüs nur teilweise. Kodi oder ein Hardware-Player zeigen verlässlicher, wie die Disc wirkt.

Bevor du viele Discs brennst, teste eine auf deinem Player – dafür eignet sich eine BD-RE. Rückmeldungen mit dem Player-Modell sind sehr willkommen.

---

## Funktionen

### Drei Arbeitsbereiche

- **Vorbereiten** – macht aus beliebigem Material Disc-fertige Dateien:
  - 2D-Video (H.264, Blu-ray-konform; 720p/1080, 1080i sowie SD in 576i/480i mit erhaltenen Halbbildern, 25p als PsF, 30/60 fps werden auf 29,97/59,94 angepasst)
  - Ultra-HD-Video (HEVC 10 Bit, 2160p oder 1080p, SDR und HDR10), siehe [Ultra HD Blu-ray](#ultra-hd-blu-ray)
  - 3D-Video aus Full-TAB (1920 × 2160) oder Full-SBS (3840 × 1080) als MVC (`.264` + `.mvc`), eigener plattformübergreifender MVC-Weg
  - Ton (AC-3, DTS, LPCM; 1:1-Übernahme, wo möglich)
  - Warteschlange: alles hineinziehen, je Datei festlegen, über Nacht abarbeiten lassen; Füllstand für BD-25/BD-50, bei Ultra HD auch BD-100
  - Ergebnisse kommen nur per Klick in die Disc („In Film-Knoten übernehmen“)
- **Disc** – baut die Blu-ray als Knoten-Graph:
  - Start-, Film- und Menü-Knoten; eine Verbindung ist ein Sprung (Button → Film, Film-Ende → Menü, Film → Film)
  - Viewer als Menü-Designer: Buttons frei platzieren, Hilfslinien, Abstands- und Ausrichtungshilfe, Title-Safe-Rahmen; Fernbedienungs-Modus zum Durchprobieren
  - Menü-Design: Das Aussehen kommt aus deinem eigenen Hintergrund pro Menü – Bild oder Video, auf Wunsch mit Musik, gestaltet in deinem Grafik- oder Schnittprogramm. OpenBDAuth legt die Buttons darüber: als Text-Buttons mit eigenen Farben für normal, ausgewählt und aktiviert, oder als schlichtes Highlight (Linie, Kreis, Dreieck), wenn die Beschriftung schon im Hintergrund steht
  - Kapitel- und Sprachmenüs in einem Schritt, angelegt aus den Kapiteln, Ton- und Untertitelspuren des Films, mit fertig verdrahteten Buttons, Seiten und Navigation. Danach sind es normale Menüs, die du frei bearbeitest; es gibt keine Design-Vorlagen und keine Bindung an eine Vorgabe
  - 3D-Filme wahlweise in 2D starten („Play 2D“)
  - Prüfung vor dem Export, mit Hinweis, wenn Ton, Untertitel oder Kapitel nicht zur Länge des Films passen, und **Disc-Simulator**: das Projekt oder eine fertige Disc mit virtueller Fernbedienung durchklicken, ohne zu brennen
- **Brennen** – schreibt eine fertige ISO 1:1 auf Blu-ray (Windows, macOS und Linux):
  - beliebig oft, ohne neu zu packen; zuletzt verwendete ISOs, bis zu 10 Kopien
  - BD-R und BD-RE (wird bei Bedarf gelöscht), Prüfen nach dem Brennen auf Wunsch, Auswerfen nur nach Erfolg

### Erzeugte Blu-ray

- **HDMV-Menüs** (Interactive Graphics, vorgeladener Menüstrom), Seitenwechsel ohne Ladepause, Buttons mit den Zuständen normal / ausgewählt / aktiviert
- **Kapitel, Ton und Untertitel** aus dem Menü; eine im Film gewählte Spur bleibt beim nächsten Start erhalten. Pro Film lässt sich festlegen, mit welcher Ton- und Untertitelspur er startet. „Nächstes Kapitel“ führt im letzten Kapitel ans Filmende und damit zum nächsten Film oder ins Menü
- **3D (MVC)** mit SSIF-Interleaving; Umschaltung auf 3D nur auf 3D-fähigen Playern, auf 2D-Fernsehern läuft der Film in 2D
- **ISO** mit eigener UDF-2.50-Engine (große Dateien, 3D-Interleaving)
- **Disc-Titel** im Player statt „BD-RE“
- Mitgelieferte Schriften (Liberation Sans, Noto Sans) für Buttons und Untertitel

### Ultra HD Blu-ray

Ob ein Projekt eine Blu-ray oder eine Ultra HD Blu-ray wird, wählst du beim Anlegen; ändern lässt es sich später über das Format oben in der Leiste. Eine Ultra HD Blu-ray spielt **nur auf UHD-Playern**, auch ihre HD-Filme, und kann kein 3D.

- **Video:** HEVC (Main 10) in 2160p oder 1080p mit 23,976 / 24 / 25 / 50 / 59,94 fps, in SDR (BT.709, BT.2020) oder HDR10
- **Encoder:** x265 mit festen Datenraten (2160p: 25 bis 60 Mbit/s). OpenBDAuth zeigt, wie viel Film damit auf die Disc passt, und prüft jedes Ergebnis. Fertige HEVC-Ströme werden ohne neue Kodierung übernommen und ebenfalls geprüft
- **Menüs, Kapitel, Ton und Untertitel** wie auf der Blu-ray. Auf HDR10-Discs rechnet OpenBDAuth Menüs und `.srt`-Untertitel nach HDR um, damit sie nicht blenden; die Helligkeit ist einstellbar. Fertige `.sup`-Untertitel bleiben unverändert und können über HDR sehr hell wirken
- **Disc-Größen:** BD-25, BD-50 und BD-100. Für BD-100 braucht der Brenner BDXL
- **Nicht unterstützt:** Dolby Vision, HDR10+ und HLG. Dynamikbereich und Farbraum der Filme werden nicht umgewandelt

### Neue Versionen

Beim Start fragt OpenBDAuth höchstens einmal am Tag bei GitHub nach, ob es eine neuere Version gibt, und zeigt dann einen Hinweis auf dem Startbildschirm. Heruntergeladen oder installiert wird nichts, und es werden keine Angaben über dich oder deine Projekte gesendet; wie bei jedem Aufruf sieht GitHub deine IP-Adresse. Abschalten lässt es sich im Info-Fenster (Klick auf das Logo oben links).

### Formate

| Art | Disc-Seite (direkt) | Vorbereiten (wird umgewandelt) |
|---|---|---|
| Video | H.264-Elementarstrom (`.264`), `.m2ts`/`.mts` (nur das Video, z. B. vom AVCHD-Camcorder) | alles, was ffmpeg liest (MP4, MOV, MKV, …) |
| Ultra-HD-Video | HEVC-Elementarstrom (`.hevc`, Main 10) | Video mit 10 oder 12 Bit und richtiger Farbkennzeichnung, am besten ProRes 422 oder DNxHR HQX; 3840 × 2160, für 1080p auch 1920 × 1080 |
| 3D | `.264` + `.mvc` (23,976 / 24 fps) | Full-TAB 1920 × 2160 oder Full-SBS 3840 × 1080, 23,976 / 24 fps |
| Ton | AC-3, E-AC-3, DTS / DTS-HD, Dolby TrueHD, WAV (LPCM) | WAV, FLAC und weitere Tondateien (z. B. MP3, AAC); Stereo, 5.1 und 7.1 |
| Untertitel | `.srt` (eigener Renderer, Position wählbar), `.sup` (PGS) | – |
| Kapitel | DaVinci-Resolve-Marker-EDL (`.edl`) | – |

Dolby-TrueHD- und DTS-HD-Spuren werden unverändert auf die Disc übernommen; selbst erzeugen kann OpenBDAuth sie nicht. Dolby Atmos und DTS:X in solchen Spuren kommen dabei mit, sind auf Hardware aber noch nicht getestet.

Den Ton einer Videodatei übernimmt Vorbereiten bewusst nicht: Aus dem Video entsteht nur das Bild. Der Ton gehört als eigene Datei in guter Qualität dazu (am besten WAV aus dem Schnittprogramm), damit nicht versehentlich eine stark komprimierte Spur auf der Disc landet.

---

## Installation

### Plattformen

Fertige Pakete gibt es auf der **[Releases-Seite](../../releases/latest)**. Sie enthalten alles, was OpenBDAuth braucht (Python, Qt, ffmpeg, ffprobe, tsMuxeR); sonst muss nichts installiert werden.

| System | Datei | Voraussetzungen |
|---|---|---|
| Windows | `OpenBDAuth-<Version>-windows-installer.exe` oder `OpenBDAuth-<Version>-windows-portable.zip` (ohne Installation) | Windows 10 oder 11, 64 Bit |
| Linux | `OpenBDAuth-<Version>-linux.tar.gz` | x86-64 mit glibc 2.35 oder neuer: Ubuntu 22.04, Debian 12, Fedora 36, Linux Mint 21 oder neuer |
| macOS | `OpenBDAuth-<Version>-macos.dmg` | Apple Silicon (M1 oder neuer), macOS 13 oder neuer – Intel-Macs werden nicht unterstützt |

Die Pakete sind noch nicht mit einem kommerziellen Zertifikat signiert; Windows und macOS fragen deshalb vor dem ersten Start einmal nach (siehe unten).

### Windows

- **Installer:** `OpenBDAuth-<Version>-windows-installer.exe` ausführen. Er installiert für deinen Benutzer ohne Admin-Rechte (auf Wunsch für alle Benutzer) und legt einen Eintrag im Startmenü an; deinstallieren über Einstellungen → Apps.
- **Ohne Installation:** `OpenBDAuth-<Version>-windows-portable.zip` an beliebiger Stelle entpacken und `OpenBDAuth.exe` starten. Zum Entfernen den Ordner löschen.
- **Erster Start:** Meldet SmartScreen „Der Computer wurde durch Windows geschützt“, auf **Weitere Informationen** → **Trotzdem ausführen** klicken.

### Linux

```bash
tar xzf OpenBDAuth-<Version>-linux.tar.gz
./OpenBDAuth/OpenBDAuth
```

Es wird nichts installiert; zum Entfernen den Ordner löschen.

**Brennen unter Linux** braucht `xorriso` vom System und Zugriff auf das Laufwerk:

```bash
sudo apt install xorriso            # Ubuntu, Debian, Mint (Fedora: dnf install xorriso, Arch: pacman -S libisoburn)
sudo usermod -aG cdrom $USER        # Arch/Fedora: Gruppe optical; danach ab- und wieder anmelden
```

ISOs im Simulator öffnen nutzt `udisksctl` (auf Desktops vorhanden).

### macOS

1. Das `.dmg` öffnen und **OpenBDAuth** auf **Programme** (Applications) ziehen.
2. **Erster Start:** macOS meldet, dass es OpenBDAuth nicht überprüfen kann. Auf **Fertig** klicken, **Systemeinstellungen → Datenschutz & Sicherheit** öffnen, nach unten scrollen und bei OpenBDAuth auf **Dennoch öffnen** klicken, dann bestätigen. Das ist nur einmal nötig.
3. Meldet macOS, die App sei „beschädigt und kann nicht geöffnet werden“, einmal im Terminal ausführen:

   ```bash
   xattr -dr com.apple.quarantine /Applications/OpenBDAuth.app
   ```

### Aus dem Quellcode

Voraussetzungen: Python 3.10 oder neuer.

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python tools/fetch_tools.py      # ffmpeg, ffprobe und tsMuxeR nach tools/<plattform>/ (Windows, Linux, macOS)
python main.py                   # oder Start_OpenBDAuth.bat
```

Ohne `tools/<plattform>/` sucht OpenBDAuth ffmpeg, ffprobe und tsMuxeR im PATH. Ein Paket für das laufende System baut `python tools/build_release.py`; es prüft sich danach selbst (`OpenBDAuth.exe --selbsttest`); unter Windows mit [Inno Setup 6](https://jrsoftware.org/isinfo.php) entsteht auch der Installer. Auf GitHub bauen die Workflows „Windows-Paket“, „Linux-Paket“ und „macOS-Paket“ die Pakete (Actions → Workflow → „Run workflow“).

---

## Typischer Ablauf

1. **Format wählen:** Blu-ray oder Ultra HD Blu-ray.
2. **Vorbereiten:** Filme, Extras und Tonspuren hineinziehen, je Datei festlegen (2D/3D, Bitrate, Ton), **Starten**.
3. **Übernehmen:** fertige Dateien per Klick in Film-Knoten übernehmen (oder schon vorher „Neuer Film-Knoten …“ als Ziel wählen).
4. **Disc:** Menüs anlegen und gestalten, Kapitel- und Sprachmenüs über die Vorschläge im Graphen, Untertitel und Kapitel auf den Film-Knoten ziehen.
5. **Disc simulieren** und mit der Fernbedienung durchklicken.
6. **Disc erstellen** (Ordner oder ISO), unter **Brennen** auf Blu-ray schreiben, auf dem Player testen.

## Disc prüfen

```bash
python tools/simulate_disc.py <ISO | Disc- oder BDMV-Ordner>          # Bericht für 3D- und 2D-Fernseher
python tools/simulate_disc.py <…> --struktur                           # alle Buttons und MovieObjects im Klartext
python tools/simulate_disc.py <…> --fenster                            # im Simulator-Fenster durchklicken
```

Der Disc-Simulator spielt die Navigation der fertigen Disc nach BD-ROM Part 3 und libbluray nach, drückt jeden Button auf jeder Seite, lässt jeden Film ablaufen und meldet Fehler, Warnungen und Hinweise mit dem Weg dorthin.

## Tests

```bash
python -m unittest discover tests     # oder: python -m pytest tests
```

Ein Teil der Tests braucht ffmpeg mit libx264 und libx265 sowie tsMuxeR (sonst übersprungen). Der Klick-Test der Windows-Oberfläche läuft nur mit `OPENBDAUTH_GUI_SMOKE=1`.

---

## Dokumentation

| Datei | Inhalt |
|---|---|
| [CHANGELOG.md](CHANGELOG.md) | alle Versionen mit Änderungen |
| [HARDWARE_TESTS.md](HARDWARE_TESTS.md) | Brenntests je Version, Player und Fernseher |
| [docs/mvc/](docs/mvc/README.md) | eigener MVC-Encoder für Blu-ray 3D: Wissen, Phasen, Messungen |
| [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) | mitgelieferte Fremdkomponenten und ihre Lizenzen |
| [NOTICE](NOTICE) | Copyright und Namensnennung, in Forks zu behalten |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Fehler, Ideen und Hardware-Tests melden (Englisch) |
| [Roadmap](https://github.com/ZClassified/OpenBDAuth/issues?q=is%3Aissue+state%3Aopen+label%3Aroadmap+sort%3Acreated-asc) | geplante Funktionen, als Issues auf GitHub (Englisch) |

## Projektstruktur

| Ordner | Inhalt |
|---|---|
| `core/` | Datenmodell des Graphen, Export-Adapter, Prüfung, Regeln, Import, Übersetzungen |
| `modules/` | Blu-ray-Erzeugung (`bdmv`, `igs`, `mpls`, `m2ts`, Untertitel, UDF), Export-Ablauf, Disc-Simulator (`bdsim`), Vorbereiten (`prepare`) |
| `mvctools/` | MVC-Rewriter, Prüfung und Analyse (reines Python) |
| `hevctools/` | Prüfung von HEVC-Strömen für Ultra HD (reines Python) |
| `gui/` | Hauptfenster und Arbeitsbereich Disc (`studio`, `node_editor`), Vorbereiten (`prepare`), gemeinsame Bausteine |
| `tools/` | Simulator, Werkzeug-Download, Paketbau |
| `tests/` | Unit-, Oberflächen- und Ende-zu-Ende-Tests |
| `assets/` | Schriften (SIL Open Font License) und Programm-Icon |

---

## Rechtliches

- **Copyright:** © 2026 ZClassified – Original-Repository: [github.com/ZClassified/OpenBDAuth](https://github.com/ZClassified/OpenBDAuth). Forks und abgeleitete Werke müssen die Datei [NOTICE](NOTICE) behalten und OpenBDAuth und dieses Repository als Ursprung nennen.
- **Lizenz:** Apache License 2.0 mit Commons Clause ([LICENSE](LICENSE)). Du darfst OpenBDAuth kostenlos nutzen, auch kommerziell, und die damit erstellten Discs verkaufen. Nicht erlaubt ist, OpenBDAuth selbst, eine veränderte Version oder Teile davon zu verkaufen. Versionen bis einschließlich 1.36.0 sind unter GPL-3.0 erschienen und bleiben unter dieser Lizenz verfügbar. Mitgelieferte Fremdkomponenten (FFmpeg mit x264 und x265, tsMuxeR, Qt, Pillow, Python, Schriften) stehen unter ihren eigenen Lizenzen, siehe [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- **Warum „Open“?** Der Quellcode ist offen und OpenBDAuth ist kostenlos, für alle und für immer. Du darfst ihn lesen, ändern und weitergeben. Nur verkaufen darf ihn niemand. Deshalb gilt OpenBDAuth formal als „Source Available“ und nicht als „Open Source“ im Sinne der OSI.
- **Kein Kopierschutz:** OpenBDAuth erstellt Discs aus eigenem Material. Es umgeht keinen Kopierschutz und entschlüsselt keine Inhalte.
- **Patente:** H.264, MVC und HEVC sind in manchen Ländern patentrechtlich geschützt. Wer Discs gewerblich vertreibt, sollte das für sein Land prüfen.

Entwickelt mit Unterstützung von KI.
