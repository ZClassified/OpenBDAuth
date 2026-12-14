# tests/test_subtitle_position.py
"""
Position und gleichzeitige Untertitel aus der SRT (v1.50.0-beta.8, Wunsch in Issue #2): {\an8} steht oben,
überschneiden sich zwei Untertitel, sind beide zu sehen.
"""

import os
import struct
import tempfile
import unittest

from core.disc_adapter import build_export_plan
from core.disc_edit import add_film, starter_project
from core.disc_model import DiscProject
from core.meta_builder import MetaBuilder
from modules.subtitles.srt_to_sup import (
    BOTTOM_CENTER, Cue, build_timeline, convert_srt_to_sup, ods_payloads, parse_alignment, parse_srt_file,
)


def compositions(data: bytes):
    """Je Display Set: (PTS in Sekunden, [(x, y, Breite, Höhe)] von oben nach unten) – Lage aus der PCS, Größe aus der
    ODS. In einer Epoche (überschneidende Untertitel, Issue #2) bleiben Bilder stehen, ohne neu gesendet zu werden."""
    out, pos, sizes = [], 0, {}
    while pos < len(data):
        pts, _dts, kind, length = struct.unpack(">IIBH", data[pos + 2:pos + 13])
        body = data[pos + 13:pos + 13 + length]
        if kind == 0x16:
            if body[7] == 0x80:                     # Epoch Start: alte Bilder gelten nicht mehr
                sizes = {}
            placed = [struct.unpack(">HBBHH", body[11 + 8 * n:19 + 8 * n]) for n in range(body[10])]
            windows = {}
        elif kind == 0x17:
            windows = {body[1 + 9 * n]: struct.unpack(">HHHH", body[2 + 9 * n:10 + 9 * n]) for n in range(body[0])}
        elif kind == 0x15 and body[3] & 0x80:       # erstes Segment des Bilds
            sizes[struct.unpack(">H", body[:2])[0]] = struct.unpack(">HH", body[7:11])
        elif kind == 0x80:
            rects = []
            for oid, wid, _crop, x, y in placed:
                rect = (x, y, *sizes[oid])
                wx, wy, ww, wh = windows[wid]
                assert wx <= x and wy <= y and x + rect[2] <= wx + ww and y + rect[3] <= wy + wh, \
                    "Bild liegt nicht in seinem Fenster"
                rects.append(rect)
            ids = list(windows)
            for a in range(len(ids)):
                for b in range(a + 1, len(ids)):
                    wa, wb = windows[ids[a]], windows[ids[b]]
                    assert not (wa[0] < wb[0] + wb[2] and wb[0] < wa[0] + wa[2] and wa[1] < wb[1] + wb[3]
                                and wb[1] < wa[1] + wa[3]), "Fenster überschneiden sich"
            out.append((pts / 90000, sorted(rects, key=lambda r: r[1])))
        pos += 13 + length
    return out


class TestAlignment(unittest.TestCase):
    def test_tags(self):
        for text, expected in ((r"{\an8}Oben", 8), (r"{\i1\an7}Links", 7), (r"<i>{\an9}x</i>", 9), (r"{\a6}Alt", 8),
                               (r"{\a10}Alt", 5), (r"{\a2}Alt", 2), ("Text", BOTTOM_CENTER), (r"{\alpha5}x", 2),
                               (r"\an8 ohne Klammer", 2), (r"{\an8}{\an2}x", 8)):
            self.assertEqual(parse_alignment(text), expected, text)


class TestTimeline(unittest.TestCase):
    def test_separate_cues_stay_separate(self):
        scenes = build_timeline([Cue(1, 2, "A"), Cue(2, 3, "B"), Cue(5, 6, "C")])
        self.assertEqual([(s.start, s.end, s.clear) for s in scenes], [(1, 2, True), (2, 3, True), (5, 6, True)])

    def test_overlap(self):
        scenes = build_timeline([Cue(1, 5, "Dialog"), Cue(2, 3, "Schild", 8)])
        self.assertEqual([(s.start, s.end, s.texts, s.clear) for s in scenes], [
            (1, 2, ((2, "Dialog"),), False), (2, 3, ((2, "Dialog"), (8, "Schild")), False),
            (3, 5, ((2, "Dialog"),), True)])

    def test_same_place_is_stacked(self):
        scenes = build_timeline([Cue(1, 4, "A"), Cue(1, 4, "B")])
        self.assertEqual([s.texts for s in scenes], [((2, "A\nB"),)])

    def test_at_most_two_places(self):
        (scene,) = build_timeline([Cue(1, 4, "A", 1), Cue(1, 4, "B", 5), Cue(1, 4, "C", 9)])
        self.assertEqual(scene.texts, ((2, "A\nB"), (8, "C")))

    def test_tiny_overlap_is_ignored(self):
        scenes = build_timeline([Cue(1, 3, "A"), Cue(2.96, 5, "B")])
        self.assertEqual([(s.start, s.end, s.texts) for s in scenes], [(1, 3, ((2, "A"),)), (3, 5, ((2, "B"),))])


class TestSup(unittest.TestCase):
    def convert(self, srt: str, **kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            path, sup = os.path.join(tmp, "a.srt"), os.path.join(tmp, "a.sup")
            with open(path, "w", encoding="utf-8") as f:
                f.write(srt)
            self.cues = parse_srt_file(path)
            convert_srt_to_sup(path, sup, **kwargs)
            with open(sup, "rb") as f:
                return compositions(f.read())

    def test_nine_positions(self):
        for size in ((1920, 1080), (1280, 720), (720, 576)):
            srt = "".join(f"{n}\n00:00:{2 * n:02d},000 --> 00:00:{2 * n + 1:02d},000\n{{\\an{n}}}Text\n\n"
                          for n in range(1, 10))
            shown = [rects[0] for _pts, rects in self.convert(srt, video_size=size) if rects]
            self.assertEqual(len(shown), 9)
            self.assertEqual({c.text for c in self.cues}, {"Text"})
            for n, (x, y, w, h) in enumerate(shown, start=1):
                with self.subTest(size=size, n=n):
                    center = (x + w / 2) / size[0], (y + h / 2) / size[1]
                    self.assertEqual(int(center[0] * 3), (n - 1) % 3)
                    self.assertEqual(int(center[1] * 3), 2 - (n - 1) // 3)
                    self.assertGreaterEqual(min(x, y), 0)
                    self.assertLessEqual(x + w, size[0])
                    self.assertLessEqual(y + h, size[1])

    def test_top_and_bottom_together(self):
        """Oben und unten zugleich: ein gemeinsames Bild (Issue #2, beta.12), der Dialog bleibt an seiner Stelle."""
        sets = self.convert("1\n00:00:01,000 --> 00:00:05,000\nDialog\n\n"
                            "2\n00:00:02,000 --> 00:00:03,000\n{\\an8}Schild\n")
        shown = [(pts, len(rects)) for pts, rects in sets if rects]
        self.assertEqual(shown, [(1, 1), (2, 1), (3, 1)])
        (dialog,), (both,) = sets[0][1], sets[2][1]
        self.assertLess(both[1], 1080 // 3)                 # reicht von oben …
        self.assertEqual(both[1] + both[3], dialog[1] + dialog[3])   # … bis unter den Dialog

    def test_windows_never_overlap(self):
        many = "\n".join(f"Zeile {n}" for n in range(13))
        sets = self.convert(f"1\n00:00:01,000 --> 00:00:05,000\n{many}\n\n"
                            f"2\n00:00:01,000 --> 00:00:05,000\n{{\\an8}}{many}\n")
        (rect,) = sets[0][1]                                # alles in einem Bild, das noch auf die Fläche passt
        self.assertLessEqual(rect[1] + rect[3], 1080)

    def test_three_long_lines(self):
        """Mehr als 64 KB je Bild: brach bis 1.50.0-beta.7 mit struct.error ab."""
        line = "Das ist eine ganz normale Untertitelzeile mit Text,"
        sets = self.convert(f"1\n00:00:01,000 --> 00:00:05,000\n{line}\n{line}\n{line}\n")
        self.assertEqual([len(rects) for _pts, rects in sets], [1, 0])

    def test_ods_is_split(self):
        rle = bytes(range(256)) * 600
        parts = ods_payloads(1, 100, 50, rle)
        self.assertEqual([p[3] for p in parts], [0x80, 0x00, 0x40])
        self.assertTrue(all(len(p) <= 0xFFFF and p[:3] == b"\x00\x01\x00" for p in parts))
        joined = b"".join(p[4:] for p in parts)
        self.assertEqual(int.from_bytes(joined[:3], "big"), len(joined) - 3)
        self.assertEqual(joined[7:], rle)
        self.assertEqual([p[3] for p in ods_payloads(0, 8, 8, b"x")], [0xC0])


    def test_position_of_the_film(self):
        """Position am Film gilt für Zeilen ohne eigene Angabe; die Angabe in der Datei geht vor."""
        srt = "1\n00:00:01,000 --> 00:00:02,000\nOhne\n\n2\n00:00:03,000 --> 00:00:04,000\n{\\an2}Mit\n"
        top, _, bottom, _ = [rects for _pts, rects in self.convert(srt, align=8)]
        self.assertLess(top[0][1] + top[0][3], 360)
        self.assertGreater(bottom[0][1], 720)
        self.assertEqual(self.convert(srt, align=2), self.convert(srt))

    def test_wide_texts_at_the_top_stay_there(self):
        line = "Eine ziemlich lange Zeile, die über die Mitte reicht"
        sets = self.convert(f"1\n00:00:01,000 --> 00:00:05,000\n{line}\n\n"
                            f"2\n00:00:01,000 --> 00:00:05,000\n{{\\an7}}{line}\n", align=8)
        (rect,) = sets[0][1]
        self.assertLess(rect[1] + rect[3], 540)


class TestOneEpochPerScene(unittest.TestCase):
    """Issue #2 (beta.12): wie easySUP, dessen .sup der Samsung BD-E5300 vollständig zeigte. Jede Szene ist eine eigene
    Epoche mit einem Bild; davor wird immer ausgeblendet, auch zur selben Zeit."""

    def states(self, srt: str):
        with tempfile.TemporaryDirectory() as tmp:
            path, sup = os.path.join(tmp, "a.srt"), os.path.join(tmp, "a.sup")
            with open(path, "w", encoding="utf-8") as f:
                f.write(srt)
            convert_srt_to_sup(path, sup)
            with open(sup, "rb") as f:
                data = f.read()
        out, pos = [], 0
        while pos < len(data):
            pts, _dts, kind, length = struct.unpack(">IIBH", data[pos + 2:pos + 13])
            body = data[pos + 13:pos + 13 + length]
            if kind == 0x16:
                out.append([pts / 90000, body[7], body[10], 0])
            elif kind == 0x15 and body[3] & 0x80:
                out[-1][3] += 1                              # gesendete Bilder
            pos += 13 + length
        return [tuple(x) for x in out]

    def test_bottom_changes_under_top(self):
        """Ablauf aus dem Trailer des Testers: unten 1, oben dazu, unten 1 geht, unten 2 kommt, oben bleibt."""
        srt = ("1\n00:00:02,000 --> 00:00:06,000\nBOTTOM 1\n\n2\n00:00:04,000 --> 00:00:12,000\n{\\an8}TOP\n\n"
               "3\n00:00:08,000 --> 00:00:15,000\nBOTTOM 2\n")
        self.assertEqual(self.states(srt), [
            (2, 0x80, 1, 1), (4, 0x00, 0, 0),       # BOTTOM 1, aus
            (4, 0x80, 1, 1), (6, 0x00, 0, 0),       # BOTTOM 1 + TOP in einem Bild, aus
            (6, 0x80, 1, 1), (8, 0x00, 0, 0),       # TOP
            (8, 0x80, 1, 1), (12, 0x00, 0, 0),      # TOP + BOTTOM 2
            (12, 0x80, 1, 1), (15, 0x00, 0, 0),     # BOTTOM 2
        ])

    def test_single_cues_unchanged(self):
        srt = "1\n00:00:01,000 --> 00:00:02,000\nA\n\n2\n00:00:03,000 --> 00:00:04,000\n{\\an8}B\n"
        self.assertEqual(self.states(srt), [(1, 0x80, 1, 1), (2, 0x00, 0, 0), (3, 0x80, 1, 1), (4, 0x00, 0, 0)])

    def test_two_places_at_the_bottom(self):
        """Unten links und unten rechts zugleich: ebenfalls ein Bild."""
        srt = "1\n00:00:01,000 --> 00:00:04,000\n{\\an1}L\n\n2\n00:00:02,000 --> 00:00:03,000\n{\\an3}R\n"
        self.assertEqual(self.states(srt), [(1, 0x80, 1, 1), (2, 0x00, 0, 0), (2, 0x80, 1, 1), (3, 0x00, 0, 0),
                                            (3, 0x80, 1, 1), (4, 0x00, 0, 0)])


class TestFilmPosition(unittest.TestCase):
    def test_export_and_project_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = os.path.join(tmp, "film.srt")
            with open(srt, "w", encoding="utf-8") as f:
                f.write("1\n00:00:01,000 --> 00:00:02,000\nText\n\n")
            project = starter_project()
            other = add_film(project, "Extra", (700.0, 300.0))
            other.subtitle_align = 8
            project = DiscProject.from_dict(project.to_dict())
            self.assertEqual([f.subtitle_align for f in project.films], [2, 8])
            state = build_export_plan(project).project_state
            paths = [MetaBuilder(state)._ensure_sup_path(srt, lang="deu", sup_dir=tmp, title=t) for t in state.titles]
            heights = []
            for path in paths:                  # dieselbe SRT an beiden Filmen: zwei Dateien
                with open(path, "rb") as f:
                    heights.append(compositions(f.read())[0][1][0][1])
            self.assertGreater(heights[0], 720)
            self.assertLess(heights[1], 360)

    def test_older_projects_and_wrong_values(self):
        data = starter_project().to_dict()
        del data["films"][0]["subtitle_align"]
        project = DiscProject.from_dict(data)
        self.assertEqual(project.films[0].subtitle_align, 2)
        project.films[0].subtitle_align = 77
        self.assertEqual(build_export_plan(project).project_state.titles[0].subtitle_align, 2)


if __name__ == "__main__":
    unittest.main()
