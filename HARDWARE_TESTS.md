# Hardware-Tests

Protokoll aller Brenntests auf echten Playern: was mit welcher Version auf welchem Gerät lief und was nicht.
**Legende:** ✅ läuft · ❌ läuft nicht · ⚠ läuft mit Einschränkung · – nicht getestet

---

## Stand je Player

Letzte Version, mit der eine Funktion auf dem Gerät bestätigt wurde.

| Player | Baujahr | Zuletzt getestet | Filme 2D | Filme 3D | Menü | Menüseiten wechseln | Kapitelsprung | Ton-/Untertitelwahl im Menü | Ultra HD Blu-ray |
|---|---|---|---|---|---|---|---|---|---|
| Sony UBP-X700 | 2018 | v1.52.0-dev | ✅ v1.52.0-dev (auch 1080i50/59,94 und natives SD 576i/480i, 16:9 und 4:3) | ✅ v1.8.5 | ✅ v1.32.0 (7 Menüs; Form-Buttons Dreieck und Kreis ab v1.13.0) | ✅ v1.13.1 (auch zwischen Menü-Playlists; Seite und Button überstehen die Menü-Schleife) | ✅ v1.32.0 (Taste „Nächstes Kapitel“ im Film; 2D und 3D ab v1.8.5) | ✅ v1.13.0 (Ton und Untertitel) | ✅ v1.50.0-beta.8 (HDR10- und SDR-Film auf einer Disc); v1.40.1-dev (`feature/uhd`: 2160p HDR10 und SDR BT.709, mit HDMV-Menü, Kapitel- und Untertitelmenü, Menü und Untertitel über HDR10, BD-RE; Version 3 aus dem Programm) |
| LG UP970 (Linux-Tester) | – | v1.50.0-beta.7 | – | – | ✅ v1.50.0-beta.2 (einfache Menüs) | – | – | – | ✅ v1.50.0-beta.2 (BD-25, 60 Mbit/s, 3 Tonspuren; unter Linux gebrannt); ⚠ v1.50.0-beta.7 (volle BD-100, mit 8× gebrannt: Ruckeln am Ende); ✅ v1.50.0 (dieselbe BD-100 mit 2× gebrannt: sauber bis zum Ende) |
| Sony BDP-S4200 | 2014 | v1.18.1 | ✅ v1.17.7 | ✅ v1.4.0 | ✅ v1.18.1 (7 Menüs; Filmende im Extras-Menü, Trailer vor dem Menü) | ✅ v1.17.7 (zwischen 7 Menü-Playlists) | ✅ v1.17.7 | ✅ v1.17.7 (Ton und Untertitel) | – |
| Sony PlayStation 3 | – | v1.9.7 | ⚠ v1.9.7 (kein Ton) | – | ✅ v1.9.7 | ✅ v1.9.7 | ✅ v1.9.7 | ✅ v1.9.7 (Untertitel an/aus; Ton nicht prüfbar) | – |
| Panasonic DMP-BDT111EG | – | v1.52.0-dev | ✅ v1.52.0-dev (auch 1080i und natives SD); v1.50.0-beta.8 (bis beta.7 ❌: ruckelten oder starteten nicht) | ✅ v1.50.0-beta.8 (bis beta.7 ❌) | ✅ v1.50.0-beta.8 | ✅ v1.17.7 | ✅ v1.17.7 | – (Startspuren ✅ v1.50.0-beta.8) | – |
| Samsung BD-E5300 (Nutzer, Issue #2) | – | v1.50.0-beta.12 | ✅ v1.50.0-beta.12 | – | ✅ v1.40.2 (bis v1.40.1 ❌: keine Buttons) | – | – | – (Startspuren ✅ v1.50.0-beta.8; überschneidende Untertitel ✅ v1.50.0-beta.12) | – |

Der Panasonic hat sich in früheren Versionen als besonders strenger Player erwiesen (siehe Changelog); eine Disc, die dort läuft, gilt als robust. Vorrang haben aber aktuelle Player: Korrekturen für den Panasonic nur, wenn sie die Disc näher an Norm und tsMuxeR bringen, und immer mit Gegenprobe auf dem Sony.

## Geräte

| Gerät | Typ | Hinweis |
|---|---|---|
| Sony UBP-X700 (2018) | Player | 4K-UHD-Player, Blu-ray 3D |
| LG UP970 | Player | 4K-UHD-Player; beim Linux-Tester |
| Sony BDP-S4200 (2014) | Player | Blu-ray 3D |
| Sony BDP-S5100 | Player | – |
| Panasonic DMP-BDT111EG | Player | Blu-ray 3D, strenge Prüfung |
| Sony PlayStation 3 | Spielkonsole als Player | Modell und Firmware nicht erfasst |
| Samsung BD-E5300 | Player | beim Nutzer aus Issue #2; Firmware BSP-E5300WWB-1009.2 |
| LG OLED55C27LA | Fernseher | 2D |
| LG OLED55E6V | Fernseher | 3D |
| HL-DT-ST BP40NS20 | Brenner (USB, extern) | BD-R/BD-RE; Brenntests aus OpenBDAuth unter macOS (ab v1.30.0) und Windows (ab v1.32.0) |
| ASUS BW-16D1HT | Brenner | beim Linux-Tester; Brenntests aus OpenBDAuth unter Linux (xorriso), BD-25 und BD-50 ✅, Auswerfen ✅ (v1.50.0-beta.4), BD-100 gebrannt und geprüft ✅ (v1.50.0-beta.7, mit 2× v1.50.0) |
| MATSHITA BD-MLT UJ272 S | Brenner (USB, extern) | BD-RE unter Windows ✅ (v1.50.0-beta.8, 2x); volle Disc noch offen |
| VLC (macOS) | Software-Player | libbluray; HDMV-Menüs, 3D nur als 2D – kein Ersatz für einen Player |

---

## Testläufe (neueste zuerst)

### 2026-12-24 · v1.52.0 (Entwicklungsstand, `7b7e198`) · `SD_REAL_TEST.iso` · echte SD-Aufnahmen des Linux-Testers

- **Inhalt:** Drei Aufnahmen in PAL 4:3 mit Halbbildern, durch Vorbereiten als 576i mit AC-3 192 kbit/s. 1: DV-AVI vom Typ 1, unteres Halbbild zuerst (19:44 min). 2: MJPEG 768×576 von einer Capture-Karte, Helligkeit 16–235, aber als 0–255 gekennzeichnet (4:50 min). 3: unkomprimiert UYVY 720×576 ohne Angabe zum Seitenverhältnis (3:27 min). Hauptmenü mit Text-Buttons, Kapitel alle zwei Minuten bzw. jede Minute.
- **Simulator:** alle drei Titel erreicht, 0 Fehler, 0 Warnungen, 0 Hinweise.
- **Brennen:** BD-RE im HL-DT-ST BP40NS20 (IMAPI2, 2x), hinter drei USB-Hubs. Die Prüfung meldete eine Abweichung. Beim vollständigen Rücklesen waren 11 Stellen falsch, jeweils nur die ersten 4 Bytes eines 64-KB-Blocks, beim zweiten Lesen genauso. Alle liegen im Videostrom. Das passt nicht zu einer schadhaften Disc. **Gegenprobe am direkten PC-Anschluss:** dieselbe ISO, derselbe Brenner und derselbe Rohling (B), Prüfung fehlerfrei. Auch der Rohling der ersten Test-Disc (A) ließ sich dort fehlerfrei brennen. Ursache waren also sehr wahrscheinlich die Hubs.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | Rohling B, noch mit den 11 falschen Stellen: Alle drei Filme laufen problemlos, Ton synchron. |
| Sony BDP-S5100 | nicht erfasst | ✅ | Rohling B, fehlerfrei gebrannt: läuft problemlos. |
| Panasonic DMP-BDT111EG | nicht erfasst | ❌ Rohling B | Direkt beim Einlegen „Disc nicht kompatibel“, vor und nach dem fehlerfreien Brand, auch nach Trennen vom Strom. |
| Panasonic DMP-BDT111EG | nicht erfasst | ✅ Rohling A | Dieselbe ISO startet problemlos, der erste Film (DV) läuft. MJPEG und unkomprimiert dort nicht getestet. |

- **Folgerung:** Die Meldung lag am einzelnen Rohling, nicht am Inhalt. B ist eine Verbatim BD-RE 25 GB, eine andere vom selben Hersteller liest der Panasonic. Meldet ein Player eine Disc als inkompatibel, zuerst dieselbe ISO auf einem anderen Rohling versuchen.
- **Brennen:** Brenner direkt am PC anschließen, nicht über USB-Hubs, und die Prüfung nach dem Brennen einschalten.

### 2026-12-24 · v1.52.0 (Entwicklungsstand, `eff25bc`) · `INTERLACED_SD_TEST.iso` · 1080i und natives SD

- **Inhalt:** Hauptmenü mit zehn Text-Buttons. Neun kurze Filme aus Vorbereiten mit Testkarte (Kreis, Farbbalken, laufender Balken, gelbes Viereck mit Piepton jede Sekunde), zum Teil mit angehängtem Kameraclip: 1080i50, 1080i59,94, 576i 16:9 und 4:3, 480i 16:9 und 4:3, 576p als PsF, SD auf 1080 hochgerechnet, 24p als Referenz. SRT-Untertitel bei 1080i50, 576i 16:9, 576i 4:3 und 480i 4:3. Dazu ein Clip von 14:49 min in 1080i50 (aus 1080p50 erzeugt) mit AC-3 5.1 und Kapiteln alle zwei Minuten.
- **Simulator:** alle zehn Titel erreicht, keine Befunde.
- **Brennen:** BD-RE mit OpenBDAuth (IMAPI2, 2x). Im MATSHITA BD-MLT UJ272 S blieb das Schreiben 24 min bei 0 % und wurde abgebrochen. Im HL-DT-ST BP40NS20 lief es durch (0,2x bis 0,9x), die Prüfung meldete aber eine **Abweichung ab Sektor 388288 (0,80 GB)**. Lag beim zweiten Brand sehr wahrscheinlich an USB-Hubs, nicht an der Disc (siehe Eintrag zu `SD_REAL_TEST.iso`). Getestet wurde trotzdem mit dieser Disc.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | Alle Filme laufen. Kreise überall rund, Farbbalken bei SD und HD gleich, Ton im Takt mit dem gelben Viereck, Untertitel mittig unten. Langer Clip nur kapitelweise angesprungen, Ton dort synchron. |
| Panasonic DMP-BDT111EG | nicht erfasst | ✅ | 1080i und SD werden abgespielt. 4:3 zuerst auf 16:9 gezogen: Der Player stand auf „16:9 Vollbild“, mit „16:9“ stimmt das Bild. Ton etwas hinter dem Bild, auch bei „Referenz 24p“, also unabhängig von 1080i und SD. Vermutlich Verzögerung in Player oder Fernseher (auf dem Sony an einem anderen Fernseher synchron). Kapiteltaste ohne Wirkung, bei einer Kaufdisc ebenso: liegt nicht an der Disc. |

- **Folgerung:** 1080i und natives SD laufen auf beiden Playern. Wird 4:3 verzerrt gezeigt, zuerst das Bildformat im Player prüfen.
- **Offen:** Kapitelsprung auf dem Panasonic.

### 2026-12-13 bis 2026-12-15 · v1.50.0-beta.11 und beta.12 (Issue #2) · überschneidende Untertitel auf dem Samsung BD-E5300

- **Inhalt:** Trailer des Nutzers mit seiner SRT-Datei, in der sich Untertitel oben (`{\an8}`) und unten zeitlich überschneiden. Disc vom Nutzer mit OpenBDAuth erstellt.

| Player | Version | Ergebnis | Beobachtung |
|---|---|---|---|
| Samsung BD-E5300 (Nutzer) | v1.50.0-beta.11 | ❌ | Wechselt der untere Untertitel, während oben einer stehen bleibt, fehlt der neue untere. |
| Samsung BD-E5300 (Nutzer) | v1.50.0-beta.12 | ✅ | Alle Untertitel des Trailers erscheinen, oben wie unten. |

- **Folgerung:** Der Samsung braucht bei jeder Änderung ein einziges gemeinsames Bild in einer neuen Epoche, wie es easySUP schreibt. Damit ist auch die Meldung zu v1.50.0-beta.8 (siehe 2026-12-11) behoben.
- **Offen:** Gegenprobe dieser Schreibweise auf Sony und Panasonic.

### 2026-12-11 · v1.50.0-beta.8 (Entwicklungsstand) · `3D_BETA8.iso` · 3D läuft auf dem Panasonic

- **Inhalt:** Hauptmenü mit drei Filmen aus derselben Aufnahme. 1: 3D, neues Format (PCR auf `0x1001`). 2: 3D, altes Format (PCR auf `0x1011`/`0x1012`) als Gegenprobe. 3: 2D. Start-Untertitel abwechselnd unten und oben. BD-RE mit OpenBDAuth (IMAPI2, 2x) im MATSHITA BD-MLT UJ272 S, geprüft: gleich der ISO.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Panasonic DMP-BDT111EG | nicht erfasst | ✅ Filme 1 und 3 | 3D im neuen Format und 2D laufen ohne Ruckeln. |
| Panasonic DMP-BDT111EG | nicht erfasst | ❌ Film 2 | Altes Format: ruckelt stark, wie erwartet. |

- **Folgerung:** Auch das 3D-Problem auf dem Panasonic lag am PCR und ist behoben. Offen: 3D im neuen Format auf dem Sony UBP-X700.

### 2026-12-11 · v1.50.0-beta.8 (Entwicklungsstand) · `UHD_BETA8.iso` · HDR10- und SDR-Film auf einer UHD-Disc

- **Inhalt:** Hauptmenü mit zwei Filmen in 2160p25, je 33 s, rund 57 Mbit/s, neues Format (PCR auf `0x1001`). 1: HDR10, SRT mit Positionen und gleichzeitigen Untertiteln, Start-Untertitel. 2: SDR BT.709, Start-Ton Spur 2 und Start-Untertitel Spur 2. Die Sperre der Vorprüfung gegen gemischte Dynamikbereiche wurde für den Test umgangen. BD-RE mit OpenBDAuth (IMAPI2, 2x) im MATSHITA BD-MLT UJ272 S, geprüft: gleich der ISO.
- **Brennen:** Der erste Versuch brach beim Löschen ab (IMAPI2 `0xC0AA0301` nach 3 s), die Disc blieb unverändert lesbar. Der zweite Versuch lief ohne Änderung durch. Ursache unbekannt, beim nächsten Brand nicht wieder aufgetreten.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | Läuft wie erwartet. |

- **Folgerung:** Gemischte Discs sind möglich (UHD-Plan, Phase 0.9); die Vorprüfung warnt nur noch.

### 2026-12-11 · v1.50.0-beta.8 (Entwicklungsstand) · `BETA8_TEST2.iso` · Filme laufen auf dem Panasonic

- **Anlass:** `UT_TEST_BETA8.iso` (unten) zeigte auf dem Panasonic das Menü, startete aber keinen Film. Eine 2017 mit multiAVCHD gebaute Disc spielt dort problemlos. Im Vergleich der Streams: multiAVCHD und unsere Menüs haben den PCR auf `0x1001`, wie in der Clip-Info angegeben; unsere Filme hatten ihn auf der Video-PID `0x1011`, dazu Ton-PES mit `0xBD` statt `0xFD`.
- **Inhalt:** wie `UT_TEST_BETA8.iso`, Filme 1–4 neu gemuxt (`--no-pcr-on-video-pid --new-audio-pes`), dazu Film 5 im alten Format als Gegenprobe. BD-RE mit OpenBDAuth (IMAPI2, 2x) im MATSHITA BD-MLT UJ272 S, geprüft: gleich der ISO.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Panasonic DMP-BDT111EG | nicht erfasst | ✅ Filme 1–4 | Laufen ohne Ruckeln. Untertitel-Positionen, Start-Untertitel und Start-Ton wie erwartet. |
| Panasonic DMP-BDT111EG | nicht erfasst | ❌ Film 5 | Altes Format: läuft nicht, wie erwartet. |
| Sony UBP-X700 | nicht erfasst | ✅ | Alle fünf Filme laufen, neues und altes Format. |

- **Folgerung:** Ursache des seit 2026-09-29 offenen Filmproblems gefunden und behoben. Ultra HD siehe `UHD_BETA8.iso`, 3D siehe `3D_BETA8.iso`.

### 2026-12-11 · v1.50.0-beta.8 (Entwicklungsstand) · `UT_TEST_BETA8.iso` · Untertitel-Positionen und Startspuren

- **Inhalt:** Vom Programm exportiert, Hauptmenü mit vier Filmen. 1: SRT mit allen neun Positionen (`{\an1}`–`{\an9}`), gleichzeitigen Untertiteln (oben und unten, untereinander) und drei langen Zeilen (Bild größer als 64 KB, mehrere Segmente). 2: Start-Untertitel Spur 2. 3: ohne Vorgabe. 4: Start-Ton Spur 2 und Start-Untertitel Spur 2. BD-RE mit OpenBDAuth (IMAPI2, 2x) im MATSHITA BD-MLT UJ272 S gebrannt, geprüft: gleich der ISO.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | Alle Positionen wie erwartet. Film 2 startet mit englischen Untertiteln, Film 3 ohne (wie im Player eingestellt), Film 4 mit Tonspur 2 und Untertiteln. |

- **Samsung BD-E5300 (Nutzer, Issue #2):** ✅ Start-Untertitel (2026-12-12). Eine mit v1.50.0-beta.8 neu erstellte Disc startet mit dem gewählten Untertitel, ebenso alle vier Varianten von `TEST_DISC6.iso`. Die frühere Meldung zu v1.41.0 ließ sich damit nicht bestätigen; eine Änderung am Programm war nicht nötig.
- **Samsung BD-E5300 (Nutzer, Issue #2, v1.50.0-beta.8):** ❌ SRT-Untertitel mit `{\an8}` erscheinen nicht, die ohne Angabe schon. Das gilt sowohl mit der Position „unten Mitte“ als auch mit „oben Mitte“ am Film, wo beide an derselben Stelle stehen. Vermutung: Die betroffenen Untertitel überschneiden sich zeitlich mit anderen; dort folgen Einblendungen ohne Ausblenden dazwischen aufeinander, was Sony und Panasonic zeigen (Film 1 oben). Behoben in v1.50.0-beta.12 (siehe oben, 2026-12-13 bis 2026-12-15).

### 2026-12-19 · v1.50.0 (Linux-Paket) · dieselbe BD-100 noch einmal, mit 2× gebrannt

- **Inhalt:** dieselbe ISO wie am 2026-12-11 (98,7 GB, 60 Mbit/s). ASUS BW-16D1HT (Firmware 3.10), neuer BD-R XL von Verbatim, Brennstufe 2× von Hand gewählt. Das Laufwerk hielt über die ganze Disc gleichmäßig 2,1×, rund 3 Stunden (10 736 s) plus 1 Minute Abschluss, danach geprüft: gleich der ISO, ausgeworfen.
| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| LG UP970 | nicht erfasst | ✅ | Ruckelfrei bis zum Ende. |

- **Erkenntnis:** Bei gleicher ISO, gleichem Brenner und gleichem Rohlingtyp war die Brenngeschwindigkeit der einzige Unterschied: mit 8× am Rand Ruckeln, mit 2× sauber. Die Vermutung vom 2026-12-11 (Brennqualität am äußeren Rand, nicht die Datenrate) ist damit bestätigt. 4× ist weiterhin nicht geprüft; ein weiterer Rohling dafür ist nicht geplant. Folge: „Automatisch“ brennt BD-R XL mit höchstens 2×, der Hinweis empfiehlt 2×.
- **Nebenbei bestätigt:** Die Brennstufen werden unter Linux angeboten (8×, 6×, 4×, 2×; Fix aus v1.50.0-beta.8). Nach dem Brennen meldete das System die Disc noch mit 2048 Byte; das Auswerfen und Einziehen vor dem Prüfen hat das behoben.

### 2026-12-11 · v1.50.0-beta.7 (Linux-Paket) · erste BD-100 beim Linux-Tester

- **Inhalt:** UHD-Film des Testers mit 60 Mbit/s, ISO 98,7 GB (Disc fast voll). ASUS BW-16D1HT, BD-R XL von Verbatim, rund 66 Minuten, geprüft: gleich der ISO.
- **Geschwindigkeit:** Das Laufwerk wählte selbst, 4× bis 8× je nach Radius. Das Ende der Disc (Schicht 3, ganz außen) wurde mit 8× gebrannt.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| LG UP970 | nicht erfasst | ⚠ | In den letzten rund 5 Minuten Ruckeln und Bildfehler. |
| VLC am PC, Pioneer BDR-S12U | – | ⚠ | In den letzten Minuten zwei ganz kurze Hänger. |

- **Vermutung:** Lesequalität am äußeren Rand, gebrannt mit 8×, nicht die Datenrate. Ab v1.50.0-beta.9 zwei Hinweise in der App (BD-R XL über 4×, BD-100 ab 95 % voll).
- **Offen:** eine volle BD-100 mit 4× auf dem LG. Läuft sie sauber, kann der Hinweis an der Füllanzeige wieder raus. (2026-12-19: mit 2× sauber, siehe oben.)
- **Gefunden, behoben in v1.50.0-beta.8:** Die Brennstufen fehlten weiterhin in der Auswahl (xorriso nennt sie nur für das Ausgabelaufwerk).

### 2026-12-10 · v1.50.0-beta.4 (Linux-Paket) · BD-25 und BD-50 beim Linux-Tester

- **Ergebnis:** ✅ BD-25 und BD-50 gebrannt und angesehen, laut Tester alles problemlos, auch am Rand der Disc. Player nicht genannt. BD-100 testet er als Nächstes.
- **BD-50 laut Protokoll:** ASUS BW-16D1HT (Firmware 3.00), BD-R DL von Verbatim, ISO 46,1 GB (92 % der Disc), bis 8,1×, rund 24 Minuten, danach geprüft: gleich der ISO.
- **Auswerfen:** klappt. Der Desktop hatte die Disc eingehängt, wie vermutet; sie wird jetzt vorher ausgehängt.
- **Gefunden, behoben in v1.50.0-beta.7:** Die Brennstufen wurden unter Linux nicht erkannt, deshalb 8× statt höchstens 4×; beim Brennen stand der Rohling weiter als „leer“ da.

### 2026-12-07 · v1.50.0-beta.2 (Linux-Paket) · erste UHD-Disc des Linux-Testers

- **Inhalt:** Projekt des Testers: UHD-Film mit 60 Mbit/s, drei Tonspuren, einfache Menüs. Unter Linux mit OpenBDAuth (xorriso) auf eine BD-25 gebrannt und geprüft: gleich der ISO. Brenner und Fernseher nicht erfasst.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| LG UP970 | nicht erfasst | ✅ | Laut Tester ging alles: Film, Tonspuren, Menüs. |

- **Problem beim Brennen:** Nach der erfolgreichen Prüfung wurde die Disc nicht ausgeworfen, im Protokoll stand nichts vom Auswerfen, und der Brenner fehlte in der Auswahl, bis das Programm neu gestartet wurde. Vermutete Ursache: Der Desktop hat die Disc eingehängt. Behoben in v1.50.0-beta.3 (aushängen vor dem Auswerfen, Laufwerk aus `/sys/block`, Auswerfen im Protokoll); bestätigt mit v1.50.0-beta.4 (siehe 2026-12-10).

### 2026-12-06/07 · v1.40.1 + Test-Discs 4 und 5 (Issue #2) · `TEST_DISC4.iso`, `TEST_DISC5.iso` · Menü-Buttons auf dem Samsung BD-E5300

- **Anlass:** Auf dem Samsung zeigte auch `IG_VARIANTEN.iso` (als `TEST_DISC`) und die Discs 2 und 3 keine Buttons. Ein Vergleich mit zwei Discs des Nutzers, die auf dem Samsung laufen (multiAVCHD, DiscForge), ergab Unterschiede, die in allen unseren Varianten gleich waren. Alle Discs schalten ihre Varianten alle 20 s selbst weiter; gebrannt vom Nutzer (BD-RE, ImgBurn).
- **Disc 4:** Menü-PES mit `0x84` (`data_alignment_indicator`) statt `0x80`. Ohne das Bit keine Reaktion; mit ihm startet Enter den Film, gezeichnet wird aber nichts. Die Discs 1–3 hatten alle `0x80` und haben die übrigen Punkte also gar nicht geprüft.
- **Disc 5** (alle `0x84`): 1 Palette mit 255 Einträgen (Eintrag 255 weggelassen), 2 Palette mit 255 Einträgen (Eintrag 254 weggelassen, Farbe 254 auf die nächstliegende gelegt, 255 transparent), 3 Startseite wie multiAVCHD mit 256 Einträgen, 4 = 2 + 3 + ohne Animation.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Samsung BD-E5300 (Nutzer) | nicht erfasst | ✅ Varianten 1 und 2 | **Varianten 1 und 2 zeigen alle drei Buttons.** Variante 3 zeigt keine, Variante 4 zwei der drei Buttons. |

- **Folgerung:** Ursache ist die Palette mit 256 Einträgen; die Startseite wie bei multiAVCHD hilft nicht (Variante 4 eher schlechter). Übernommen in v1.40.2: PES `0x84` und Variante 2 (Eintrag 255 bleibt für den Panasonic transparent). Vom Nutzer mit v1.40.2 bestätigt (2026-12-08).

### 2026-12-06 · v1.40.1-dev (Branch `feature/uhd`) · `UHD_PHASE5_TEST.iso` · Menü und Untertitel über HDR10 aus dem Programm (UHD-Plan, Phase 5)

- **Inhalt:** Wie `UHD_PHASE4_TEST.iso`, vom Programm mit den Vorgaben exportiert: Menü-Hintergrund (Standbild aus `4K SDR.mov`) über die 3D-LUT nach HDR10 mit Weiß bei 300 cd/m², Buttons mit Weiß bei 300 cd/m², SRT-Untertitel des HDR-Films mit Weiß bei 203 cd/m². BD-RE (25 GB) mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55C27LA | ✅ Menü | Menü läuft in HDR und „sieht super aus“; Helligkeit der Buttons gut. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Wechsel | Der Fernseher bleibt zwischen Menü und Film in HDR (kein Umschalten mehr). |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Untertitel | Untertitel in der gewünschten Helligkeit (203 cd/m²). |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Navigation | Kapitel funktionieren, „Extra“ startet den zweiten Film. |

- **Folgerung:** Phase 5 auf Hardware belegt.

### 2026-12-06 · v1.40.1-dev (Branch `feature/uhd`) · `UHD_PHASE4_TEST.iso` · erste UHD-Disc mit Menü aus dem Programm (UHD-Plan, Phase 4)

- **Inhalt:** Vom Programm exportiert, ohne Nacharbeit (Disc-Struktur Version 3 aus den eigenen Schreibern). HDR-Film (HEVC 2160p25 HDR10, 33 s) mit 3 Kapiteln und 2 SRT-Untertiteln (deu, eng; Palette wie bisher), zweiter Titel „Extra“ (derselbe Clip), Hauptmenü mit Kapitel- und Untertitelmenü (Vorlagen, Text-Buttons), Hintergrund ein Standbild aus `4K SDR.mov` als HEVC 2160p25 SDR BT.709 (x265 `--uhd-bd`, tsMuxeR `--blu-ray-v3`). BD-RE (25 GB) mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55C27LA | ✅ Menü | Menü startet. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Film | „Film starten“ startet den Film, der Fernseher schaltet von selbst auf HDR. Nach dem Filmende und mit der Menütaste zurück ins Menü. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Kapitel | Kapitelsprünge funktionieren. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Untertitel | Untertitel über das Menü wählbar und abschaltbar; noch zu hell (Palette wie bisher, Phase 5). |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Extra | „Extra“ startet Titel 2 (Anzeige des Players: Hauptfilm Titel 1, Extra Titel 2; derselbe Clip, deshalb über die Anzeige geprüft). |

- **Folgerung:** Phase 4 auf Hardware belegt, auch mehrere Filme auf einer UHD-Disc.

### 2026-12-06 · v1.40.1-dev (Branch `feature/uhd`) · `UHD_PALETTE_TEST.iso`, `UHD_PALETTE_TEST2.iso` · Gegenprobe Weißwert der Grafik über HDR (UHD-Plan, Phase 0.7 / 5)

- **Inhalt:** Wie `UHD_HDR_GRAPHICS.iso` gebaut (Version 3 von Hand, Plan Anhang A). Film: `4K HDR.mov` dreimal hintereinander (33 s, HEVC 2160p25 HDR10), vier PG-Spuren: A wie heute, B 100, C 203, D 300 cd/m². Menü-Hintergrund: Standbild aus dem Film (HDR10). Palette von IG und PG umgerechnet: RGB mit Gamma 2,4 linear, × Weißwert, BT.709 → BT.2020, PQ, YCbCr BT.2020nc begrenzt (Weiß 100 / 203 / 300 cd/m² → Y = 127 / 143 / 152). Disc 1: vier Menüs (203 / 100 / 300 / wie heute) mit Wechsel-Buttons. Disc 2: ein Menü in 300 cd/m² mit Untertitel-Buttons A–D und Aus, Untertitel alle 2 s neu. BD-RE (25 GB) mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55C27LA | ✅ Menü | Disc 1: Weiß der Buttons in **300 cd/m²** wirkt am besten. |
| Sony UBP-X700 | LG OLED55C27LA | ❌ Untertitel (Disc 1) | Keine Untertitel zu sehen. Je Spur gab es nur einen Untertitel von 0,5 bis 33 s; vermutete Ursache: wird PG erst während des Untertitels eingeschaltet, zeigt der Player bis zum nächsten nichts. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Untertitel (Disc 2) | Untertitel sichtbar. **203 und 300 cd/m²** sehen am besten aus. |

- **Folgerung:** Weißwert für Buttons über HDR: 300 cd/m². Untertitel: Vorgabe 203 cd/m², einstellbar (Plan Phase 5). Die Umrechnung oben ist damit auf Hardware belegt.

### 2026-11-28 · v1.40.1-dev (Branch `feature/uhd`) · `UHD_HDR_GRAPHICS.iso` · Grafik und Untertitel über HDR (UHD-Plan, Phase 0.7 b und c)

- **Inhalt:** Wie `UHD_MENU_TEST.iso` gebaut (Version 3 von Hand, Plan Anhang A), zwei Menüs mit HEVC-2160p-Hintergrund: Variante 1 **HDR10** (BT.2020, PQ, Mastering P3-D65 1000/0,0001 cd/m², MaxCLL/MaxFALL 1000/203; Playlist mit Bereich/Farbraum `0x12` und Erweiterung 3.5 aus tsMuxeR), Variante 2 dasselbe in **SDR** BT.709. Im Bild eine Treppe mit 13 Feldern 0 … 1000 cd/m² (Signalwerte im Strom nachgemessen, ±3 Codewerte), Titel in 203 cd/m², Beschriftung in 100 cd/m². Text-Buttons wie heute (Palette: weiß, gewählt gelb, BT.709-Werte). Beide Filme mit SRT-Untertiteln (PG 1920×1080, weißer Text wie heute); tsMuxeR legt PG im HDR-Film auf PID `0x12A0`, im SDR-Film auf `0x1200`. BD-RE (25 GB) mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.
- **Simulator:** liest Version 3 noch nicht (Phase 7).

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55C27LA | ✅ Menü | Variante 1 läuft als HDR, Variante 2 als SDR. Aus beiden Menüs starten HDR- und SDR-Film richtig. Wechsel zwischen HDR- und SDR-Menü: nur ein kurzer schwarzer Blitz (beim Test zuvor, SDR-Menüs mit verschiedenen Hintergründen: ca. 2 s). |
| Sony UBP-X700 | LG OLED55C27LA | ⚠ Grafik | **Das Weiß der Buttons im HDR-Menü wirkt so hell wie die beiden obersten Felder (750 / 1000 cd/m²)**, der Titel im Bild (203 cd/m²) etwa wie das Feld 100. Der Player rechnet die IG-Palette also nicht von SDR nach HDR um, sondern liest sie als PQ: Y = 235 liegt nahe am Spitzenwert. |
| Sony UBP-X700 | LG OLED55C27LA | ⚠ Untertitel | Untertitel erscheinen in beiden Filmen (auch auf PID `0x12A0`). Im HDR-Film deutlich heller als im SDR-Film, „hell, aber nicht störend“: gleiche Ursache wie bei den Buttons. |

- **Folgerung:** 0.7 ist beantwortet. Über HDR-Video gilt die Palette von IG und PG als BT.2020/PQ, der Player passt nichts an. OpenBDAuth muss sie bei HDR-Menüs und HDR-Filmen selbst umrechnen (Plan Phase 5). Die SUBS-Buttons schalten „Untertitel Nr. 1“ ein; welche Spur das ist, entscheidet der laufende Film (erwartetes Verhalten).

### 2026-11-28 · v1.40.1-dev (Branch `feature/uhd`) · `UHD_MENU_TEST.iso` · erste UHD-Disc mit HDMV-Menü (UHD-Plan, Phase 0.5 / 0.6 / 0.7a)

- **Inhalt:** Über den normalen Export gebaut (Skript `uhd_menu_test_disc.py`), danach die Dateien von OpenBDAuth von Hand auf Version 3 gebracht, wie tsMuxeR sie schreibt (Plan, Anhang A): `index.bdmv` `0300` mit Erweiterung 3.1 (`disc_type` 5, 4K, `hdr_flags` 2), `MovieObject.bdmv` `0300`, Menü-Playlists `0300` mit UO-Maske wie tsMuxeR, Video `0x24` bei HEVC und Erweiterung 3.5, IG-Clip-Infos `0300`. Am IG-Strom nichts geändert (PID `0x1400`). Zwei Filme aus dem Test zuvor (HDR10 und SDR BT.709, 2160p25, je 11 s). Drei Menüs mit je drei Text-Buttons (HDR MOVIE, SDR MOVIE, NEXT), 30 s, stummer AC-3-Ton, Hintergrund SDR BT.709 mit Graustufen-Treppe, von tsMuxeR mit `--blu-ray-v3` gemuxt: Variante 1 HEVC 2160p, Variante 2 HEVC 1080p, Variante 3 H.264 1080i25. Beide Filme enden in Variante 1. BD-RE (25 GB) mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.
- **Simulator:** liest Version 3 noch nicht (Phase 7).

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55C27LA | ✅ Menü | **In allen drei Varianten erscheinen die Buttons**, NEXT wechselt zwischen den Menüs. Aus jedem Menü starten HDR MOVIE und SDR MOVIE den richtigen Film. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ SDR ↔ HDR | Der HDR-Film schaltet den Fernseher auf HDR. Zurück im Menü und dann SDR MOVIE: Der Film läuft in SDR. Zwischen den Menüs bleibt der Fernseher ca. 2 s schwarz. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ Grafik | Die Graustufen-Treppe im SDR-Menü ist sauber von Schwarz bis Weiß abgestuft. |

- **Folgerung:**
  - **0.5:** Unser HDMV/IGS-Menü läuft auf einer UHD-Disc, mit Hintergrund in HEVC 2160p und 1080p.
  - **0.6:** H.264 (1080i) als Menü-Hintergrund geht auf dem X700 ebenfalls. tsMuxeR muxt H.264 mit `--blu-ray-v3` ohne Warnung.
  - **0.7a:** SDR-Menü → HDR-Film → SDR-Menü → SDR-Film schaltet jedes Mal richtig um.
  - Die Felder aus Anhang A reichen also aus, damit der Player die Disc mit Menü annimmt. Mit HDR- und SDR-Film auf derselben Disc ist das auch ein erster Hinweis für 0.9.

### 2026-11-28 · v1.40.1-dev (Branch `feature/uhd`) · `Untitled_Project.iso` (HDR10 und SDR) · erste Ultra HD Blu-ray (UHD-Plan, Phase 0.2)

- **Inhalt:** Eigenes Material aus DaVinci Resolve Studio, je 11,12 s (278 Bilder), ProRes 422 (`apcn`), 3840×2160, 25p, 10 Bit 4:2:2, ohne Ton. Zwei Discs ohne Menü, je über den normalen Ablauf (Vorbereiten → Export) per Skript gebaut: x265 4.3 `--uhd-bd`, „Genau“ (zwei Durchläufe), Stufe 45 Mbit/s, Spitze 72 Mbit/s (VBV), GOP 25; tsMuxeR 2.7.0 `--blu-ray-v3` schreibt die ISO direkt. hevctools-Prüfung beider Ströme ohne Befund. BD-RE (25 GB) mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.
  - **HDR10:** BT.2020, PQ, Matrix BT.2020nc (`colr` 9-16-9). Die Datei hat keine HDR-Metadaten; angegeben: Mastering Display P3-D65, 1000 / 0,0001 cd/m², MaxCLL/MaxFALL 0/0. Ø 42,8 Mbit/s.
  - **SDR BT.709:** Resolve „Rec.709 Gamma 2.4“ (`colr` 1-2-1, Übertragung nicht gekennzeichnet, `gama` 2.4), angenommen als SDR BT.709 (neue Regel, Plan Phase 2). Ausgabe mit Übertragung BT.709.
- **Simulator:** liest Version 3 noch nicht (Phase 7).

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55C27LA | ✅ HDR10 | **Die unverschlüsselte, selbst gebrannte UHD-Disc läuft.** 2160p 25 ruckelfrei, Wiedergabe in HDR. Info-Anzeige des Players: 35 bis 58 Mbit/s. |
| Sony UBP-X700 | LG OLED55C27LA | ✅ SDR | **Läuft ohne Probleme** (dieselbe BD-RE, überschrieben). Damit ist auch die Annahme „Rec.709 Gamma 2.4 = SDR BT.709“ auf Hardware bestätigt. |

- **Folgerung:** Die Kernfrage aus Phase 0.2 ist für HDR10 und SDR BT.709 beantwortet: Der X700 spielt eine unverschlüsselte UHD-Disc auf BD-RE 25 ab. Offen aus 0.2: SDR BT.2020. Bis 58 Mbit/s liest er vom gebrannten Rohling ohne Ruckeln; die Grenze nach oben klärt Phase 0.10.

### 2026-11-28 · v1.40.1 + `tools/ig_test_disc.py` (Branch `test/ig-varianten`) · `IG_VARIANTEN.iso` · Menü-Varianten für den Samsung BD-E5300

- **Inhalt:** Über den normalen Export gebaut: sechs Menügruppen zu je zwei Seiten (also mit unsichtbarer Startseite 0), Text-Buttons, kurzer Testfilm. Danach die Menü-Clips der Varianten 2–6 umgebaut, jede in genau einem Punkt (Plan `docs/plaene/ig-timing.md`): 1 wie heute, 2 Startseite mit `default_activated_button`, 3 Startseite mit `SetButtonPage` mit festen Werten, 4 Zeitstempel nach dem Decodermodell, 5 Transport wie multiAVCHD (PCR-PID, SIT, Copy-Control), 6 = 2 + 4 + 5. Selbstprüfung: Der Writer des Skripts erzeugt ohne Änderung denselben Clip wie OpenBDAuth (bytegleich). Die Disc schaltet die Varianten alle 20 s selbst weiter. BD-RE mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.
- **Simulator:** 0 Fehler, 0 Warnungen, 6 Hinweise (Menü-Schleife, das Weiterschalten kennt er nicht).

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | **Alle sechs Varianten zeigen ihre Buttons.** Die Änderungen schaden auf dem Sony also nicht. |
| Panasonic DMP-BDT111EG | nicht erfasst | ✅ Menü | **Alle sechs Varianten zeigen ihre Buttons.** Der Testfilm (5 s, 1080p 23,976) über MOVIE erscheint nicht: Es lädt kurz, dann ist wieder das Menü da bzw. es bleibt beim Menü. Vermutlich das bekannte Filmproblem dieses Players (`v1.17.7`: ruckelt) oder der Film ist für die Ladezeit zu kurz; für den Menü-Test ohne Bedeutung. |

- **Folgerung:** Keine der Varianten schadet auf Sony und Panasonic; jede kann, wenn sie auf dem Samsung hilft, übernommen werden.
- **Für den Nutzer:** dieselbe Disc mit neutralen Texten (nur „Variant N“, Disc-Name `TEST_DISC`), da die ISO öffentlich verschickt wird. Die Menü-Clips sind unverändert.

### 2026-11-28 · v1.40.1-dev · `SUBTEST_1_40_1.iso` · SRT-Untertitel in der Größe des Films

- **Inhalt:** Per Skript über den normalen Export gebaut (Adapter, tsMuxeR, eigener SRT-Wandler). Hauptmenü mit 5 Filmen zu je 12 s (x264-Testbild, AC3-Ton, je eine SRT mit einer ein- und einer zweizeiligen Einblendung): 1080p 23,976 (Referenz), 720p 59,94, 1440×1080 23,976 (SAR 4:3), 576i 25 4:3 (SAR 16:15), 576i 25 16:9 (SAR 64:45). Untertitel-Flächen im Clip: 1920×1080, 1280×720, 1920×1080, 720×576, 720×576 (bis v1.40.0 überall 1920×1080). BD-RE mit OpenBDAuth (IMAPI2, 2x), geprüft: gleich der ISO.
- **Simulator:** 0 Fehler, 0 Warnungen, 0 Hinweise.

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ Untertitel | **In allen fünf Filmen passen die Untertitel** (Lage, Größe, bei SD 16:9 und 1440×1080 nicht breitgezogen). Bei den beiden SD-Filmen **ruckelt das Bild**. |

- **Ruckeln bei SD:** vermutlich das Testmaterial, nicht die Disc. Die Clips sind als 576i 25 richtig gekennzeichnet (MPLS und CLPI `0x23`), aber x264 hat trotz `tff=1` *bottom field first* kodiert (ffmpeg übergeht die Option bei progressiven Testbildern; SEI `interlaced=bff`), während der Stream an anderer Stelle *top field first* meldet. Möglich ist auch die Ausgabe mit 60 Hz bei 25-fps-Material. **Offen:** SD-Gegenprobe mit sauber kodiertem 576i (Halbbildreihenfolge eindeutig) bzw. mit 50-Hz-Ausgabe.

### 2026-11-28 · v1.36.0 (Disc eines Nutzers) · `BDTESTMENU1.iso` · Gegenprobe zur Meldung „Menü ohne Buttons“ (Samsung BD-E5300)

- **Anlass:** Meldung eines Nutzers: Auf dem **Samsung BD-E5300/ZD** (BD-RE, unter Windows 10 gebrannt) ist im Menü nur der Hintergrund zu sehen, keine Buttons, kein Weiterkommen. In Leawo Player (PC) läuft alles.
- **Inhalt:** sein exportierter BDMV-Ordner (v1.36.0), ohne den Hauptfilm (`00000.m2ts` nicht mitgeschickt). Hauptmenü (3 Buttons), Untertitelmenü (5), Bonusmenü (3) als eine Menü-Playlist mit unsichtbarer Startseite 0, dazu 2 Trailer. Daraus mit der UDF-Engine eine ISO gebaut (132 MB), BD-RE mit OpenBDAuth (IMAPI2, 2x) gebrannt, geprüft: gleich der ISO.
- **Simulator:** 0 Fehler, 4 Warnungen (im Menü gewählter Untertitel 2 oder 3 gilt auch für die Trailer, die nur einen haben).

| Player | Fernseher | Ergebnis | Beobachtung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ⚠ | **Menü läuft**, Bonusmenü öffnet, beide Trailer spielen. **Trailer 2 läuft doppelt so schnell:** 720p mit 29,97 fps wurde als 59,94 fps gemuxt (ffprobe meldet bei rohem H.264 die doppelte Rate, behoben in v1.40.0). Trailer 1 sieht gut aus (23,976 fps als 24 gemuxt, 0,1 % zu schnell, nicht sichtbar). Hauptfilm nicht testbar. |

- **Folgerung:** Die Disc-Daten des Nutzers sind in Ordnung; das Menüproblem hängt am Samsung oder an seinem Brennweg (exportiert als Ordner, gebrannt unbekannt). **Offen:** Rückfragen an den Nutzer (Brennweg, OK-Taste auf dem leeren Menü, Firmware); danach gegebenenfalls Test-ISOs nach `docs/plaene/ig-timing.md`.

### 2026-11-22 · v1.34.0-dev · Testdatei 2 GiB · neuer Schreibweg (MMC über `IDiscRecorder2Ex`) auf BD-RE

- **Zweck:** den neuen Weg für leere BD-R (`modules/burn/mmc.py`) am echten Laufwerk prüfen, ohne einen BD-R zu verbrauchen. Geschrieben mit `BdrWriter` aus einem Testskript; bei BD-RE nur `SYNCHRONIZE CACHE`, kein Abschließen (das prüft erst der BD-R-Test).
- **Laufwerk:** HL-DT-ST BP40NS20 (ML01) über USB, Windows 11, BD-RE (Profil 0x43, formatiert, Stufe 2x). `IDiscRecorder2Ex` aus der eigenen Vtable-Nachbildung (ohne `comtypes.gen`), exklusiver Zugriff über IMAPI2, größte Übertragung 64 KiB, Ausrichtung 0.
- **Inhalt:** 1 048 576 Sektoren (2 GiB), jeder Sektor mit seiner LBA gestempelt.
- **Schreiben:** `SET STREAMING` 8 990 kB/s angenommen; 4:12 min, durchgehend **2,0x** (4 413 Sektoren/s, nur die ersten 10 % 1,3x beim Anlaufen); kein „Long write in progress“, keine behobenen Fehler.
- **Rücklesen** roh über dieselbe Leitung (`READ(10)`, 32 Sektoren je Befehl): **identisch**.
- **Vorher festgestellt:** IMAPI2 meldet SCSI-Fehler nicht als Ausnahme, nur im Sense-Puffer (TEST UNIT READY ohne Disc: „ok“, Sense 2/3A/01).
- **Abschließen** an der IMAPI2-Fehlbrand-Disc vom 22.11. geprüft (ohnehin unbrauchbar, Sitzung offen): `BdrWriter._finish` mit exklusivem Zugriff. Vorher Profil 0x41, Disc-Status 1 (unvollständig), nächste Adresse 8 511 488. `SYNCHRONIZE CACHE` < 1 s, `CLOSE TRACK` 1 in 14 s, Abschließen (Funktion 6) in 10 s angenommen – zusammen 24 s (ImgBurn: 21 s). Danach **Profil 0x40, Disc-Status 2 (abgeschlossen)**, 0 Sektoren frei.
- **Offen:** Brand einer leeren BD-R über die Oberfläche (freier Platz 12 219 392 in der Anzeige, Reservebereich danach 0, Player-Test) – beim nächsten echten Brand.

### 2026-11-22 · v1.33.0 · `Untitled_Project.iso` · zweiter Fehlbrand auf BD-R unter Windows (4x)

- **Inhalt:** dieselbe ISO wie am 2026-11-21 (8 794 688 Sektoren), gelesen von einer USB-Festplatte (ICY BOX, exFAT).
- **Laufwerk:** HL-DT-ST BP40NS20 (Firmware ML01) über USB, Windows 11, Medium: **neue BD-R 25 GB von MediaRange** (Disc ID `CMCMAG-BA5-000`, gefertigt von CMC Magnetics), dieselbe Sorte wie am 21.11. (leer, 11 826 176 freie Sektoren, Stufen 2x/4x/6x). Geschwindigkeit „Automatisch“ = 4x; `SetWriteSpeed(8780)`, `CurrentWriteSpeed` 8780 (4x).
- **Brennen:** Das Laufwerk erreichte 4x nie. Gemessen je 10 %: 1,0x · 1,1x · 1,2x · 1,3x · 1,4x · 1,4x · 1,5x · 1,4x · 1,1x, danach bis zum Abbruch nur noch 0,7x. Nach 55:06 `CurrentAction 5` (Abschließen), eine Sekunde später derselbe Fehler wie am 21.11.: „Fehler beim Schreiben. Das Laufwerk hat Fehlerinformationen zurückgegeben. Der Fehler ist nicht behebbar.“ IMAPI2 ließ `scode` leer, die Meldung zeigte wieder `0x80020009`. Über die Meldungstabelle von `imapi2.dll` gehört der Text zu **`0xC0AA0301`** (E_IMAPI_UNEXPECTED_RESPONSE_FROM_DEVICE). Ein Pufferproblem wäre `0xC0AA0300`.
- **Disc danach:** lesbar bis **LBA 8 511 487 (96,78 %)**. IMAPI2 meldete zuletzt LBA 8 511 871; die 384 Sektoren dazwischen entsprechen etwa dem Puffer des Laufwerks. Das Schreiben endete also dort; es fehlen 283 200 Sektoren (≈ 550 MB). Status „non-empty session“, die BD-R ist unbrauchbar. Windows meldete beim Lesen des Endes BLANK CHECK (cdrom 51, Sense Key 8, LBA 8 794 249).
- **Ausgeschlossen:** Die USB-Platte mit der ISO meldete keine Fehler. 20× „Fehlerhafter Block“ (disk 7) um 11:45 stammen von einem USB-Gerät, das zu der Zeit angesteckt wurde (VID 2CA3, Linux-Gadget); die Schreibrate blieb davor und danach gleich.
- **v1.33.1:** echter Fehlercode über die Meldungstabelle, Hinweis passend zur benutzten Stufe, Ereigniszahl in der Fehlerzeile.
- **Gegenprobe mit ImgBurn (gleich danach):** dieselbe ISO, dasselbe Laufwerk, eine neue BD-R derselben Sorte (`CMCMAG-BA5-000`), 4x. **Erfolgreich** in 22:29 min (Schreiben 21:44), Schnitt **3,1x**, zum Ende hin 4,0x, ohne Write Retries. Zum Vergleich: An derselben Stelle (~3,9 Mio. Sektoren) war ImgBurn nach 12 min, OpenBDAuth nach ≈ 26 min. Aus dem ImgBurn-Log:
  - `Destination Media Sectors: 12.219.392`; IMAPI2 meldete für dieselbe leere BD-R nur 11 826 176. Die Differenz von 393 216 Sektoren (768 MB) ist genau der übliche Reservebereich einer BD-R mit Defektverwaltung.
  - `Hardware Defect Management Active: No`, `BD-R Verify Not Required: Yes`, `Write Type: DAO`, `OPC: No`, Laufwerk laut ImgBurn an USB 2.0.
  - **Disc danach** (über IMAPI2 `IDiscRecorder2Ex`, ohne Admin-Rechte gelesen): kein Reservebereich (`READ DISC STRUCTURE` 0Ah: frei 0, angelegt 0), Spur über die ganzen 12 219 392 Sektoren, Disc abgeschlossen, letzte LBA 8 794 687. Mit `modules/burn/verify.py` gegen die ISO verglichen: **Byte für Byte gleich**, ohne Lesefehler, 17:08 min.
- **Folgerung:** Die Rohlinge sind brauchbar; das Problem liegt am Weg über IMAPI2. Alles spricht dafür, dass IMAPI2 die BD-R **mit Defektverwaltung** beschreibt: Reservebereich (daher 11 826 176 Sektoren), und das Laufwerk prüft jeden geschriebenen Block nach. Das erklärt die halbe bis Drittel-Geschwindigkeit (1,0–1,5x statt 3–4x). Dass es bei beiden Bränden kurz vor dem Ende abbrach, passt dazu, ist aber noch nicht bewiesen (Vermutung: Bei den CMC-Rohlingen lagert die Prüfung nach außen hin immer mehr Blöcke aus, bis das Laufwerk aufgibt). Die ImgBurn-Disc ist trotz fehlender Nachprüfung fehlerfrei lesbar; Test auf einem Player steht aus.
- **Beleg an der Fehlbrand-Disc von heute** (gleiche Abfragen wie bei der ImgBurn-Disc): Profil 0x41 (BD-R SRM, offen), Spurgröße **11 826 176**, Reservebereich **196 608 Blöcke angelegt, davon 181 920 frei – 14 688 Blöcke (≈ 29 MB) hat das Laufwerk beim Nachprüfen ausgelagert**. Nächste beschreibbare Adresse 8 511 488 = genau das Ende des lesbaren Bereichs; Disc-Status „Sitzung unvollständig“. Damit belegt: **IMAPI2 formatiert die BD-R mit Defektverwaltung**, das Laufwerk prüft jeden Block nach und lagert aus. Der Reservebereich war beim Abbruch nicht voll; das Laufwerk meldete beim Prüfen/Auslagern einen nicht behebbaren Fehler.
- **Folgerung für OpenBDAuth:** Unter Windows BD-R ohne Defektverwaltung brennen (wie ImgBurn: unformatiert, „Verify Not Required“), Kontrolle danach über den eigenen Vergleich. IMAPI2 bietet dafür beim Brennen keine Einstellung; Rohbefehle über `IDiscRecorder2Ex` funktionieren ohne Admin-Rechte. **Offen:** umsetzen (geplant für v1.34.0).

### 2026-11-21 · v1.32.0 · `Untitled_Project.iso` · Fehlbrand auf BD-R unter Windows (6x)

- **Inhalt:** ISO mit 18 011 521 024 Bytes (8 794 688 Sektoren).
- **Laufwerk:** HL-DT-ST BP40NS20 (Firmware ML01) über USB, Windows 11, Medium: **BD-R 25 GB von MediaRange** (Disc ID `CMCMAG-BA5-000`, CMC Magnetics; leer, 11 826 176 freie Sektoren, Stufen 2x/4x/6x). Geschwindigkeit „Automatisch“ – IMAPI2 brannte mit der Höchststufe (≈ 13 050 Sektoren/s = 6x).
- **Brennen:** Fortschritt bis 90 % gemeldet, dann `CurrentAction 5` (Abschließen) und Abbruch: „Fehler beim Schreiben. Das Laufwerk hat Fehlerinformationen zurückgegeben. Der Fehler ist nicht behebbar. (0x80020009)“. Dauer rund 40 Minuten; IMAPI2s Restzeit stand ab 30 % auf „0 s“.
- **Disc danach:** lesbar bis LBA 8 674 911 (98,6 %), die letzten 119 776 Sektoren (≈ 234 MB) unbeschrieben. IMAPI2-Status nur „non-empty session“ (weder abgeschlossen noch erweiterbar). Windows hängt das UDF trotzdem ein; beim Lesen des Endes meldet das Laufwerk BLANK CHECK (Ereignis cdrom 51, Sense Key 8). Die BD-R ist unbrauchbar.
- **Folgerung (v1.33.0):** „Automatisch“ höchstens 4x, echter Fehlercode, Hinweis nach Schreibfehlern, Zeit/Rate und Disc-Zustand im Protokoll. Gegenprobe mit 4x auf einer neuen BD-R: am 2026-11-22, ebenfalls abgebrochen (siehe oben).

### 2026-11-11 · v1.32.0-dev · Projekt „D4A“ · `D4A.iso` · erster Brand unter Windows (IMAPI2)

- **Inhalt:** dieselbe ISO wie beim Brand unter macOS (7 923 499 008 Bytes, 3 868 896 Sektoren).
- **Laufwerk:** HL-DT-ST BP40NS20 über USB, Windows 11 (Build 26200), Medium: dieselbe BD-RE. IMAPI2 meldet Typ 19 (BD-RE), Status „nur überschreiben“, 11 826 176 freie Sektoren, eine Geschwindigkeit (4390 Sektoren/s = 2x).
- **Vorher, nur lesend:** Die BD-RE vom macOS-Brand über `\\.\I:` (ohne Admin-Rechte) zurückgelesen: bis auf die letzten 288 Sektoren gleich. Grund: Über den Laufwerksbuchstaben endet das Lesen am Ende des UDF-Volumes (3 868 608 Sektoren). Mit `FSCTL_ALLOW_EXTENDED_DASD_IO` sind auch diese Sektoren lesbar und **identisch** – das Prüfen nutzt das seitdem.
- **Löschen:** `MsftDiscFormat2Erase` (schnell) in 11 s; danach meldet IMAPI2 die BD-RE als leer, Sektor 16 enthält nur Nullen.
- **Brennen:** `MsftDiscFormat2Data.Write` mit der ISO als `IStream`, `ForceMediaToBeClosed`, 894 s bei 9,1 MB/s (2x), ohne Fehler. Die Fortschrittsereignisse kamen dabei nicht an (Empfänger danach umgebaut, noch nicht bestätigt).
- **Prüfen:** brach nach 45 % mit „[Errno 22] Invalid argument“ ab; dieselben Sektoren ließen sich danach fehlerfrei lesen. Zusammen mit einem zweiten Lauf (45–100 %) ist die ganze Disc **Byte für Byte die ISO**. Seitdem liest das Prüfen nach einem Lesefehler bis zu dreimal erneut. Während des Prüfens öffnete Windows die Disc per Autoplay in VLC; beide lasen gleichzeitig, das Prüfen wurde langsamer.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| VLC 3.0.24 (Windows) | – | ⚠ | Mit Videoausgabe **Direct3D9** (war eingestellt) bleibt nach „Kapitel“ die Grafik des Hauptmenüs stehen, nach einem Kapitel laufen Film und Untertitel unter der Menügrafik – bei jeder ISO (auch v1.29.0 und Mac-Export). Mit **Direct3D11** läuft das Menü richtig; mit OpenGL ignoriert VLC das Menü. „Nächstes Kapitel“ in VLC springt ins Menü – in Kodi richtig, auf den Playern ging der Kapitelsprung immer; also VLC. Simulator: 0 Fehler (wie v1.17.7). |
| Kodi (Windows) | – | ✅ | Menüs, Wechsel ins Kapitelmenü und Film laufen richtig (Blu-ray-Menü-Modus, libbluray wie VLC). „Nächstes Kapitel“ springt richtig; die Zeitleiste zeigt dabei kurz den Filmanfang bzw. „-2:32“, dann die richtige Stelle – vermutlich nur Anzeige; auf dem Sony UBP-X700 nicht aufgetreten, also Kodi. |
| Sony UBP-X700 | nicht erfasst | ✅ | Diese unter Windows gebrannte Disc (bitgleich zum macOS-Export), getestet mit v1.32.0: Menüs laufen; „Nächstes Kapitel“ per Taste im Film springt richtig zum nächsten Kapitel, ohne auffällige Zeitanzeige oder Sprünge. Bestätigt: Das Springen ins Menü in VLC und die kurze falsche Zeit in Kodi sind Fehler der Software-Player, nicht der Disc. |

### 2026-11-11 · v1.30.0 · Projekt „D4A“ · `D4A.iso` · erster Brand aus OpenBDAuth (macOS)

- **Inhalt:** wie beim Test mit v1.17.7 (Hauptfilm mit 6 Tonspuren und 5 Untertiteln, Trailer, Making-of, 7 Menüs), mit v1.30.0 unter macOS als ISO exportiert (7,92 GB).
- **Brennen:** im neuen Arbeitsbereich Brennen auf eine **BD-RE mit Daten** (HL-DT-ST BP40NS20 über USB, macOS 26.2, App aus dem GitHub-Build). Die Disc wurde gelöscht und gebrannt (`hdiutil burn -erase … -forceclose -noaddpmap -nosynthesize -nooptimizeimage -noskipfinalfree`).
- **1:1-Kontrolle:** Die Disc roh gelesen (`/dev/rdisk4`, ohne root) und mit der ISO verglichen: **identisch**, 7 923 499 008 Bytes (3 868 896 Sektoren), 544 s bei 12–15 MB/s.
- **Simulator auf der gebrannten Disc:** wie bei v1.17.7: 0 Fehler, 10 Warnungen, 2 Hinweise. Die Warnungen („Tonspur 2–6 gewählt, der Film hat nur 1“ bei Trailer und Making-of) sind eine Übermeldung des Simulators: Trailer und Making-of setzen die Tonwahl nicht (MovieObject 3 und 4 ohne `SetStream`, ohne `GPR5`); das Register der aktuellen Tonspur steht nach dem Hauptfilm nur noch auf der alten Nummer, und ein Player wählt beim Start eine gültige Spur. Die gemerkte Wahl bleibt für den Hauptfilm erhalten. Offen: den Simulator so ändern, dass er ungültige Spurnummern beim Filmstart wie ein Player behandelt.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| VLC (macOS) | – | ✅ | Gebrannte Disc läuft. Kein Hardware-Player verfügbar; Test auf einem Player steht aus. |

### 2026-10-21 · v1.18.1 · Projekt „D4A“

- **Inhalt:** wie bei v1.18.0; neu: Start → Trailer → Hauptmenü (Film vor dem Menü per `JumpTitle` in First Play).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony BDP-S4200 | nicht erfasst | ✅ | Disc eingelegt: Trailer startet, danach erscheint das Hauptmenü. Top Menu während des Trailers: sofort im Hauptmenü. Film → Film (Hauptfilm → Making-of) nicht getestet. |

### 2026-10-21 · v1.18.0 · Projekt „D4A“

- **Inhalt:** wie beim Test mit v1.17.7; neu: Filmende in einem anderen Menü als dem Hauptmenü (Trailer → Extras-Menü).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony BDP-S4200 | nicht erfasst | ✅ | Trailer angesehen, danach erscheint das Extras-Menü statt des Hauptmenüs. Nachgetragen am 2026-10-21: Danach ist „TRAILER“ ausgewählt (zweiter Button im Menü, nicht der Standard-Button) – der Button, der den Film startet, wird nach dem Film gewählt. Tonspur nach einem Filmende im Extras-Menü nicht gemeldet. |

### 2026-10-20 · v1.17.7 · Projekt „D4A“ · `D4A.iso`

- **Inhalt:** Erstes großes Projekt: Hauptfilm (18 min, 6 Tonspuren, 5 Untertitel, 15 Kapitel), Trailer und Making-of als eigene Titel, 7 Menüs (17 Clips). Mit v1.17.6 exportiert.
- **Vorher (v1.17.6):** In VLC wechselten die Menüs nicht, der Sony BDP-S4200 hing beim Einlegen. Ursache: Der UDF-Metadatenbereich war fest 96 Sektoren groß, die Disc brauchte 109. Die Einträge von 13 Clips (alle Untermenü-Hintergründe und alle IG-Ströme) lagen dahinter, waren für Player 0 Byte groß und überschrieben die Unique-ID-Tabelle. Behoben in v1.17.7.
- **Neue ISO:** Die 77 Dateien wurden aus der alten ISO gelesen und mit dem v1.17.7-Schreiber neu verpackt (kein neuer Export); unter Windows eingehängt alle Byte für Byte gleich.
- **Simulator:** 0 Fehler; 10 Warnungen (im Menü gewählte Tonspur 2–6 gilt auch für Trailer und Making-of, die nur eine haben); 2 Hinweise (Test 13, Durchlauf nach 50 000 Zuständen abgebrochen).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony BDP-S4200 | nicht erfasst | ✅ | Film läuft, Menüs wechseln, Ton- und Untertitelwahl im Menü wirken, Kapitel starten. Trailer und Making-of nicht gemeldet. |
| Panasonic DMP-BDT111EG | nicht erfasst | ⚠ | Nachgetragen am 2026-10-21. Menüs laufen, Kapitel wählbar. Film ruckelt – bekannt seit der Eingrenzung vom 2026-09-29 (liegt an den Film-Clips, nicht an Menü oder Disc-Aufbau). Ton-/Untertitelwahl, Trailer und Making-of nicht gemeldet. |

### 2026-10-14 · v1.13.1 · Test-Disc A · `1_13_1_TEST_A.iso`

- **Inhalt:** wie `1_13_0_TEST_A.iso`; die Menü-Schleife merkt sich jetzt Seite und ausgewählten Button.
- **Simulator:** 0 Fehler, 0 Warnungen, 1 Hinweis (Test 13, bekannt).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | Hauptmenü: Auswahl auf „KAPITEL“, nach Ablauf der Schleife (30 s) bleibt „KAPITEL“ ausgewählt. Kapitelmenü (eigener Hintergrund, Schleife 20 s): nach 20 s und nach 40 s bleiben Seite und ausgewählter Button. **Offener Punkt 11.2.4 vollständig behoben** (Seite und Button). |

### 2026-10-14 · v1.13.0 · Test-Disc A · `1_13_0_TEST_A.iso`

- **Inhalt:** Per Skript aus den Medien von Disc A gebaut (2D test, 25p, 3 Kapitel, Ton EN/DE, UT EN/DE). Bild 1: Hauptmenü (Form-Buttons Dreieck) und Sprachmenü (Kreise) in einer Menügruppe; Bild 2: Kapitelmenü mit zwei Seiten als zweite Menü-Playlist. Checkliste `TESTCHECKLISTE_1_13_0.md`.
- **Simulator:** 0 Fehler, 0 Warnungen, 1 Hinweis (Test 13, bekannt).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | Disc läuft. Ton und Untertitel im Menü wählbar und beim Start wirksam. **Beide Menüs mit unterschiedlichen Hintergründen laufen** – der Sprung zwischen zwei Menü-Playlists über Register und Startseite trägt. Nachtest Punkt 3: Die Seite bleibt nach Ablauf der Schleife stehen (Kapitelmenü bleibt Kapitelmenü, 60 s geprüft; 11.2.4 behoben), aber die Auswahl springt nach jeder Schleife (30 s Hauptmenü, 20 s Kapitelmenü) auf den ersten Button – behoben in v1.13.1. Top Menu im Menü (Punkt 5) nicht gemeldet. Disc B (Menüs ohne `resume_intention`, 11.2.5) nicht getestet. |

### 2026-10-13 · 1.11.0-dev (Branch `feature/button-shapes`) · Sony BDP-S4200

- **Inhalt:** Testprojekt mit einem Film mit mehreren Ton- und Untertitelspuren; Hauptmenü mit einem neuen Form-Button (Linie, Stufe 1). Disc-Titel im Player eingeschaltet.
- **Sony BDP-S4200:** ✅ Form-Button (Linie) funktioniert. ✅ Disc-Titel wird angezeigt (Funktion aus v1.10.1).
- **Nicht getestet:** Kreis und Dreiecke, mehrere Form-Buttons, gemischte Text- und Form-Menüs, andere Player.

### 2026-09-29 · v1.9.7 · Disc A (2D) · `1_9_7_DISC_A.iso`

- **Inhalt:** Im Studio mit neuem Projekt gebaut (`1_9_7_DISC_A.bdproj`, Teil 1 von `TESTCHECKLISTE_1_9_7.md`): 2D-Film 54 s, 3 Kapitel, 2 Tonspuren (EN, DE; AC3), 2 Untertitel. Hauptmenü mit Kapitelmenü und kombiniertem Ton-/Untertitelmenü (eine Menü-Playlist, 3 Seiten).
- **Simulator:** 0 Fehler, 0 Warnungen, 3 Hinweise (2D- und 3D-Fernseher).
- **Medium:** BD-RE.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony PlayStation 3 | nicht erfasst | ⚠ | **Erster erfolgreicher Lauf auf der PS3** (frühere Versionen liefen dort nicht; nicht protokolliert). Ausführlich durchgeklickt: Menüs und Seitenwechsel, alle Untertitel ein und aus, Kapitelstarts – alles wie erwartet. **Kein Ton.** Ursache offen: möglicherweise Fernseher bzw. Tonausgabe der PS3 (HDMI-Einstellungen), nicht zwingend die Disc. Tonwahl im Menü deshalb nicht prüfbar. |
| Sony UBP-X700 | nicht erfasst | ✅ | Kurztest: Disc startet, Menü und Film laufen. Nicht mehr alles einzeln durchprobiert (lief schon mit v1.8.6 vollständig). |
| Sony BDP-S4200 | nicht erfasst | ✅ | Kurztest wie beim UBP-X700; erster Test dieses Players mit Menüs aus dem Studio. |

**Folgerung:** Dass die PS3 jetzt läuft, geht vermutlich auf v1.8.8 zurück (Spurtabelle der Playlists mit festen Eintragsgrößen wie tsMuxeR, Palette-Eintrag 255 transparent) – dieselben Korrekturen, die den Panasonic zum Laufen brachten. Die in v1.8.8 offene Gegenprobe auf dem Sony UBP-X700 ist damit erledigt. **Offen:** Ton auf der PS3 mit anderem Fernseher bzw. geprüfter Tonausgabe gegentesten (zum Vergleich eine andere Blu-ray mit AC3-Ton auf derselben PS3). *Zurückgestellt am 2026-10-12: zurzeit keine PS3 verfügbar.* Disc B (3D) auf der PS3 an einem 3D-Fernseher testen, sobald einer verfügbar ist – die PS3 wählt die 3D-Ausgabe anders als die Sony-Player, die Umschaltung 3D-Film ↔ 2D-Menü ist dort noch ungeprüft.

### 2026-09-29 · Panasonic-Eingrenzung · Disc A und B (v1.8.6/v1.8.7, Test-ISOs)

- **Medium:** BD-RE (auch die frühere, laufende Disc ohne Menü war BD-RE).
- **Test-ISOs:** jeweils nur in einem Punkt gegenüber der vorherigen geändert. `_STN9`: Menü-Playlist mit festen STN-Längen (9/5). `_PAL255`: zusätzlich Palette-Eintrag 255 transparent. `_OHNE_MENU`: reine tsMuxeR-ISO des Films. `_OHNE_MENU_OHNE_UT`: zusätzlich ohne Untertitel.

| ISO | Player | Ergebnis | Bemerkung |
|---|---|---|---|
| `1_8_6_DISC_A.iso`, `1_8_7_DISC_B_3D.iso` | Panasonic DMP-BDT111EG | ❌ | Disc wird erkannt (B als 3D), lädt kurz, zurück ins Player-Menü. |
| `1_8_6_DISC_A_STN9.iso` | Panasonic DMP-BDT111EG | ⚠ | Menü erscheint, Buttons wählbar. Gelber Schleier über dem ganzen Menü außer auf den Buttons. Film ruckelt (etwa 1 Bild alle 2 s). |
| `1_8_7_DISC_B_3D_STN9.iso` | Panasonic DMP-BDT111EG | ⚠ | Menü mit demselben Schleier; Film startet in 3D, bleibt auf dem ersten Bild stehen. |
| `1_8_7_DISC_A_OHNE_MENU.iso` | Panasonic DMP-BDT111EG | ⚠ | Startet, ruckelt wie mit Menü. |
| `1_8_7_DISC_A_OHNE_MENU_OHNE_UT.iso` | Panasonic DMP-BDT111EG | ⚠ | Ruckelt weiterhin – Untertitel sind nicht die Ursache. |
| `1_8_7_DISC_B_OHNE_MENU_OHNE_UT.iso` | Panasonic DMP-BDT111EG | ⚠ | Bleibt weiterhin stehen. |
| `1_8_6_DISC_A_STN9_PAL255.iso` | Panasonic DMP-BDT111EG | ✅ Menü | Menü ohne Schleier, wie gewünscht. Film ruckelt weiterhin. |

**Folgerung:** Menü-Fehler behoben in v1.8.8 (feste STN-Längen, Palette-Eintrag 255 transparent). Die Film-Wiedergabe auf dem Panasonic hängt nicht an Menü, Untertiteln oder unserem UDF-Writer, sondern an den Film-Clips selbst (Kodierung oder tsMuxeR); offen.

### 2026-09-28 · v1.8.7 · Disc B (3D) · `1_8_7_DISC_B_3D.iso`

- **Inhalt:** wie v1.8.5 (Projekt `DISC_B_3D.bdproj`); neu: 3D-Profilprüfung (PSR 31) vor jedem `SetOutputMode`.
- **Simulator:** 0 Fehler, 0 Warnungen; Kapitelstart mit 3D-Player + 3D-TV in 3D, mit 3D-Player + 2D-TV und mit Player ohne 3D-Profil in 2D.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55E6V (3D) | ✅ | Alles wie mit v1.8.5: Kapitel in 3D, Menü danach in 2D. |
| Sony UBP-X700 | LG OLED55C27LA (2D) | ✅ | Läuft normal in 2D. |

### 2026-09-28 · v1.8.6 · Disc A (neu) · `1_8_6_DISC_A.iso`

- **Inhalt:** wie v1.8.5 (Projekt `1_8_4_DISC_A.bdproj`); neu: TopMenu übernimmt die Spuren des zuletzt gelaufenen Films.
- **Simulator:** 0 Fehler, 0 Warnungen, 3 Hinweise.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | Untertitel DE im Menü, Film; im Film per Fernbedienung Ton + Untertitel EN; Top Menu, Film erneut: bleibt EN ✅. „Untertitel aus“ im Menü gewinnt danach ✅. Nach Auswerfen und Neueinlegen direkt „Film starten“: Voreinstellung des Players (DE, ohne Untertitel) ✅. |

### 2026-09-28 · v1.8.5 · Disc B (3D) · `1_8_5_DISC_B_3D.iso`

- **Inhalt:** Projekt `DISC_B_3D.bdproj`, neu gebaut mit v1.8.5: 3D-Film 154 s, 5 Kapitel, 1 Tonspur (DE), 2 Untertitel (DE, EN); Kapitel über Register + `JumpTitle`.
- **Simulator:** 0 Fehler, 0 Warnungen, 3 Hinweise (3D- und 2D-Fernseher). Dateisatz gleich der auf Hardware bestätigten v1.8.0-Disc, geändert nur MovieObject und Menü.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55E6V (3D) | ✅ | Untertitel im Menü ein- und ausschalten, Start über „Film starten“ und über Kapitel: immer wie erwartet. Tonwahl nicht prüfbar (nur 1 Tonspur); gleicher Befehl wie auf Disc A (2D, bestanden). |

### 2026-09-28 · v1.8.5 · Disc A (neu) · `1_8_5_DISC_A.iso`

- **Inhalt:** wie v1.8.4 (Projekt `1_8_4_DISC_A.bdproj`, neu gebaut mit v1.8.5): 2D-Film 54 s, 3 Kapitel, 2 Tonspuren (DE, EN), 2 Untertitel (DE, EN).
- **Simulator:** 0 Fehler, 0 Warnungen, 3 Hinweise; `SetStream` mit zwei Operanden (`51 40 00 01 …`).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | **Test 5 ✅:** Ton ENG im Menü → Film startet auf Englisch. **Test 6 ✅:** Ton DE + Untertitel DE → beides aktiv. Ton + Untertitel ENG, Start über Kapitel → beides aktiv. Ton DE + Untertitel aus, Start über Kapitel → Untertitel aus. Test 13 durch den Aufbau abgedeckt (der Titel setzt erst Ton, dann Untertitel). |

### 2026-09-28 · v1.8.4 · Disc A (neu) · `1_8_4_DISC_A.iso`

- **Inhalt:** Neue 2D-Disc (54 s, ruckelfrei), Kapitelmenü (3 Kapitel, Positionen bekannt), Sprachmenü; 2 Tonspuren (DE, EN), 2 Untertitel (DE, EN).
- **Simulator:** 0 Fehler, 0 Warnungen, 3 Hinweise.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ⚠ | **Test 1 ✅:** Kapitel 1, 3, 2 jeweils mit Top Menu dazwischen – jedes Mal zurück ins Menü (Kapitel per Register + `JumpTitle`). **Test 5 ❌:** Ton Englisch im Menü, dann Film starten: bleibt Deutsch. **Test 6 ❌:** Untertitel Deutsch im Menü → Film ohne Untertitel; „Aus“ wirkt nicht; im Film per Fernbedienung gewählte ENG-Untertitel bleiben trotz „Aus“ im Menü beim nächsten Start an. Wahl im Menü gilt auch beim Kapitelstart nicht. Test 13 nicht durchgeführt. **Folgerung:** Register, Vergleiche und `PlayPLatPM` mit Register funktionieren; `SetStream` im MovieObject vor `PlayPL` (keine Playlist läuft) ignoriert der Sony – in beiden Formen (Register und fester Wert). |

### 2026-09-28 · v1.8.3 · Disc A · `DISC_A_2D.iso`

- **Inhalt:** In der alten Oberfläche gebaut. Hauptmenü mit Menü-Musik, Kapitelmenü (6 Kapitel) und Sprachmenü. 1 2D-Film (1105 s, 6,3 GB; versehentlich mit Top-Field-First kodiert, ruckelt – bekannt, nicht Teil des Tests), 4 Tonspuren (DE, DE, EN, EN), 3 Untertitel (DE, JA, FR).
- **Simulator:** 0 Fehler, 0 Warnungen, 9 Hinweise (u. a. Tonspur-Wahl im Menü, offener Punkt 11.2.1).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ❌ | Menü-Musik läuft. Kapitelsprung aus dem Menü landet vermutlich richtig (Test 1). **Top Menu nach einem Kapitelstart:** Nach dem ersten Kapitel springt jede weitere Top-Menu-Taste – auch im Hauptmenü – zuerst in das zuerst gewählte Kapitel statt ins Menü; nach Neueinlegen dasselbe Muster. **Tonspur im Menü** (Test 5): ohne Wirkung, Film bleibt Deutsch; Wechsel per Fernbedienung klappt. **Untertitel im Menü** (Test 6): ohne Wirkung, „Aus“ wirkt nicht, es erscheinen immer deutsche Untertitel. Test 13 daher nicht durchführbar. Japanischer Button im Sprachmenü zeigt Kästchen statt Schrift. |

### 2026-09-28 · v1.8.0 · Disc B · `DISC_B_3D.iso`

- **Inhalt:** In der alten Oberfläche gebaut. Hauptmenü mit Kapitelmenü (5 Kapitel) und Sprachmenü. 1 3D-Film (154 s), 1 Tonspur (WAV Stereo), 2 Untertitel (DE, ENG), Kapitel aus EDL.
- **Simulator:** 0 Fehler, 0 Warnungen, 3 Hinweise (Menü-Schleife zeigt wieder das Hauptmenü, Test 12; Ton-Button schaltet laut libbluray die Untertitel aus).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55E6V (3D) | ✅ | Film läuft in 3D mit Ton, startet ohne Untertitel. Untertitel- und Kapitel-Tasten der Fernbedienung funktionieren. Kapitel aus dem Menü: Sprung an die richtige Stelle, in 3D (Test 2 ✅). Untertitel ENG im Menü gewählt, danach Film gestartet: läuft mit ENG-Untertiteln (Test 6 teilweise ✅). Nach Kapitelstart und Filmende: Menü wieder in 2D (Test 3 ✅). Top-Menu während Kapitel-Wiedergabe: Menü wieder in 2D (Test 4 ✅). Nach 30 s im Kapitel- oder Sprachmenü springt die Anzeige zurück ins Hauptmenü (Test 12, wie vom Simulator vorhergesagt; offener Punkt 11.2.4). |

### 2026-09-28 · v1.7.7 · Disc C · `177_4_CLIP_TEST.iso`

- **Inhalt:** Im Studio gebaut. Hauptmenü mit 3 Filmen und „Extras“ → Extras-Menü mit 1 Film und „Zurück“. Clips: 1. 25PsF, 2. 25p, 3. 3D 24p, 4. (Extras) 25PsF.
- **Simulator** (nachträglich mit v1.8.0): 0 Fehler, 0 Warnungen, 1 Hinweis (Menü-Schleife zeigt wieder das Hauptmenü, Test 12).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55C27LA (2D) | ✅ | Alle Menüs und Filme laufen, der 3D-Film in 2D. Tests 7–10. |
| Sony UBP-X700 | LG OLED55E6V (3D) | ✅ | 3D-Film schaltet auf 3D, danach Menü wieder in 2D. Tests 7–11. |

### 2026-09-28 · v1.7.6 · Disc C · `176_4_CLIP_TEST.iso`

- **Inhalt:** wie oben.
- **Simulator** (nachträglich mit v1.8.0): 1 Fehler, 3 Warnungen – Extras-Button als Rechenbefehl statt Seitenwechsel.

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ⚠ | Die 3 Filme im Hauptmenü laufen; der Button ins Extras-Menü bewirkt nichts (Tests 8, 10 ❌). `SetButtonPage` falsch codiert, behoben in v1.7.7. |

### 2026-09-27 · v1.4.0 · 3 Clips

- **Inhalt:** 3 Filme mit Menü. Clips: 1. 25PsF, 2. 25p, 3. 3D 24p.
- **Simulator:** – (vor v1.8.0).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | nicht erfasst | ✅ | 2D und 3D laufen. |
| Sony BDP-S4200 | nicht erfasst | ✅ | 2D und 3D laufen. |

---

## Vorlage für neue Einträge

```markdown
### JJJJ-MM-TT · vX.Y.Z · Disc A/B/C · `NAME.iso`

- **Inhalt:** Wie gebaut (Studio / alte Oberfläche), Menüs, Clips mit Format (z. B. 25PsF, 24p, 3D 24p), Kapitel, Spuren.
- **Simulator:** Ergebnis von `python tools/simulate_disc.py NAME.iso` (Fehler / Warnungen / Hinweise).

| Player | Fernseher | Ergebnis | Bemerkung |
|---|---|---|---|
| Sony UBP-X700 | LG OLED55E6V (3D) | ✅ | Tests …; was lief, was nicht. |
```

Danach die Tabelle „Stand je Player“ oben nachziehen.
