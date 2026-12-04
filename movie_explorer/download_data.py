"""Download the official MovieLens 1M ZIP into the project's data folder."""

from __future__ import annotations

from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import tempfile
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from .dataset import DEFAULT_DATA, SOURCE_URL

ZIP_URL = "https://files.grouplens.org/datasets/movielens/ml-1m.zip"
REQUIRED_ENTRIES = {"ml-1m/movies.dat", "ml-1m/ratings.dat"}


def check_archive(path: Path) -> None:
    """Reject a ZIP with missing or corrupted required data entries."""
    with ZipFile(path) as archive:
        if not REQUIRED_ENTRIES <= set(archive.namelist()):
            raise ValueError("The archive is missing the MovieLens 1M data files.")
        for name in REQUIRED_ENTRIES:
            with archive.open(name) as member:
                while member.read(1024 * 1024):
                    pass  # Reading to EOF verifies the member's ZIP checksum.


def fetch(destination: Path) -> None:
    """Download over verified HTTPS, with system curl as a certificate fallback."""
    try:
        with urlopen(ZIP_URL, timeout=45) as response, destination.open("wb") as output:
            shutil.copyfileobj(response, output)
    except URLError as exc:
        curl = shutil.which("curl.exe" if sys.platform == "win32" else "curl")
        if not isinstance(exc.reason, ssl.SSLCertVerificationError) or not curl:
            raise
        result = subprocess.run(
            [curl, "--fail", "--location", "--silent", "--show-error",
             "--proto", "=https", "--proto-redir", "=https", "--max-time", "120",
             "--output", str(destination), ZIP_URL],
            capture_output=True, text=True, check=False,
        )
        if result.returncode:
            raise OSError(result.stderr.strip() or "System curl could not download the ZIP.") from exc


def main() -> int:
    """Verify an existing ZIP or download and install it without a partial file."""
    destination = DEFAULT_DATA
    try:
        if destination.exists():
            try:
                check_archive(destination)
            except (BadZipFile, ValueError):
                raise ValueError(
                    f"Existing archive is invalid: {destination}. Move it aside and retry."
                ) from None
            print(f"Verified existing MovieLens 1M archive: {destination}")
            return 0

        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as temporary_dir:
            scratch = Path(temporary_dir) / destination.name
            fetch(scratch)
            check_archive(scratch)
            scratch.replace(destination)
        print(f"Downloaded and verified MovieLens 1M: {destination}")
        return 0
    except (OSError, BadZipFile, ValueError) as exc:
        print(f"Could not prepare MovieLens 1M: {exc}", file=sys.stderr)
        print(f"Manual fallback: download {SOURCE_URL} and save the ZIP at {destination}.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
