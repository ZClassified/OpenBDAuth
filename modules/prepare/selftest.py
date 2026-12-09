# modules/prepare/selftest.py
"""
Selbsttest des fertigen Pakets (v1.25.1): OpenBDAuth.exe --selbsttest <Ergebnisdatei>

Prüft ohne Fenster genau den Weg, den Vorbereiten im Paket nimmt: Kindprozess über multiprocessing (im Paket startet
dieselbe EXE noch einmal), mitgeliefertes ffmpeg mit x264 und x265 (10 Bit), je ein kurzer 2D-, 3D- und
Ultra-HD-Auftrag über run_task (Zwischenordner, MVC-Rewriter, Paarprüfung, x265 mit Prüfung durch hevctools,
Verschieben). tools/build_release.py ruft ihn nach jedem Build auf; schlägt er fehl, entsteht kein Paket – also auch
keins, dessen ffmpeg keine UHD-Aufträge kodieren kann.
Ergebnis als JSON: {"ok": bool, "result": {...}, "error": str}.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

TIMEOUT_SECONDS = 300


# Je Auftrag: Testbild, Quelldatei, wie ffmpeg die Quelle schreibt, Disc-Typ
H264_SOURCE = ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast"]
# UHD: 10 Bit mit Farbkennzeichnung wie aus dem Schnittprogramm; 1080p und kurz, damit x265 nur Sekunden braucht
PRORES_SOURCE = ["-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                 "-pix_fmt", "yuv422p10le", "-c:v", "prores_ks", "-profile:v", "2"]
SOURCES = {
    "2d": ("testsrc2=s=1280x720:r=24:d=1", "selbsttest_2d.mp4", H264_SOURCE, "bluray"),
    "3d": ("testsrc2=s=1920x2160:r=24000/1001:d=1", "selbsttest_3d.mp4", H264_SOURCE, "bluray"),
    "uhd": ("testsrc2=s=1920x1080:r=24000/1001:d=0.5", "selbsttest_uhd.mov", PRORES_SOURCE, "uhd"),
}
EXPECTED = {"2d": ["selbsttest_2d.264"], "3d": ["selbsttest_3d_3D.264", "selbsttest_3d_3D.mvc"],
            "uhd": ["selbsttest_uhd_1080p.hevc"]}


def child_check(progress=None) -> dict:
    """Läuft im Kindprozess: kurze 2D-, 3D- und UHD-Aufträge mit den mitgelieferten Werkzeugen."""
    from modules.prepare import jobs, tasks, use_bundled_tools, uhd
    from modules.prepare.runner import run_task
    use_bundled_tools()
    result = {"ffmpeg": jobs.tool("ffmpeg"), "libx264": jobs.ffmpeg_has_libx264(),
              "libx265_10bit": jobs.ffmpeg_has_libx265_10bit()}
    from core.update_check import tls_context      # Hinweis auf neue Versionen: im Paket fehlte sonst unbemerkt TLS
    result["tls"] = bool(tls_context().cert_store_stats()["x509_ca"])
    work = tempfile.mkdtemp(prefix="openbdauth_selftest_")
    try:
        for n, (kind, (graph, name, encode, disc_type)) in enumerate(SOURCES.items(), start=1):
            src = os.path.join(work, name)
            subprocess.run([jobs.tool("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i", graph, *encode, src],
                           check=True, creationflags=jobs.NO_WINDOW)
            task = tasks.create_task(src, disc_type=disc_type)
            if kind == "uhd":
                task.uhd_mode = uhd.MODE_FAST        # ein Durchlauf genügt für den Nachweis
            log = []
            outputs = run_task(task, progress=lambda share: None,
                               log=lambda text, is_progress=False: log.append(text), cancelled=lambda: False)
            result[kind] = [os.path.basename(p) for p in outputs or []]
            if not outputs:
                result[f"{kind}_log"] = log[-8:]     # was schiefging, im Bericht des Builds
            if progress:
                progress(n / len(SOURCES))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return result


def run(out_path: str) -> int:
    """Startet child_check in einem eigenen Prozess (wie Vorbereiten) und schreibt das Ergebnis nach out_path."""
    from modules.prepare.background import BackgroundTask
    report = {"ok": False, "result": None, "error": ""}
    try:
        task = BackgroundTask(child_check)
        end = time.time() + TIMEOUT_SECONDS
        while not task.poll():
            if time.time() > end:
                task.cancel()
                report["error"] = "Zeitüberschreitung"
                break
            time.sleep(0.1)
        if task.finished and not report["error"]:
            report["result"], report["error"] = task.result, task.error or ""
            result = task.result or {}
            report["ok"] = bool(not task.error and result.get("libx264") and result.get("libx265_10bit")
                                and result.get("tls")
                                and all(result.get(kind) == names for kind, names in EXPECTED.items()))
    except Exception as e:      # alles ins Ergebnis, das Paket hat keine Konsole
        report["error"] = f"{type(e).__name__}: {e}"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    return 0 if report["ok"] else 1


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    index = argv.index("--selbsttest")
    out_path = argv[index + 1] if len(argv) > index + 1 else os.path.join(tempfile.gettempdir(),
                                                                          "openbdauth_selbsttest.json")
    return run(out_path)
