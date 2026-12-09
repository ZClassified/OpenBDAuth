# core/update_check.py
"""
Hinweis auf neue Versionen (v1.50): fragt die Release-Liste des Projekts auf GitHub ab und vergleicht sie mit der
eigenen Version. Nur die Abfrage, ohne Oberfläche (die steht in gui/updates.py). Es wird nichts heruntergeladen oder
installiert, und die Anfrage enthält keine Angaben über Nutzer, Projekt oder Programmversion.

- Vorabversionen und Entwürfe zählen nicht; wer eine Vorabversion hat, bekommt den Hinweis zur fertigen.
- Wichtig ist ein Update, wenn die Beschreibung einer neueren Version den GitHub-Kasten „> [!IMPORTANT]“ enthält –
  auch dann, wenn danach schon weitere Versionen erschienen sind.
"""

import json
import os
import re
import ssl
import urllib.request
from dataclasses import dataclass
from typing import Optional, Tuple

from core.constants import APP_NAME, APP_URL, APP_VERSION

RELEASES_API = APP_URL.replace("https://github.com/", "https://api.github.com/repos/") + "/releases?per_page=30"
TIMEOUT_SECONDS = 10
MAX_BYTES = 4 * 1024 * 1024
MAX_TITLE = 120

_VERSION = re.compile(r"v?(\d{1,6})\.(\d{1,6})\.(\d{1,6})(-[0-9A-Za-z.-]+)?")
_IMPORTANT = re.compile(r"^\s*>\s*\[!IMPORTANT\]", re.MULTILINE | re.IGNORECASE)

# Zertifikate der Systeme, falls das mitgelieferte Python seine eigenen nicht findet (macOS, Debian, Fedora, openSUSE)
CA_FILES = ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt",
            "/etc/ssl/ca-bundle.pem")


@dataclass(frozen=True)
class Update:
    version: str            # "1.51.0"
    title: str              # Überschrift des Releases ohne Programmname und Version, kann leer sein
    important: bool = False

    @property
    def url(self) -> str:
        """Release-Seite. Aus der geprüften Versionsnummer gebaut, nicht aus der Antwort übernommen."""
        return f"{APP_URL}/releases/tag/v{self.version}"


def version_key(text: str) -> Optional[Tuple[int, int, int, bool]]:
    """Vergleichbarer Wert; eine Vorabversion liegt vor der fertigen. None, wenn es keine Versionsnummer ist."""
    match = _VERSION.fullmatch(text or "")
    if match is None:
        return None
    return int(match[1]), int(match[2]), int(match[3]), match[4] is None


def is_newer(version: str, than: str = APP_VERSION) -> bool:
    new, old = version_key(version), version_key(than)
    return new is not None and old is not None and new > old


def release_title(name: str) -> str:
    """„OpenBDAuth 1.41.0 - Choose audio …“ → „Choose audio …“."""
    text = " ".join((name or "").split())
    text = re.sub(rf"^(?:{APP_NAME})?\s*(?:v?\d+(?:\.\d+)+\S*)?\s*[-–—:]*\s*", "", text, flags=re.IGNORECASE)
    return text if len(text) <= MAX_TITLE else text[:MAX_TITLE - 1].rstrip() + "…"


def newest_update(releases, current: str = APP_VERSION) -> Optional[Update]:
    """Neueste fertige Version aus der Antwort von GitHub, wenn sie neuer ist als current."""
    newer = []
    for release in releases if isinstance(releases, list) else []:
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            continue
        key = version_key(str(release.get("tag_name") or ""))
        if key is not None and key[3] and is_newer(str(release["tag_name"]), current):
            newer.append((key, release))
    if not newer:
        return None
    key, release = max(newer, key=lambda entry: entry[0])
    important = any(_IMPORTANT.search(str(r.get("body") or "")) for _key, r in newer)
    return Update("{}.{}.{}".format(*key[:3]), release_title(str(release.get("name") or "")), important)


def tls_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    if not context.cert_store_stats()["x509_ca"]:
        for path in CA_FILES:
            if os.path.isfile(path):
                context.load_verify_locations(cafile=path)
                break
    return context


def fetch_update(current: str = APP_VERSION) -> Optional[Update]:
    """Abfrage bei GitHub; None = aktuell. OSError oder ValueError, wenn sie nicht gelingt (z. B. ohne Internet)."""
    request = urllib.request.Request(RELEASES_API, headers={"User-Agent": APP_NAME,
                                                            "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS, context=tls_context()) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Antwort zu groß")
    return newest_update(json.loads(data.decode("utf-8")), current)
