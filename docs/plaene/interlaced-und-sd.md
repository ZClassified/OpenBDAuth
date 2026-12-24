# Plan: Interlaced-Material und natives SD

Stand: 2026-12-24 · Status: **umgesetzt** (Teil 0 in 1.51.1, A bis C in 1.52), läuft auf Sony UBP-X700 und Panasonic DMP-BDT111 · Issue #21
(natives SD)

„Vorbereiten“ soll Interlaced-Quellen annehmen und die Halbbilder unverändert auf die Disc bringen, in Full HD und in SD.
SD bekommt dafür ein eigenes Zielformat, statt immer hochgerechnet zu werden.

| Teil | Inhalt |
|---|---|
| 0 | Fehler beheben: anamorphe Quellen werden gestaucht |
| A | Full HD interlaced: 1080i50 und 1080i59,94 |
| B | Natives SD: 576i und 480i, jeweils 16:9 und 4:3 |
| C | Prüfungen und Hinweise beim Import fertiger Streams |

Reihenfolge: 0, A, B, C. Teil 0 ist unabhängig und kann auch als 1.51.1 erscheinen.

---

## Ist-Zustand

- `source_problems` ([jobs.py](../../modules/prepare/jobs.py)) lehnt jede Quelle ab, die als interlaced gekennzeichnet ist.
- `build_2d_job` kennt nur 1920×1080 und 1280×720. SD wird immer hochgerechnet.
- 25p und 29,97p werden als PsF kodiert (`fake-interlaced=1`): Vollbilder, nur als interlaced verpackt. Echtes
  Interlaced-Encoding gibt es nicht.
- Fertige Interlaced-Streams (`.264`) lassen sich importieren. Die Untertitel passen sich seit 1.40.1 an SD an.

## Vorversuche vom 2026-12-24

Kurze Ausschnitte mit x264 über ffmpeg kodiert, mit tsMuxeR (`--blu-ray`) gemuxt und die Dateien ausgelesen. 1080i50
und 576i stammen aus echten Kameraclips, 480i und 1080i59,94 aus Testbildern. Auf einem Player lief davon noch nichts.

| Format | Attribute in der CLPI | Länge nach dem Muxen |
|---|---|---|
| 1080i50 | `0x43`, 16:9 | richtig |
| 1080i59,94 | `0x44`, 16:9 | richtig |
| 576i 16:9 | `0x23`, 16:9 | richtig |
| 576i 4:3 | `0x23`, 4:3 | richtig |
| 480i 16:9 | `0x14`, 16:9 | richtig |
| 480i 4:3 | `0x14`, 4:3 | richtig |
| 576i 16:9, **unteres Halbbild zuerst** | `0x23`, 16:9 | **falsch: 5,44 s statt 5,00 s** |

**Was daraus folgt:**

1. **Immer oberes Halbbild zuerst (TFF) kodieren.** Beim BFF-Stream lagen die Bilder nach dem Muxen 0, 40 oder 80 ms
   auseinander statt gleichmäßig 40 ms. Das erklärt sehr wahrscheinlich das Ruckeln der SD-Filme auf dem Sony vom
   2026-11-28 ([HARDWARE_TESTS.md](../../HARDWARE_TESTS.md)), denn auch diese Clips waren BFF.
2. **DV lässt sich verlustarm drehen.** PAL-DV ist BFF. Der ffmpeg-Filter `fieldorder=tff` verschiebt das Bild um eine
   Zeile. Die Bewegung lief danach gleichmäßig.
3. **Das Seitenverhältnis muss über `setsar` kommen.** ffmpeg überschreibt `sar=` aus `-x264-params` mit dem Wert aus
   der Filterkette. Ohne `setsar` landete 480i 16:9 als 4:3 auf der Disc.
4. **Farbkennzeichnung doppelt setzen**, wie heute bei BT.709: als ffmpeg-Option und in den x264-Parametern. Nur mit
   ffmpeg-Optionen blieben bei PAL Primärfarben und Transfer leer. Die PAL-Transferkurve heißt in ffmpeg `gamma28`, in
   x264 `bt470bg`.

---

## 0 – Anamorphe Quellen richtig skalieren

> **Umgesetzt am 2026-12-24**, auch für Menü-Hintergrundvideos bei Ultra HD. Geprüft mit Bildern aus den echten
> Kameraclips (1440×1080, 1280×1080, 576 und 480 in 4:3).

**Fehler in 1.51.0:** Der Skalierfilter beachtet das Pixel-Seitenverhältnis (SAR) der Quelle nicht. Nachgestellt mit
progressiven Testclips, beide 16:9:

| Quelle | Bild in 1920×1080 | Soll |
|---|---|---|
| 1440×1080, SAR 4:3 (HDV, DVCPRO HD) | 1440 breit, Balken links und rechts | volle Breite |
| 720×576, SAR 64:45 | 1350 breit, Balken links und rechts | volle Breite |

- `SourceInfo` bekommt ein Feld `sar`. Fehlt es in der Datei, gilt 1:1, bei 720×576 und 720×480 siehe Teil B.
- Zielgröße selbst aus Breite × SAR und Höhe berechnen, auf gerade Werte runden, dann `pad`.
- Tests: 1440×1080, SD 16:9 und 4:3, 1920×800 (bleibt mit Balken oben und unten) und quadratische Pixel (unverändert).

---

## A – Full HD interlaced

> **Umgesetzt am 2026-12-24**, Player-Test siehe HARDWARE_TESTS.md. Abweichungen: Die Messung läuft direkt beim Hinzufügen (rund
> 0,5 s, kein Hintergrund nötig). Progressiv gekennzeichnete Dateien gelten nur bei deutlicher Mehrheit gemischter
> Bilder als interlaced, mit Hinweis und umstellbar. Exakt 30 fps werden wie bisher auf 29,97 angepasst; dabei
> entfallen ganze Bilder, die Halbbilder bleiben zusammen.

### Erkennen

- Kennzeichnung aus `field_order` lesen. Sie sagt nur, wie die Datei verpackt ist, nicht ob die Halbbilder sich bewegen.
- Deshalb beim Hinzufügen im Hintergrund mit `idet` an mehreren Stellen messen, je einige Sekunden:

| Kennzeichnung | Messung | Behandlung |
|---|---|---|
| interlaced | interlaced | echtes Interlaced-Encoding |
| interlaced | progressiv | PsF wie heute |
| progressiv | interlaced | Hinweis, Nutzer entscheidet |
| beliebig | unklar oder gemischt | interlaced behandeln, das ist für beide Fälle sicher |

- Widerspricht die gemessene Halbbildreihenfolge der Kennzeichnung, gilt die Messung, mit Hinweis. Der Nutzer kann die
  Reihenfolge im Inspektor umstellen.

### Kodieren

- Ziel immer 1920×1080, 4:2:0, 25 oder 29,97 Bilder pro Sekunde, TFF.
- Filterkette:
  1. Halbbildreihenfolge mit `setfield` festlegen
  2. bei BFF: `fieldorder=tff`
  3. `scale` mit `interl=1`, sonst vermischen sich die Farben der beiden Halbbilder
  4. `setsar=1`

  `fieldorder` kann kein 4:2:0-Format ausgeben, das zu unserem Ziel passt. Die Wandlung nach `yuv420p` steht deshalb
  dahinter, ebenfalls mit `interl=1`.
- Bei gleicher Höhe wird nur waagerecht skaliert. **Interlaced nie einfach senkrecht skalieren** und keinen `fps`-Filter
  verwenden.
- x264: `tff=1` statt `fake-interlaced=1`, dazu `-flags +ildct+ilme`. Übrige Blu-ray-Parameter wie heute, `keyint`
  25 bzw. 30.
- Nach dem Kodieren automatisch prüfen: interlaced, TFF, Bildanzahl. Ältere ffmpeg-Versionen haben die Reihenfolge
  schon still übergangen.

### Oberfläche

- Erkanntes Format anzeigen, z. B. „1080i50, oberes Halbbild zuerst“.
- Bei Interlaced entfallen die Schalter 1080/720p und 25p/PsF. Dafür steht dort „Halbbilder bleiben erhalten“.
- Der Ablehnungstext `prep_problem_interlaced` bleibt für 3D und Ultra HD.

---

## B – Natives SD

> **Umgesetzt am 2026-12-24**, Player-Test siehe HARDWARE_TESTS.md. Datenraten 10 / 8 / 6 Mbit/s (Spitze 18 / 15 / 12), Vorgabe 8: An
> den DV-Clips SSIM 0,984 bis 0,987, 12 Mbit/s bringt nur 0,989 bis 0,991. Menü-Hintergründe:
> siehe Teil C. Der Simulator nennt das Bildformat nur bei Ultra HD, dort gibt es kein SD.

### Zielformate

| | 576i (PAL) | 480i (NTSC) |
|---|---|---|
| Größe | 720×576 | 720×480 |
| Bildrate | 25 | 29,97 |
| SAR 16:9 | 16:11 | 40:33 |
| SAR 4:3 | 12:11 | 10:11 |
| Farbe | `bt470bg` | `smpte170m` |
| Halbbilder | TFF | TFF |

SAR- und Farbwerte entsprechen den verbreiteten x264-Anleitungen für Blu-ray (Forum VideoHelp). In der BD-Spezifikation
selbst sind sie nicht nachgeschlagen. Der Hardware-Test entscheidet.

### Verhalten

- **SD interlaced:** Vorgabe ist nativ. Hochrechnen auf HD wird vorerst nicht angeboten, dafür wäre ein Deinterlacer
  nötig. Der Player rechnet beim Abspielen selbst hoch.
- **SD progressiv:** Auswahl „SD“ oder „1080“. Vorgabe bleibt 1080 wie bisher. „SD“ wird als PsF verpackt, weil die
  Blu-ray SD nur interlaced kennt. 23,976p bleibt bei 1080 bzw. 720p, denn SD bräuchte dafür einen Pulldown.
- **Keine Farbumrechnung**, wenn SD als SD auf die Disc kommt.
- **Seitenverhältnis:** aus der Datei übernehmen und auf 16:9 oder 4:3 runden. Im Inspektor umstellbar, denn die Angabe
  fehlt bei älterem Material oft oder ist falsch. Fehlt sie, 4:3 annehmen und darauf hinweisen.
- **Größen:** 720×486 mittig auf 480 Zeilen beschneiden, mit gerader Zeilenzahl oben, damit die Halbbilder nicht
  tauschen. 704×576 und 704×480 seitlich auf 720 auffüllen. Andere SD-Größen mit Interlaced ablehnen.
- **Bitrate:** eigene Vorgabe, Vorschlag 8 Mbit/s im Mittel und 15 Mbit/s Spitze. Vor dem Festlegen am DV-Clip
  vergleichen.

### Weitere Stellen

- `_get_tsmuxer_fps_str` ([meta_builder.py](../../core/meta_builder.py)): Die Umrechnung von 50 auf 25 und von 59,94
  auf 29,97 gilt nur bei Höhe 1080. Auf 576 und 480 erweitern.
- Simulator ([explore.py](../../modules/bdsim/explore.py)): zeigt alles außer 2160p als „1080p“. Format aus
  `video_format` nehmen.
- Untertitel: `pgs_squeeze` rechnet mit dem SAR der Datei. Mit 16:11 statt 64:45 ändert sich die Breite um etwa 2 %.
  Kurz ansehen, voraussichtlich nichts zu tun.
- Menü-Hintergründe aus Interlaced-Videos ([menu_author.py](../../modules/menu_author.py)): werden heute ohne
  Deinterlacing skaliert. Dort `bwdif` vorschalten, weil Menüs Vollbilder sind.
- Menüs bleiben in 1080. Beim Wechsel zwischen Menü und SD-Film schaltet der Player das Bildformat um. Dauer und
  Verhalten im Hardware-Test beobachten.

---

## C – Import fertiger Streams

> **Umgesetzt am 2026-12-24.** Der Zeitstempel-Fehler bei BFF betrifft auch 1080i50 und 1080i59,94 (nachgemessen). Dazu
> prüft der Preflight-Check Menü-Hintergrundvideos auf Größe und Halbbildreihenfolge.

- **BFF-Stream:** deutliche Warnung mit dem Rat, TFF zu exportieren oder die Datei durch „Vorbereiten“ zu schicken.
  Gilt für SD und HD, HD-BFF vorher einmal durch tsMuxeR schicken.
- **SD progressiv gekennzeichnet:** Warnung, die Blu-ray kennt nur 576i25 und 480i29,97.
- **SD mit falscher Bildrate**, z. B. 720×576 mit 29,97: Warnung.
- Neue Texte wie üblich in `core/translations.py`.

---

## Testmaterial

| Material | Stand | Wofür |
|---|---|---|
| 1080i50, DVCPRO HD 1440×1080, TFF | ✅ vorhanden, ohne Ton | A, SAR 4:3 |
| 576i50 16:9, DVCPRO50, BFF | ✅ vorhanden, ohne Ton | B, Halbbilder drehen |
| 1080i50 (`0256VG`) | ✅ mit Ton, sehr leise | A |
| 1080i59,94, 1280×1080, SAR 3:2 (`0258XN`) | ✅ mit Ton, sehr leise | A, NTSC |
| 576i50 4:3, DV25 4:2:0 (`0257XB`) | ✅ mit Ton, sehr leise | B, Erkennung 4:3 |
| 480i59,94 4:3, DVCPRO50 und DV25 4:1:1 (`0259DB`, `026020`) | ✅ mit Ton, sehr leise | B, NTSC |
| 30p, als interlaced gekennzeichnet (`026103`, Pulldown 2:2) | ✅ | `idet`-Messung, PsF |
| 24p in 60i (`0262DA` Pulldown 2:3, `0263X2` 2:3:3:2) | ✅ | muss als interlaced durchlaufen |
| 480i 16:9 | fehlt, wird aus 4:3 gebaut | B |
| Ton mit normalem Pegel und Klatschen | fehlt | Synchronität |
| MiniDV (`.avi`/`.dv`), AVCHD (`.mts`), HDV | wünschenswert | typische Nutzerdateien |

**Ton bei P2-Karten:** Er liegt in eigenen Mono-Dateien im Ordner `AUDIO`. Eine P2-Karte als Ganzes einzulesen gehört
nicht zu diesem Plan. Für die Tests werden die Tonspuren von Hand zusammengefügt.

## Prüfung

**Automatisch:** ffmpeg-Aufrufe je Format, kurze echte Encodes mit Prüfung von Reihenfolge, SAR und Farbe, danach muxen
und CLPI-Attribute, Bildabstände und Länge prüfen. BFF als Gegenprobe.

**Hardware:** eine BD-RE mit Menü und Filmen in 1080i50, 1080i59,94, 576i 16:9, 576i 4:3, 480i 16:9 und 480i 4:3, dazu ein
kurzer 24p-Film als Referenz. Alle mit Ton, je ein Film in HD und SD mit Untertiteln.

- Bewegung flüssig, kein Ruckeln oder Zittern
- Kreise rund bei 16:9 und 4:3
- Farben gleich zwischen HD und SD
- Ton synchron, auch am Ende
- Wechsel Menü → Film → Menü, Kapitelsprünge und Untertitel

Player: Sony UBP-X700 und Panasonic DMP-BDT111, die Ausgabe möglichst mit 50 und mit 60 Hz.

## Entscheidungen

- Progressives SD: Vorgabe bleibt 1080, „SD“ als Auswahl (2026-12-24).
- Fehlt das Seitenverhältnis bei SD, gilt 4:3 mit Hinweis (2026-12-24).
- Teil 0 war als 1.51.1 fertig, erscheint aber erst mit 1.52.0 (2026-12-24).

## Nicht enthalten

- Deinterlacing als Funktion, z. B. 1080i50 → 720p50
- Pulldown entfernen oder hinzufügen (24p in 60i)
- Umwandlung zwischen PAL und NTSC
- Interlaced bei 3D und Ultra HD
