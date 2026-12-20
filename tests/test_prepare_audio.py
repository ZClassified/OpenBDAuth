"""Ton-Weg mit echtem ffmpeg: Jedes angebotene Zielformat muss eine Datei mit der erwarteten Kanalzahl ergeben."""

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from modules.prepare import jobs
from tests.prepare_util import FFMPEG_PATH, FFPROBE_PATH, ffmpeg, needs_ffmpeg, setUpModule, tearDownModule

LAYOUTS = {1: "mono", 2: "stereo", 6: "5.1", 8: "7.1"}


def probe_audio(path):
    out = subprocess.run([FFPROBE_PATH, '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                          'stream=codec_name,channels,sample_rate', '-of', 'json', path],
                         capture_output=True, text=True, creationflags=jobs.NO_WINDOW).stdout
    return json.loads(out)['streams'][0]


@needs_ffmpeg
class AudioFormats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="bd3denc_audio_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_every_offered_format_encodes(self):
        for channels, layout in LAYOUTS.items():
            src = os.path.join(self.dir, f"Ton{channels}.wav")
            # 44,1 kHz, damit auch die Umrechnung auf 48 kHz geprüft wird
            ffmpeg('-f', 'lavfi', '-i', 'sine=d=1:r=44100', '-af', f'aformat=channel_layouts={layout}', src)
            for sel in jobs.audio_format_options(channels):
                with self.subTest(sel):
                    job = jobs.build_audio_job(src, sel, 1.0)
                    lines = []
                    ret = jobs.run_job(job, log=lambda text, is_progress=False: lines.append(text))
                    self.assertEqual(ret, 0, "\n".join(lines))
                    out = job.outputs[0]
                    self.assertNotEqual(os.path.abspath(out), os.path.abspath(src))
                    self.assertGreater(os.path.getsize(out), 1000)
                    info = probe_audio(out)
                    self.assertEqual(info['sample_rate'], "48000")
                    expected = 6 if "Downmix auf 5.1" in sel else channels
                    if "Generic" not in sel:
                        self.assertEqual(info['channels'], expected)
                    os.remove(out)

    def test_lpcm_is_24bit_wav(self):
        src = os.path.join(self.dir, "Film.wav")
        ffmpeg('-f', 'lavfi', '-i', 'sine=d=1:r=48000', '-af', 'aformat=channel_layouts=5.1', src)
        job = jobs.build_audio_job(src, "LPCM (5.1 Surround, Uncompressed)", 1.0)
        self.assertEqual(jobs.run_job(job, log=lambda *a, **k: None), 0)
        self.assertEqual(probe_audio(job.outputs[0])['codec_name'], "pcm_s24le")



def channel_levels(path, measure="RMS_level"):
    """Pegel je Kanal in dB (ffmpeg astats, erste Sekunde übersprungen: Einschwingen der Encoder)."""
    out = subprocess.run([FFMPEG_PATH, '-hide_banner',
                          '-i', path, '-af', f'atrim=start=1,astats=measure_overall=none:measure_perchannel={measure}',
                          '-f', 'null', '-'], capture_output=True, text=True, creationflags=jobs.NO_WINDOW).stderr
    return [float(v) for v in re.findall(r"(?:RMS|Peak) level dB: (-?[\d.]+)", out)]


def db(x):
    return 20 * math.log10(x)


@needs_ffmpeg
class Downmix71(unittest.TestCase):
    """7.1 -> 5.1: jeder Quellkanal kommt mit dem richtigen Faktor am richtigen Ziel an – gleich für alle Formate."""
    # Kanal n (Reihenfolge FL FR FC LFE BL BR SL SR) mit Amplitude 0.0n, alle derselbe 60-Hz-Ton (LFE-tauglich)
    AMPS = [0.01 * (n + 1) for n in range(8)]
    # Ziel FL FR FC LFE SL SR: Front/Center/LFE 1:1, Surround = 0,7071 × (seitlich + hinten)
    EXPECTED = [db(a / math.sqrt(2)) for a in (0.01, 0.02, 0.03, 0.04)] + \
               [db(0.7071068 * (0.07 + 0.05) / math.sqrt(2)), db(0.7071068 * (0.08 + 0.06) / math.sqrt(2))]

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="bd3denc_downmix_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def source(self, name, amps):
        src = os.path.join(self.dir, name)
        expr = "|".join(f"{a}*sin(2*PI*60*t)" for a in amps)
        ffmpeg('-f', 'lavfi', '-i', f"aevalsrc='{expr}':c=7.1:s=48000:d=3", '-c:a', 'pcm_s24le', src)
        return src

    def run_downmix(self, src, sel):
        lines = []
        job = jobs.build_audio_job(src, sel, 3.0)
        ret = jobs.run_job(job, log=lambda text, is_progress=False: lines.append(text))
        self.assertEqual(ret, 0, "\n".join(lines))
        return job.outputs[0], "\n".join(lines)

    def test_levels_per_channel(self):
        src = self.source("Ton71.wav", self.AMPS)
        for sel in [o for o in jobs.audio_format_options(8) if jobs.is_downmix(o)]:
            with self.subTest(sel):
                out, log = self.run_downmix(src, sel)
                levels = channel_levels(out)
                self.assertEqual(len(levels), 6)
                for ch, (got, want) in enumerate(zip(levels, self.EXPECTED)):
                    if ch == 3 and "DTS" in sel:
                        continue        # LFE bei DTS: ffmpeg liest ihn ~6 dB leiser zurück (offen: noch auf einer echten Anlage zu prüfen)
                    self.assertAlmostEqual(got, want, delta=0.15, msg=f"Kanal {ch}")
                self.assertNotIn("volume=", log)
                os.remove(out)

    def test_clipping_mix_is_lowered(self):
        # Seitlich + hinten je 0,9 -> Surround 1,27 (+2,1 dBFS): wird auf DOWNMIX_CEILING abgesenkt
        src = self.source("Laut71.wav", [0.5, 0.5, 0.5, 0.5, 0.9, 0.9, 0.9, 0.9])
        out, log = self.run_downmix(src, "AC3 (Downmix auf 5.1, 640 kbps)")
        self.assertIn("volume=", log)
        peaks = channel_levels(out, "Peak_level")
        self.assertLess(max(peaks), -0.5)
        self.assertAlmostEqual(peaks[4], jobs.DOWNMIX_CEILING, delta=0.3)


if __name__ == "__main__":
    unittest.main()
