# OpenBDAuth

[![English](https://img.shields.io/badge/lang-English-1F6FEB)](README.md)
[![Deutsch](https://img.shields.io/badge/lang-Deutsch-lightgrey)](README.de.md)

[![Version 1.52.0-beta.1](https://img.shields.io/badge/Version-1.52.0--beta.1-orange)](CHANGELOG.md)
[![Platform Windows | Linux | macOS](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-0078D6)](#platforms)
[![Download](https://img.shields.io/badge/Download-Releases-2EA44F)](../../releases/latest)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License Apache 2.0 + Commons Clause](https://img.shields.io/badge/License-Apache%202.0%20%2B%20Commons%20Clause-007EC6)](LICENSE)

[![GUI: desktop app](https://img.shields.io/badge/GUI-desktop%20app-2EA44F)](#features)
[![Blu-ray 2D + 3D (MVC)](https://img.shields.io/badge/Blu--ray-2D%20%2B%203D%20%28MVC%29-2EA44F)](#features)
[![Ultra HD Blu-ray: 4K · HDR10](https://img.shields.io/badge/Ultra%20HD%20Blu--ray-4K%20%C2%B7%20HDR10-2EA44F)](#ultra-hd-blu-ray)
[![Menus: HDMV, freely designed](https://img.shields.io/badge/Menus-HDMV%2C%20freely%20designed-2EA44F)](#features)
[![Surround 5.1 & 7.1](https://img.shields.io/badge/Surround-5.1%20%26%207.1-2EA44F)](#formats)
[![HD audio: TrueHD · DTS-HD passthrough](https://img.shields.io/badge/HD%20audio-TrueHD%20%C2%B7%20DTS--HD%20passthrough-2EA44F)](#formats)
[![Encoder built in](https://img.shields.io/badge/Encoder-built%20in-2EA44F)](#features)
[![Disc simulator built in](https://img.shields.io/badge/Disc%20simulator-built%20in-2EA44F)](#check-a-disc)
[![Output BDMV + ISO](https://img.shields.io/badge/Output-BDMV%20%2B%20ISO-2EA44F)](#features)

**OpenBDAuth** is a free Blu-ray authoring tool. It turns your own footage into **2D and 3D Blu-rays (MVC)** and **Ultra HD Blu-rays (4K, SDR and HDR10)** with **real HDMV menus** – arrow-key navigation, multiple menu pages, chapter, audio and subtitle menus – as a BDMV folder or a ready-to-burn ISO. A built-in encoder prepares any source material (MP4, MOV, MKV, 3D as Full-TAB/SBS) for Blu-ray.

Everything happens in a graphical interface: the disc is built as a node graph, menu buttons are placed directly in the viewer. The interface is available in English and German.

![OpenBDAuth main window: audio menu in the viewer above, the disc as a node graph below, inspector on the right](docs/screenshots/main-window.jpg)

*Disc workspace: menu designer with guide lines and target badges, node graph with frames, inspector (German interface).*

![Disc simulator: audio menu of the finished disc, virtual remote and navigation log](docs/screenshots/simulator.jpg)

*Disc simulator: click through the disc with a virtual remote before burning.*

## Status

OpenBDAuth is developed by one person and tested on the hardware at hand:

- **Players:** Sony UBP-X700, Sony BDP-S4200, PlayStation 3 and a Panasonic DMP-BDT111EG (2D, 3D, menus, chapters, audio and subtitle selection – details in **[HARDWARE_TESTS.md](HARDWARE_TESTS.md)**, German). A user has also confirmed menus and subtitles on a Samsung BD-E5300. Other players may behave differently; the HDMV standard leaves room for interpretation.
- **Ultra HD Blu-ray:** new in 1.50. Home-burned discs (BD-25) played on the Sony UBP-X700 in SDR and HDR10, and for a tester on an LG UP970; the tester has also burned and played a BD-50. The tester has also burned and verified a full 100 GB disc (BDXL): burned at 8× it stuttered at the end, burned at 2× it played cleanly. So burn BD-R XL at 2×.
- **Burning:** confirmed on Windows and macOS with an HL-DT-ST BP40NS20 (BD-RE), on Windows also with a MATSHITA BD-MLT UJ272 S, and on Linux by a tester with an ASUS BW-16D1HT, including verification after burning.
- **Software players** such as VLC support Blu-ray menus only partly. Kodi or a hardware player give a more reliable picture.

Before burning many discs, test one on your player – a BD-RE is ideal for that. Feedback with your player model is very welcome.

---

## Features

### Three workspaces

- **Prepare** – turns any material into disc-ready files:
  - 2D video (H.264, Blu-ray compliant; 720p/1080, 1080i and SD in 576i/480i with the fields preserved, 25p as PsF, 30/60 fps adjusted to 29.97/59.94)
  - Ultra HD video (10-bit HEVC, 2160p or 1080p, SDR and HDR10), see [Ultra HD Blu-ray](#ultra-hd-blu-ray)
  - 3D video from Full-TAB (1920 × 2160) or Full-SBS (3840 × 1080) as MVC (`.264` + `.mvc`), with its own cross-platform MVC path
  - Audio (AC-3, DTS, LPCM; passed through 1:1 where possible)
  - Queue: drop everything in, set options per file, let it run overnight; fill gauge for BD-25/BD-50, for Ultra HD also BD-100
  - Results only go onto the disc on request ("Add to film node")
- **Disc** – builds the Blu-ray as a node graph:
  - Start, film and menu nodes; a connection is a jump (button → film, end of film → menu, film → film)
  - The viewer is the menu designer: place buttons freely, guide lines, spacing and alignment snapping, title-safe frame; remote-control mode to try it out
  - Menu design: the look comes from your own background per menu – an image or video, optionally with music, made in your design or editing software. OpenBDAuth places the buttons on top: as text buttons with their own colors for normal, selected and activated, or as a plain highlight (line, circle, triangle) when the label is already part of the background
  - Chapter and language menus in one step, created from the film's chapters, audio and subtitle tracks with buttons, pages and navigation already wired. Afterwards they are ordinary menus you edit freely; there are no design templates and no ties to a preset
  - 3D films can optionally start in 2D ("Play 2D")
  - Check before export, with a hint when audio, subtitles or chapters don't fit the length of the film, and a **disc simulator**: click through the project or a finished disc with a virtual remote, without burning
- **Burn** – writes a finished ISO 1:1 to Blu-ray (Windows, macOS and Linux):
  - as often as you like, without rebuilding; recently used ISOs, up to 10 copies
  - BD-R and BD-RE (erased when needed), optional verification after burning, ejected only after success

### The resulting Blu-ray

- **HDMV menus** (Interactive Graphics, preloaded menu stream), page changes without loading pauses, buttons with normal / selected / activated states
- **Chapters, audio and subtitles** from the menu; a track chosen during the film is kept for the next start. For each film you can set which audio and subtitle track it starts with. “Next chapter” in the last chapter leads to the end of the film and on to the next film or the menu
- **3D (MVC)** with SSIF interleaving; switches to 3D only on 3D-capable players, on 2D TVs the film plays in 2D
- **ISO** with its own UDF 2.50 engine (large files, 3D interleaving)
- **Disc title** shown on the player instead of "BD-RE"
- Bundled fonts (Liberation Sans, Noto Sans) for buttons and subtitles

### Ultra HD Blu-ray

You choose whether a project becomes a Blu-ray or an Ultra HD Blu-ray when you create it; you can change it later via the format in the top bar. An Ultra HD Blu-ray plays **only on UHD players**, including its HD films, and cannot contain 3D.

- **Video:** HEVC (Main 10) in 2160p or 1080p at 23.976 / 24 / 25 / 50 / 59.94 fps, in SDR (BT.709, BT.2020) or HDR10
- **Encoder:** x265 with fixed data rates (2160p: 25 to 60 Mbit/s). OpenBDAuth shows how much film fits on the disc and checks every result. Finished HEVC streams are used without re-encoding and checked as well
- **Menus, chapters, audio and subtitles** work as on Blu-ray. On HDR10 discs, OpenBDAuth converts menus and `.srt` subtitles to HDR so they are not glaringly bright; the brightness is adjustable. Finished `.sup` subtitles stay unchanged and can look very bright over HDR
- **Disc sizes:** BD-25, BD-50 and BD-100. BD-100 needs a burner with BDXL support
- **Not supported:** Dolby Vision, HDR10+ and HLG. The dynamic range and color space of films are not converted

### New versions

At startup, OpenBDAuth asks GitHub at most once a day whether a newer version is available and shows a notice on the start screen. Nothing is downloaded or installed, and no information about you or your projects is sent; as with any web request, GitHub sees your IP address. You can switch this off in the About window (click the logo at the top left).

### Formats

| Type | Disc side (direct) | Prepare (converted) |
|---|---|---|
| Video | H.264 elementary stream (`.264`), `.m2ts`/`.mts` (video only, e.g. from an AVCHD camcorder) | anything ffmpeg reads (MP4, MOV, MKV, …) |
| Ultra HD video | HEVC elementary stream (`.hevc`, Main 10) | 10- or 12-bit video with correct color tags, ideally ProRes 422 or DNxHR HQX; 3840 × 2160, for 1080p also 1920 × 1080 |
| 3D | `.264` + `.mvc` (23.976 / 24 fps) | Full-TAB 1920 × 2160 or Full-SBS 3840 × 1080, 23.976 / 24 fps |
| Audio | AC-3, E-AC-3, DTS / DTS-HD, Dolby TrueHD, WAV (LPCM) | WAV, FLAC and other audio files (e.g. MP3, AAC); stereo, 5.1 and 7.1 |
| Subtitles | `.srt` (own renderer, selectable position), `.sup` (PGS) | – |
| Chapters | DaVinci Resolve marker EDL (`.edl`) | – |

Dolby TrueHD and DTS-HD tracks are passed through to the disc unchanged; OpenBDAuth does not encode them itself. Dolby Atmos and DTS:X inside such tracks are carried along as well, but have not been tested on hardware yet.

Prepare deliberately does not take the audio from a video file: a video only yields the picture. Provide the audio as a separate file in good quality (ideally WAV from your editing software), so a heavily compressed track does not end up on the disc by accident.

---

## Installation

### Platforms

Ready-to-run packages are on the **[Releases page](../../releases/latest)**. They contain everything OpenBDAuth needs (Python, Qt, ffmpeg, ffprobe, tsMuxeR); nothing else has to be installed.

| System | File | Requirements |
|---|---|---|
| Windows | `OpenBDAuth-<version>-windows-installer.exe` or `OpenBDAuth-<version>-windows-portable.zip` | Windows 10 or 11, 64-bit |
| Linux | `OpenBDAuth-<version>-linux.tar.gz` | x86-64 with glibc 2.35 or newer: Ubuntu 22.04, Debian 12, Fedora 36, Linux Mint 21 or newer |
| macOS | `OpenBDAuth-<version>-macos.dmg` | Apple Silicon (M1 or newer), macOS 13 or newer – Intel Macs are not supported |

The packages are not signed with a commercial certificate yet, so Windows and macOS ask once before the first start (see below).

### Windows

- **Installer:** run `OpenBDAuth-<version>-windows-installer.exe`. It installs for your user without admin rights (optionally for all users) and adds a Start menu entry; uninstall via Settings → Apps.
- **Portable:** unzip `OpenBDAuth-<version>-windows-portable.zip` anywhere and start `OpenBDAuth.exe`. To remove it, delete the folder.
- **First start:** if SmartScreen shows "Windows protected your PC", click **More info** → **Run anyway**.

### Linux

```bash
tar xzf OpenBDAuth-<version>-linux.tar.gz
./OpenBDAuth/OpenBDAuth
```

Nothing is installed; to remove it, delete the folder.

**Burning on Linux** needs `xorriso` from the system and access to the drive:

```bash
sudo apt install xorriso            # Ubuntu, Debian, Mint (Fedora: dnf install xorriso, Arch: pacman -S libisoburn)
sudo usermod -aG cdrom $USER        # Arch/Fedora: group optical; then log out and back in
```

Opening ISOs in the simulator uses `udisksctl` (present on desktops).

### macOS

1. Open the `.dmg` and drag **OpenBDAuth** onto **Applications**.
2. **First start:** macOS reports that it cannot verify OpenBDAuth. Click **Done**, open **System Settings → Privacy & Security**, scroll down and click **Open Anyway** next to OpenBDAuth, then confirm. This is only needed once.
3. If macOS says the app "is damaged and can't be opened", run this once in Terminal:

   ```bash
   xattr -dr com.apple.quarantine /Applications/OpenBDAuth.app
   ```

### From source

Requirements: Python 3.10 or newer.

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python tools/fetch_tools.py      # ffmpeg, ffprobe and tsMuxeR into tools/<platform>/ (Windows, Linux, macOS)
python main.py                   # or Start_OpenBDAuth.bat
```

Without `tools/<platform>/`, OpenBDAuth looks for ffmpeg, ffprobe and tsMuxeR in the PATH. `python tools/build_release.py` builds a package for the current system and checks it afterwards (`OpenBDAuth.exe --selbsttest`); on Windows with [Inno Setup 6](https://jrsoftware.org/isinfo.php) installed, also the installer. On GitHub, the workflows "Windows-Paket", "Linux-Paket" and "macOS-Paket" build the packages (Actions → workflow → "Run workflow").

---

## Typical workflow

1. **Choose the format:** Blu-ray or Ultra HD Blu-ray.
2. **Prepare:** drop in films, extras and audio tracks, set options per file (2D/3D, bitrate, audio), **Start**.
3. **Add:** move finished files into film nodes with one click (or pick "New film node …" as the target beforehand).
4. **Disc:** create and design menus, add chapter and language menus via the suggestions in the graph, drag subtitles and chapters onto the film node.
5. **Simulate disc** and click through it with the remote.
6. **Create disc** (folder or ISO), write it to Blu-ray under **Burn**, test on the player.

## Check a disc

```bash
python tools/simulate_disc.py <ISO | disc or BDMV folder>          # report for 3D and 2D TVs
python tools/simulate_disc.py <…> --struktur                       # all buttons and MovieObjects in plain text
python tools/simulate_disc.py <…> --fenster                        # click through in the simulator window
```

The disc simulator replays the navigation of the finished disc according to BD-ROM Part 3 and libbluray, presses every button on every page, plays every film to the end and reports errors, warnings and notes together with the path that leads there.

## Tests

```bash
python -m unittest discover tests     # or: python -m pytest tests
```

Some tests need ffmpeg with libx264 and libx265, and tsMuxeR (skipped otherwise). The click test of the Windows interface only runs with `OPENBDAUTH_GUI_SMOKE=1`.

---

## Documentation

Most documentation files are currently in German.

| File | Content |
|---|---|
| [CHANGELOG.md](CHANGELOG.md) | all versions and their changes |
| [HARDWARE_TESTS.md](HARDWARE_TESTS.md) | burn tests per version, player and TV |
| [docs/mvc/](docs/mvc/README.md) | own MVC encoder for Blu-ray 3D: background, phases, measurements |
| [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) | bundled third-party components and their licenses |
| [NOTICE](NOTICE) | copyright and attribution, to be kept in forks |
| [CONTRIBUTING.md](CONTRIBUTING.md) | how to report bugs, ideas and hardware tests |
| [Roadmap](https://github.com/ZClassified/OpenBDAuth/issues?q=is%3Aissue+state%3Aopen+label%3Aroadmap+sort%3Acreated-asc) | planned features, as issues on GitHub (English) |

## Project structure

| Folder | Content |
|---|---|
| `core/` | graph data model, export adapter, checks, rules, import, translations |
| `modules/` | Blu-ray generation (`bdmv`, `igs`, `mpls`, `m2ts`, subtitles, UDF), export pipeline, disc simulator (`bdsim`), Prepare (`prepare`) |
| `mvctools/` | MVC rewriter, checks and analysis (pure Python) |
| `hevctools/` | checks for Ultra HD HEVC streams (pure Python) |
| `gui/` | main window and Disc workspace (`studio`, `node_editor`), Prepare (`prepare`), shared building blocks |
| `tools/` | simulator, tool download, package build |
| `tests/` | unit, interface and end-to-end tests |
| `assets/` | fonts (SIL Open Font License) and program icon |

---

## Legal

- **Copyright:** © 2026 ZClassified – original repository: [github.com/ZClassified/OpenBDAuth](https://github.com/ZClassified/OpenBDAuth). Forks and derived works must keep the [NOTICE](NOTICE) file and name OpenBDAuth and this repository as their origin.
- **License:** Apache License 2.0 with the Commons Clause ([LICENSE](LICENSE)). You may use OpenBDAuth for free, also commercially, and sell the discs you make with it. You may not sell OpenBDAuth itself, a modified version of it, or parts of it. Versions up to and including 1.36.0 were released under GPL-3.0 and stay available under it. Bundled third-party components (FFmpeg with x264 and x265, tsMuxeR, Qt, Pillow, Python, fonts) are under their own licenses, see [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- **Why "Open"?** The source code is open, and OpenBDAuth is free – for everyone, for good. You may read it, change it and share it. The only thing nobody may do is sell it. That is why OpenBDAuth is formally "source available" rather than "open source" as defined by the OSI.
- **No copy protection:** OpenBDAuth creates discs from your own material. It does not circumvent copy protection and does not decrypt content.
- **Patents:** H.264, MVC and HEVC are covered by patents in some countries. If you distribute discs commercially, check the situation for your country.

Developed with the help of AI.
