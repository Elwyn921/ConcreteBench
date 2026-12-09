"""Where the loader finds the release files, and the download-and-cache step used when no local copy is given.

Order: the `data=` argument, the environment variable CONCRETEBENCH_DATA, the data/ folder of a clone of the
repository, and otherwise a per-user cache that is filled on first use from the release tag on GitHub
(https://raw.githubusercontent.com/<repository>/v<version>/data/<file>). Only data files are fetched (Parquet / CSV),
and only those a call needs; each download is checked against the SHA-256 shipped with the package (`_release.SHA256`)
and deleted if it does not match. No code is downloaded: the fill rules (`rules_dir`) are installed with the package.
Standard library only.

Environment variables:

    CONCRETEBENCH_DATA      folder holding the release files; no download
    CONCRETEBENCH_CACHE     cache folder (default: the platform's user cache folder + /concretebench)
    CONCRETEBENCH_BASE_URL  base URL the files are fetched from (default: the GitHub tag of this version)
"""

import contextlib
import hashlib
import os
import sys
import tempfile
import urllib.request
from typing import TypeAlias

from ._release import REPOSITORY, SHA256, VERSION

#: A file system path: a string or an object such as pathlib.Path.
StrPath: TypeAlias = str | os.PathLike[str]

ENV_DATA = "CONCRETEBENCH_DATA"
ENV_CACHE = "CONCRETEBENCH_CACHE"
ENV_BASE_URL = "CONCRETEBENCH_BASE_URL"
BASE_URL = f"https://raw.githubusercontent.com/{REPOSITORY}/v{VERSION}/data/"
REPOSITORY_URL = f"https://github.com/{REPOSITORY}"

#: The fill-rule code of the release (data/scripts), which comes with the package and is never downloaded.
RULES = ("apply_clean_rules.py", "clean_rules.py", "water_from_wb.py")

_CHUNK = 1 << 20  # files are read and hashed in pieces of 1 MiB


class DataDownloadError(OSError):
    """A release file could not be downloaded (offline, repository or tag not reachable)."""


class DataChecksumError(OSError):
    """A downloaded release file does not have the SHA-256 recorded in the package."""


def cache_dir() -> str:
    r"""Cache folder of this release: ``<root>/<version>``.

    The root is CONCRETEBENCH_CACHE if it is set, otherwise the platform's user cache folder:
    ``%LOCALAPPDATA%\concretebench\Cache`` on Windows, ``~/Library/Caches/concretebench`` on macOS, and
    ``$XDG_CACHE_HOME/concretebench`` (default ``~/.cache/concretebench``) elsewhere.
    """
    root = os.environ.get(ENV_CACHE)
    if not root:
        if sys.platform == "win32":
            local = os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
            root = os.path.join(local, "concretebench", "Cache")
        elif sys.platform == "darwin":
            root = os.path.expanduser("~/Library/Caches/concretebench")
        else:
            xdg_cache = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
            root = os.path.join(xdg_cache, "concretebench")
    return os.path.join(root, VERSION)


def clone_data_dir() -> str | None:
    """data/ of the repository this package sits in (a clone or an editable install); None for an installed package."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data = os.path.join(root, "data")
    if os.path.isfile(os.path.join(root, "SHA256SUMS")) and os.path.isfile(os.path.join(data, "records_core.parquet")):
        return data
    return None


def locate(path: StrPath | None = None) -> tuple[str, bool]:
    """Return ``(folder, cached)``: the folder of the release files and whether it is the download cache."""
    if path:
        return os.fspath(path), False
    if os.environ.get(ENV_DATA):
        return os.environ[ENV_DATA], False
    clone = clone_data_dir()
    return (clone, False) if clone else (cache_dir(), True)


def data_dir(path: StrPath | None = None) -> str:
    """Folder the release files are read from.

    `path` if given, else the environment variable CONCRETEBENCH_DATA, else the data/ folder of the repository this
    package sits in (a clone, or an editable install of it), else the download cache (`cache_dir()`), where files are
    fetched on first use.
    """
    return locate(path)[0]


def sha256(path: StrPath) -> str:
    """Hexadecimal SHA-256 of a file."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rules_dir() -> str:
    """Folder of the fill-rule code (data/scripts of the release).

    That is concretebench/_rules when the package is installed (pyproject.toml maps that package to data/scripts, so
    there is one copy of the code), or data/scripts of the clone the package sits in. Never the download cache.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    for folder in (os.path.join(here, "_rules"), os.path.join(os.path.dirname(here), "data", "scripts")):
        if all(os.path.isfile(os.path.join(folder, f)) for f in RULES):
            return folder
    raise FileNotFoundError(
        "the fill rules (apply_clean_rules.py, clean_rules.py, water_from_wb.py) are not installed with this copy of "
        f"concretebench; reinstall it from {REPOSITORY_URL} or use a clone of the repository"
    )


def get(name: str, path: StrPath | None = None) -> str:
    """Local path of the release data file `name` (e.g. "records_core.parquet", "deposits.csv").

    When no local copy of the release is given, the file is downloaded into the cache first (unless the cache already
    holds it with the right SHA-256). Code files are not served.
    """
    if name not in SHA256 or not name.endswith((".parquet", ".csv")):
        raise ValueError(f"{name!r} is not a data file of release {VERSION}")
    folder, cached = locate(path)
    file = os.path.join(folder, *name.split("/"))
    if not cached:
        if not os.path.isfile(file):
            raise FileNotFoundError(
                f"{name} not found in {folder!r}. Pass data='<folder with the release files>', set {ENV_DATA}, or "
                "unset it to use a clone's data/ folder or the download cache."
            )
        return file
    if not (os.path.isfile(file) and sha256(file) == SHA256[name]):
        _download(name, file)
    return file


def _download(name: str, dest: str) -> None:
    """Fetch `name` into `dest` through a temporary file; keep it only if its SHA-256 is the recorded one."""
    base = os.environ.get(ENV_BASE_URL) or BASE_URL
    url = base.rstrip("/") + "/" + name
    folder = os.path.dirname(dest)
    os.makedirs(folder, exist_ok=True)
    print(f"concretebench: downloading {name} (release {VERSION}) to {folder}", file=sys.stderr)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".download-")
    digest = hashlib.sha256()
    try:
        with os.fdopen(fd, "wb") as out, urllib.request.urlopen(url, timeout=60) as response:
            for chunk in iter(lambda: response.read(_CHUNK), b""):
                digest.update(chunk)
                out.write(chunk)
    except (OSError, ValueError) as e:  # urllib.error.URLError and HTTPError are OSErrors
        _remove(tmp)
        raise DataDownloadError(
            f"could not download {name} from {url} ({e}). On first use the data files of release {VERSION} are "
            f"fetched from GitHub and cached in {folder}. If you are offline, or the repository or the tag v{VERSION} "
            f"cannot be reached, clone the repository ({REPOSITORY_URL}) and use it from the clone, or pass "
            f"data='<folder with the release files>' or set {ENV_DATA}."
        ) from e
    if digest.hexdigest() != SHA256[name]:
        _remove(tmp)
        raise DataChecksumError(
            f"{url} has SHA-256 {digest.hexdigest()}, not the {SHA256[name]} recorded for release {VERSION}; the "
            "download was deleted. Retry, or use a clone of the repository."
        )
    os.replace(tmp, dest)


def _remove(path: str) -> None:
    with contextlib.suppress(OSError):
        os.remove(path)
