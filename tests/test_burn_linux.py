# tests/test_burn_linux.py
"""Brennen unter Linux (v1.31.0): Auswertung der xorriso-Ausgaben, Prüfen gegen das Gerät, Diagnose.

Die Beispielausgaben stammen aus echten Läufen von GNU xorriso 1.5.6 (Pseudo-Laufwerk stdio:) bzw. – für Laufwerk und
Blu-ray-Medium – aus den Formatzeilen im Quelltext (drive_mgt.c). Ist xorriso installiert (oder über
OPENBDAUTH_TEST_XORRISO angegeben), brennt ein Test wirklich: auf ein Pseudo-Laufwerk (Datei) und vergleicht."""

import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from modules.burn import linux, verify
from modules.burn.model import BurnCancelled, BurnError, BurnOptions, Drive, PHASE_VERIFY, PHASE_WRITE

app_instance = QApplication.instance() or QApplication(sys.argv)

DEVICES = """GNU xorriso 1.5.6.pl02 : RockRidge filesystem manipulator, libburnia project.

Beginning to scan for devices ...
Full drive scan done
-----------------------------------------------------------------------------
0  -dev '/dev/sr0' rwrw-- :  'HL-DT-ST' 'BD-RE BP40NS20'
1  -dev '/dev/sr1' rwrw-- :  'HL-DT-ST' 'DVDRAM GH24NSD1'
-----------------------------------------------------------------------------
"""
NO_DRIVES = """Beginning to scan for devices ...
libburn : WARNING : No MMC transport adapter is present. Running on sg-dummy.c.
xorriso : SORRY : No drives found
"""
TOC_BD_RE_USED = """Drive current: -indev '/dev/sr0'
Drive access : shared:readonly
Media current: BD-RE
Media status : is written , is appendable
Media summary: 1 session, 3868896 data blocks, 7556m data, 15.8g free
Drive current: -indev '/dev/sr0'
Drive access : shared:readonly
Drive type   : vendor 'HL-DT-ST' product 'BD-RE BP40NS20' revision 'ML01'
Media current: BD-RE
Media status : is written , is appendable
Media blocks : 3868896 readable , 8350496 writable , 12219392 overall
Write speed  :   8990k ,  2.0xB
Write speed  :  17980k ,  4.0xB
Write speed L:   8990k ,  2.0xB
Write speed H:  17980k ,  4.0xB
"""
TOC_BD_R_BLANK = """Media current: BD-R sequential recording
Media status : is blank
Media blocks : 0 readable , 12219392 writable , 12219392 overall
Write speed  :  26970k ,  6.0xB
"""
TOC_NO_DISC = """Drive current: -indev '/dev/sr0'
Media current: is not recognizable
Media status : is not present
"""
TOC_STDIO_WRITTEN = """Drive current: -indev 'stdio:/tmp/test.iso'
Drive access : shared:readonly
Media current: stdio file, overwriteable
Media status : is written , is closed
Media summary: 1 session, 2304 data blocks, 4608k data,     0 free
Drive type   : vendor 'YOYODYNE' product 'WARP DRIVE' revision 'FX01'
Media current: stdio file, overwriteable
Media status : is written , is closed
Media blocks : 2304 readable , 0 writable , 2304 overall
"""
PROFILES = """Profile      : 0x0008 (CD-ROM)
Profile      : 0x0010 (DVD-ROM)
Profile      : 0x0040 (BD-ROM)
Profile      : 0x0041 (BD-R sequential recording)
Profile      : 0x0043 (BD-RE) (current)
"""
BURN_LINES = [
    "xorriso : NOTE : -blank as_needed: no need for action detected",
    "Beginning to write data track.",
    "xorriso : UPDATE :    6 of  292 MB written (fifo  0%) [buf  50%]",
    "xorriso : UPDATE :  146 of  292 MB written (fifo 99%) [buf  50%]  54.9x.",
    "Writing to '/dev/sr0' completed successfully.",
]


class FakeReport:
    def __init__(self, cancel_after=None):
        self.lines, self.phases, self.shares = [], [], []
        self.cancel_after = cancel_after

    def cancelled(self):
        return self.cancel_after is not None and len(self.shares) >= self.cancel_after

    def phase(self, phase):
        self.phases.append(phase)

    def progress(self, share):
        self.shares.append(share)

    def log(self, text):
        self.lines.append(text)


class TestParsers(unittest.TestCase):
    def test_devices(self):
        drives = linux.parse_devices(DEVICES)
        self.assertEqual([(d.key, d.device, d.name) for d in drives],
                         [("/dev/sr0", "/dev/sr0", "HL-DT-ST BD-RE BP40NS20"),
                          ("/dev/sr1", "/dev/sr1", "HL-DT-ST DVDRAM GH24NSD1")])
        self.assertEqual(linux.parse_devices(NO_DRIVES), [])

    def test_profiles(self):
        self.assertTrue(linux.parse_can_write_bd(PROFILES))
        self.assertFalse(linux.parse_can_write_bd("Profile      : 0x0010 (DVD-ROM)\n"))
        self.assertIsNone(linux.parse_can_write_bd(""))

    def test_bd_re_with_data(self):
        media = linux.parse_media(TOC_BD_RE_USED)
        self.assertTrue(media.present)
        self.assertEqual((media.kind, media.media_class), ("BD-RE", "BD"))
        self.assertFalse(media.blank)
        self.assertTrue(media.needs_erase)
        self.assertEqual(media.capacity_bytes, 12_219_392 * 2048)
        self.assertEqual(media.speeds, ["2x", "4x"])

    def test_blank_bd_r(self):
        media = linux.parse_media(TOC_BD_R_BLANK)
        self.assertEqual(media.kind, "BD-R")
        self.assertTrue(media.blank)
        self.assertFalse(media.is_rewritable)
        self.assertEqual(media.capacity_bytes, 12_219_392 * 2048)
        self.assertEqual(media.speeds, ["6x"])

    def test_no_disc(self):
        self.assertFalse(linux.parse_media(TOC_NO_DISC).present)

    def test_stdio_real_output(self):
        media = linux.parse_media(TOC_STDIO_WRITTEN)
        self.assertTrue(media.present)
        self.assertFalse(media.is_bd)
        self.assertEqual(media.used_blocks, 2304)

    def test_burn_command(self):
        cmd = linux.burn_command("/usr/bin/xorriso", "/dev/sr0", "/x/a.iso", BurnOptions())
        self.assertEqual(cmd, ["/usr/bin/xorriso", "-as", "cdrecord", "-v", "dev=/dev/sr0", "-nopad",
                               "blank=as_needed", "/x/a.iso"])
        cmd = linux.burn_command("xorriso", "/dev/sr0", "/x/a.iso", BurnOptions(speed="4x"))
        self.assertIn("speed=4b", cmd)              # b = Blu-ray-Einheiten, nicht CD

    def test_tracker(self):
        t = linux.XorrisoTracker()
        kinds = [t.feed(line) for line in BURN_LINES]
        self.assertEqual(kinds[1], "phase")
        self.assertEqual(t.phase, PHASE_WRITE)
        self.assertEqual(kinds[3], "progress")
        self.assertTrue(t.success)
        self.assertEqual(t.progress, 1.0)
        t2 = linux.XorrisoTracker()
        t2.feed("xorriso : UPDATE :  146 of  292 MB written (fifo 99%) [buf  50%]  54.9x.")
        self.assertAlmostEqual(t2.progress, 0.5)
        self.assertEqual(t2.feed("xorriso : FAILURE : Could not open data source '/x.iso' : No such file"), "error")
        self.assertIn("Could not open data source", t2.errors[0])
        self.assertFalse(t2.success)

    def test_formatting_counts_as_erase(self):
        t = linux.XorrisoTracker()
        t.feed("xorriso : UPDATE : Formatting  ( 12.5% done in 15 seconds )")
        self.assertEqual(t.phase, "erase")
        self.assertAlmostEqual(t.progress, 0.125)

    def test_mount_points(self):
        mounts = ("/dev/sda1 / ext4 rw 0 0\n"
                  "/dev/sr0 /media/anna/D4A\\040DISC udf ro,nosuid 0 0\n")
        self.assertEqual(linux.mount_points("/dev/sr0", mounts), ["/media/anna/D4A DISC"])
        self.assertEqual(linux.mount_points("/dev/sr1", mounts), [])


class TestVerify(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="verify_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.iso = os.path.join(self.tmp, "a.iso")
        with open(self.iso, "wb") as f:
            f.write(os.urandom(2048 * 3000))

    def copy(self, change_at=None, extra=0) -> str:
        disc = os.path.join(self.tmp, "disc.img")
        with open(self.iso, "rb") as f:
            data = bytearray(f.read())
        if change_at is not None:
            data[change_at] ^= 0xFF
        with open(disc, "wb") as f:
            f.write(data + b"\0" * extra)
        return disc

    def test_identical_even_with_more_on_disc(self):
        report = FakeReport()
        self.assertTrue(verify.compare_with_device(self.copy(extra=2048 * 10), self.iso, report, size_wait=0))
        self.assertEqual(report.shares[-1], 1.0)

    def test_mismatch_names_sector(self):
        with self.assertRaises(BurnError) as ctx:
            verify.compare_with_device(self.copy(change_at=2048 * 2500 + 7), self.iso, FakeReport(), size_wait=0)
        self.assertEqual(ctx.exception.phase, PHASE_VERIFY)
        self.assertIn("2500", str(ctx.exception))

    def test_short_device_is_not_verifiable(self):
        disc = os.path.join(self.tmp, "short.img")
        with open(disc, "wb") as f:
            f.write(b"\0" * 2048)
        report = FakeReport()
        self.assertFalse(verify.compare_with_device(disc, self.iso, report, size_wait=0))
        self.assertTrue(report.lines)

    def test_cancel(self):
        with self.assertRaises(BurnCancelled):
            verify.compare_with_device(self.copy(), self.iso, FakeReport(cancel_after=0), size_wait=0)

    def test_reload_makes_the_new_size_visible(self):
        """Nach dem Brennen meldet Linux die Disc zu klein; nach Auswerfen und Einziehen stimmt die Größe."""
        disc = os.path.join(self.tmp, "disc.img")
        with open(disc, "wb") as f:
            f.write(b"\0" * 2048)                 # wie die 1 073 741 312 Byte des Kernels: kleiner als die ISO
        calls = []

        def reload():
            calls.append(1)
            shutil.copy(self.iso, disc)
            return True

        report = FakeReport()
        self.assertTrue(verify.compare_with_device(disc, self.iso, report, size_wait=5, reload=reload, reload_after=0))
        self.assertEqual(calls, [1])
        self.assertEqual(report.shares[-1], 1.0)

    def test_failed_reload_is_reported_and_tried_once(self):
        disc = os.path.join(self.tmp, "short.img")
        with open(disc, "wb") as f:
            f.write(b"\0" * 2048)
        calls = []
        report = FakeReport()
        self.assertFalse(verify.compare_with_device(disc, self.iso, report, size_wait=0,
                                                    reload=lambda: calls.append(1) or False, reload_after=0))
        self.assertEqual(calls, [1])
        self.assertEqual(len(report.lines), 3)      # neu einlesen, gescheitert, nicht prüfbar

    def _reload(self, which, codes):
        import subprocess
        backend = linux.LinuxBackend.__new__(linux.LinuxBackend)
        backend._xorriso = "/usr/bin/xorriso"
        results = iter(subprocess.CompletedProcess([], code, "", "eject: tray close failed") for code in codes)
        with mock.patch.object(linux, "mount_points", return_value=[]), \
                mock.patch.object(linux.shutil, "which", return_value=which), \
                mock.patch.object(linux, "_run", side_effect=lambda cmd: next(results)) as run:
            ok = backend._reload(Drive(key="/dev/sr0", name="ASUS", device="/dev/sr0"), FakeReport())
        return ok, [c.args[0] for c in run.call_args_list]

    def test_reload_ejects_and_closes_the_tray(self):
        ok, cmds = self._reload("/usr/bin/eject", [0, 0])
        self.assertTrue(ok)
        self.assertEqual(cmds, [["/usr/bin/eject", "/dev/sr0"], ["/usr/bin/eject", "-t", "/dev/sr0"]])

    def test_reload_without_eject_uses_xorriso_and_reports_failure(self):
        ok, cmds = self._reload(None, [0, 1])
        self.assertFalse(ok)
        self.assertEqual(cmds, [["/usr/bin/xorriso", "-outdev", "/dev/sr0", "-eject", "all"],
                                ["/usr/bin/xorriso", "-outdev", "/dev/sr0", "-toc"]])


class TestEjectAndMountedDrive(unittest.TestCase):
    """Rückmeldung des Linux-Testers mit 1.50.0-beta.2 (2026-12-07): Nach erfolgreicher Prüfung blieb die Disc drin,
    im Protokoll stand nichts vom Auswerfen, und der Brenner fehlte in der Auswahl, bis das Programm neu startete.
    Vermutete Ursache: Der Desktop hatte die Disc eingehängt."""

    def setUp(self):
        self.backend = linux.LinuxBackend.__new__(linux.LinuxBackend)
        self.backend._xorriso = "/usr/bin/xorriso"
        self.drive = Drive(key="/dev/sr0", name="ASUS", device="/dev/sr0")

    def _eject(self, which, codes, mounted=()):
        import subprocess
        results = iter(subprocess.CompletedProcess([], code, "", "eject: unable to eject") for code in codes)
        report = FakeReport()
        with mock.patch.object(linux, "mount_points", return_value=list(mounted)), \
                mock.patch.object(linux.shutil, "which", side_effect=lambda name: which.get(name)), \
                mock.patch.object(linux, "_run", side_effect=lambda cmd: next(results)) as run:
            ok = self.backend.eject(self.drive, report=report)
        return ok, [c.args[0] for c in run.call_args_list], report.lines

    def test_unmounts_first_and_logs_the_command(self):
        ok, cmds, lines = self._eject({"udisksctl": "/usr/bin/udisksctl", "eject": "/usr/bin/eject"}, [0, 0],
                                      mounted=["/media/anna/DISC"])
        self.assertTrue(ok)
        self.assertEqual(cmds, [["udisksctl", "unmount", "-b", "/dev/sr0"], ["/usr/bin/eject", "/dev/sr0"]])
        self.assertIn("umount /media/anna/DISC", lines)
        self.assertIn("$ /usr/bin/eject /dev/sr0", lines)

    def test_falls_back_to_xorriso_and_logs_the_error(self):
        ok, cmds, lines = self._eject({"eject": "/usr/bin/eject"}, [1, 0])
        self.assertTrue(ok)
        self.assertEqual(cmds[1], ["/usr/bin/xorriso", "-outdev", "/dev/sr0", "-eject", "all"])
        self.assertIn("eject: unable to eject", lines)

    def test_failure_is_reported_not_raised(self):
        ok, cmds, lines = self._eject({}, [1])
        self.assertFalse(ok)
        self.assertEqual(cmds, [["/usr/bin/xorriso", "-outdev", "/dev/sr0", "-eject", "all"]])
        self.assertEqual(lines[-1], "eject: unable to eject")

    def test_eject_without_report_still_works(self):
        import subprocess
        with mock.patch.object(linux, "mount_points", return_value=[]), \
                mock.patch.object(linux.shutil, "which", return_value=None), \
                mock.patch.object(linux, "_run", return_value=subprocess.CompletedProcess([], 0, "", "")):
            self.assertTrue(self.backend.eject(self.drive))

    def _sysfs(self):
        root = tempfile.mkdtemp(prefix="sysblock_")
        self.addCleanup(shutil.rmtree, root, True)
        for name, vendor, model in (("sr0", "HL-DT-ST", "BD-RE BP40NS20"), ("sr1", "ASUS", "BW-16D1HT")):
            os.makedirs(os.path.join(root, name, "device"))
            for field, value in (("vendor", vendor + "  \n"), ("model", model + "\n")):
                with open(os.path.join(root, name, "device", field), "w") as f:
                    f.write(value)
        os.makedirs(os.path.join(root, "sda"))
        return root

    def test_sysfs_drives(self):
        root = self._sysfs()
        self.assertEqual(linux.sysfs_drives(root), [("/dev/sr0", "HL-DT-ST BD-RE BP40NS20"),
                                                    ("/dev/sr1", "ASUS BW-16D1HT")])
        self.assertEqual(linux.sysfs_drives(os.path.join(root, "fehlt")), [])

    def test_mounted_drive_missing_from_xorriso_is_listed(self):
        root = self._sysfs()
        only_sr0 = DEVICES.replace("1  -dev '/dev/sr1' rwrw-- :  'HL-DT-ST' 'DVDRAM GH24NSD1'\n", "")
        self.backend._x = lambda *args, **kw: only_sr0 if args == ("-devices",) else PROFILES
        mounted = {"/dev/sr1": ["/media/anna/DISC"]}
        real = linux.sysfs_drives
        with mock.patch.object(linux, "sysfs_drives", side_effect=lambda: real(root)), \
                mock.patch.object(linux, "mount_points", side_effect=lambda dev: mounted.get(dev, [])):
            drives = self.backend.list_drives()
        self.assertEqual([(d.device, d.name) for d in drives],
                         [("/dev/sr0", "HL-DT-ST BD-RE BP40NS20"), ("/dev/sr1", "ASUS BW-16D1HT")])
        self.assertTrue(drives[1].can_write_bd)
        mounted.clear()                         # nicht eingehängt und von xorriso nicht gelistet: z. B. keine Rechte
        with mock.patch.object(linux, "sysfs_drives", side_effect=lambda: real(root)), \
                mock.patch.object(linux, "mount_points", side_effect=lambda dev: mounted.get(dev, [])):
            self.assertEqual([d.device for d in self.backend.list_drives()], ["/dev/sr0"])


class TestWriteSpeeds(unittest.TestCase):
    """Schreibstufen nennt xorriso nur für das Ausgabelaufwerk (Protokolle des Testers bis 1.50.0-beta.7)."""

    def setUp(self):
        self.backend = linux.LinuxBackend()
        self.backend._xorriso = "xorriso"
        self.calls = []

    def answer(self, toc):
        read_only = re.sub(r"^Write speed.*\n", "", toc, flags=re.M) + "Read speed   :  26976k ,  6.0xB\n"

        def fake(*args, **kw):
            self.calls.append(args)
            return toc if "-outdev" in args else read_only
        self.backend._x = fake
        return self.backend.media_info(Drive(key="/dev/sr0", name="ASUS", device="/dev/sr0"))

    def test_asked_as_output_drive(self):
        self.assertEqual(self.answer(TOC_BD_R_BLANK).speeds, ["6x"])
        self.assertEqual(self.answer(TOC_BD_RE_USED).speeds, ["2x", "4x"])
        for args in self.calls:
            self.assertIn("shared:readonly", args)          # die Abfrage darf nie schreiben

    def test_written_disc_is_not_asked(self):
        media = self.answer("Media current: BD-ROM\nMedia status : is written , is closed\n"
                            "Media blocks : 48183616 readable , 0 writable , 48183616 overall\n")
        self.assertEqual(media.speeds, [])
        self.assertEqual(len(self.calls), 1)

    def test_failed_speed_query_keeps_the_media(self):
        def fake(*args, **kw):
            if "-outdev" in args:
                raise linux.subprocess.TimeoutExpired("xorriso", 60)
            return TOC_BD_R_BLANK
        self.backend._x = fake
        self.assertTrue(self.backend.media_info(Drive(key="x", name="x", device="/dev/sr0")).blank)


class TestJobLogsEject(unittest.TestCase):
    def test_eject_phase_and_commands_are_in_the_log(self):
        from modules.burn.fake import FakeBackend
        from modules.burn.job import BurnRun
        from modules.burn.model import PHASE_EJECT

        class Backend(FakeBackend):
            def eject(self, drive, report=None):
                report.log("$ eject /dev/sr0")
                return super().eject(drive, report)

        backend = Backend()
        run = BurnRun(backend, Drive(key="/dev/sr0", name="ASUS", device="/dev/sr0"), "/x/a.iso", BurnOptions(),
                      True, start=False)
        run._run()
        lines = run.take_log()
        self.assertTrue(run.outcome.ejected)
        self.assertEqual(run.current_phase, PHASE_EJECT)
        self.assertIn("$ eject /dev/sr0", lines)
        from core.translations import tr
        self.assertIn(tr("burn_phase_eject", "de"), lines)


def _xorriso_for_tests():
    return os.environ.get("OPENBDAUTH_TEST_XORRISO") or shutil.which("xorriso")


@unittest.skipUnless(_xorriso_for_tests(), "xorriso nicht installiert")
class TestRealXorriso(unittest.TestCase):
    """Echter Brennvorgang auf ein Pseudo-Laufwerk (Datei): Befehl, Fortschritt, 1:1-Ergebnis, Abbruch, Fehler."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="xorriso_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.backend = linux.LinuxBackend()
        self.backend._xorriso = _xorriso_for_tests()
        self.iso = os.path.join(self.tmp, "a.iso")
        with open(self.iso, "wb") as f:
            f.write(os.urandom(2048 * 40000))       # 80 MB, ganze Sektoren wie jede ISO
        self.out = os.path.join(self.tmp, "disc.img")
        self.drive = Drive(key="stdio", name="Pseudo", device=f"stdio:{self.out}")

    def test_burn_is_byte_identical_and_verified_against_file(self):
        report = FakeReport()
        result = self.backend.burn(self.drive, self.iso, BurnOptions(), report)
        self.assertFalse(result.verified)
        self.assertIn(PHASE_WRITE, report.phases)
        self.assertEqual(report.shares[-1], 1.0)
        with open(self.iso, "rb") as a, open(self.out, "rb") as b:
            self.assertEqual(a.read(), b.read())
        self.assertTrue(verify.compare_with_device(self.out, self.iso, FakeReport(), size_wait=0))

    def test_media_info_of_written_pseudo_disc(self):
        self.backend.burn(self.drive, self.iso, BurnOptions(), FakeReport())
        media = self.backend.media_info(self.drive)
        self.assertTrue(media.present)
        self.assertEqual(media.used_blocks, 40000)

    def test_missing_iso_is_a_burn_error(self):
        with self.assertRaises(BurnError) as ctx:
            self.backend.burn(self.drive, os.path.join(self.tmp, "fehlt.iso"), BurnOptions(), FakeReport())
        self.assertIn("Could not open data source", str(ctx.exception))

    def test_no_drives_here(self):
        self.assertEqual(linux.parse_devices(self.backend._x("-devices")), [])


class TestLinuxInApp(unittest.TestCase):
    def test_backend_selected_on_linux(self):
        from modules.burn import get_backend
        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(linux, "xorriso_path", return_value="/usr/bin/xorriso"):
            backend = get_backend()
        self.assertIsInstance(backend, linux.LinuxBackend)
        self.assertIsNone(backend.unavailable_reason())

    def test_missing_xorriso_explains_install(self):
        from gui.burn.page import BurnPage
        from core.translations import tr
        with mock.patch.object(linux, "xorriso_path", return_value=None):
            page = BurnPage(backend=linux.LinuxBackend(), persist=False)
        self.assertFalse(page.usable)
        self.assertFalse(page.lbl_unavailable.isHidden())
        self.assertIn("apt install xorriso", page.lbl_unavailable.text())
        self.assertFalse(page.act_burn.isEnabled())
        self.assertIn(tr("burn_linux_no_xorriso", "de")[:20], page.diagnosis_text())

    def test_no_drive_hint_and_diagnosis(self):
        from gui.burn.page import BurnPage
        backend = linux.LinuxBackend()
        backend._xorriso = "/usr/bin/xorriso"
        backend.list_drives = lambda: []
        backend.diagnose = lambda: "$ xorriso -devices\nxorriso : SORRY : No drives found"
        page = BurnPage(backend=backend, persist=False)
        page.refresh_devices(sync=True)
        self.assertIn("cdrom", page.lbl_media.text())
        page._log("Testzeile")
        text = page.diagnosis_text()
        for part in ("linux-xorriso", "No drives found", "Testzeile", "System:"):
            self.assertIn(part, text)
        page.copy_diagnosis()
        self.assertIn("No drives found", QApplication.clipboard().text())

    def test_wanted_but_impossible_verify_is_reported(self):
        from gui.burn.page import BurnPage
        from modules.burn.job import BurnOutcome
        page = BurnPage(backend=None, persist=False)
        state, text = page._outcome_text(BurnOutcome(ok=True, verified=False), wanted_verify=True)
        self.assertEqual(state, "ok")
        self.assertIn("nicht geprüft", text)


if __name__ == "__main__":
    unittest.main()
