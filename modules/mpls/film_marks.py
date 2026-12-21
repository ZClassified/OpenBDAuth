# modules/mpls/film_marks.py
"""
Kapitelmarken, die jeder Film auf der Disc bekommt (Issues #5 und #20), ohne in der Kapitelliste zu stehen:

- am Anfang (0:00), beim Muxen über --custom-chapters: Mit eigenen Kapiteln schreibt tsMuxeR nur diese. Fehlt 0:00,
  gilt dem Player das erste Kapitel als laufendes, und „Nächstes Kapitel“ tut nichts.
- 1 Sekunde vor dem Ende, nachträglich in der fertigen Playlist (dort steht die genaue Länge): „Nächstes Kapitel“ im
  letzten Kapitel führt so ans Filmende und damit zum nächsten Film oder ins Menü.
"""

import struct
from typing import List

from modules.mpls.mpls_reader import MARK_TYPE_ENTRY, TICKS_PER_SECOND, parse_chapter_time

START_TOLERANCE = 0.5    # ein Kapitel so kurz nach 0:00 gilt als Marke am Anfang
END_MARK_BEFORE = 1.0    # Abstand der Marke zum Filmende
END_ZONE = 3.0           # liegt hier schon ein eigenes Kapitel, kommt keine weitere Marke dazu
MIN_FILM_LENGTH = 5.0    # kürzere Filme bekommen keine Marke am Ende

_MARK_SIZE = 14


def with_start_mark(chapters: List[str]) -> List[str]:
    """Kapitelzeiten für tsMuxeR, bei Bedarf mit 0:00 davor. Ohne Kapitel leer: tsMuxeR setzt 0:00 dann selbst."""
    times = [c.strip() for c in chapters if c.strip()]
    seconds = [s for s in map(parse_chapter_time, times) if s is not None]
    if seconds and min(seconds) > START_TOLERANCE:
        return ["00:00:00.000"] + times
    return times


def add_end_mark(data: bytes) -> bytes:
    """Playlist mit einer Kapitelmarke kurz vor dem Ende; unverändert, wenn sie dort schon eine hat, der Film zu kurz
    ist oder die Datei nicht lesbar ist. ExtensionData (3D, Ultra HD) rückt dabei nach hinten."""
    try:
        if data[:4] != b"MPLS":
            return data
        playlist, mark, ext = struct.unpack(">III", data[8:20])
        num_items = struct.unpack(">H", data[playlist + 6:playlist + 8])[0]
        pos, items = playlist + 10, []
        for _ in range(num_items):
            items.append(struct.unpack(">II", data[pos + 14:pos + 22]))
            pos += 2 + struct.unpack(">H", data[pos:pos + 2])[0]
        length, count = struct.unpack(">IH", data[mark:mark + 6])
        marks = [struct.unpack(">BBHI", data[p:p + 8])
                 for p in range(mark + 6, mark + 6 + count * _MARK_SIZE, _MARK_SIZE)]
    except struct.error:
        return data
    if not items:
        return data
    last, (in_time, out_time) = len(items) - 1, items[-1]
    stamp = out_time - int(END_MARK_BEFORE * TICKS_PER_SECOND)
    total = sum(max(0, end - start) for start, end in items)
    if total < MIN_FILM_LENGTH * TICKS_PER_SECOND or stamp <= in_time:
        return data
    if any(kind == MARK_TYPE_ENTRY and ref == last and time >= out_time - END_ZONE * TICKS_PER_SECOND
           for _reserved, kind, ref, time in marks):
        return data

    table_end = mark + 6 + count * _MARK_SIZE
    entry = struct.pack(">BBHIHI", 0, MARK_TYPE_ENTRY, last, stamp, 0xFFFF, 0)
    head = bytearray(data[:table_end] + entry)
    struct.pack_into(">IH", head, mark, length + _MARK_SIZE, count + 1)
    if not ext:
        return bytes(head) + data[table_end:]
    struct.pack_into(">I", head, 16, len(head))
    return bytes(head) + data[ext:]


def add_end_mark_to_file(path: str) -> bool:
    """add_end_mark für eine .mpls-Datei; True, wenn eine Marke dazukam."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return False
    changed = add_end_mark(data)
    if changed == data:
        return False
    with open(path, "wb") as f:
        f.write(changed)
    return True
