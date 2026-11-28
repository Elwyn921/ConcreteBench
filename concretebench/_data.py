"""Where the loader finds the release files, and the download-and-cache step used when no local copy is given.

Order: the `data=` argument, the environment variable CONCRETEBENCH_DATA, the data/ folder of a clone of the repository,
and otherwise a per-user cache that is filled on first use from the release tag on GitHub
(https://raw.githubusercontent.com/<repository>/v<version>/data/<file>). Only data files are fetched (Parquet / CSV), and
only those a call needs; each download is checked against the SHA-256 shipped with the package (`_release.SHA256`) and
deleted if it does not match. No code is downloaded: the fill rules (`rules_dir`) are installed with the package.
Standard library only.

    CONCRETEBENCH_DATA      folder holding the release files; no download
    CONCRETEBENCH_CACHE     cache folder (default: the platform's user cache folder + /concretebench)
    CONCRETEBENCH_BASE_URL  base URL the files are fetched from (default: the GitHub tag of this version)
"""
import hashlib
import os
import sys
import tempfile
import urllib.error
import urllib.request

from ._release import REPOSITORY, SHA256, VERSION

ENV_DATA, ENV_CACHE, ENV_BASE_URL = "CONCRETEBENCH_DATA", "CONCRETEBENCH_CACHE", "CONCRETEBENCH_BASE_URL"
BASE_URL = f"https://raw.githubusercontent.com/{REPOSITORY}/v{VERSION}/data/"
REPOSITORY_URL = f"https://github.com/{REPOSITORY}"


class DataDownloadError(OSError):
    """A release file could not be downloaded (offline, repository or tag not reachable)."""


class DataChecksumError(OSError):
    """A downloaded release file does not have the SHA-256 recorded in the package."""


def cache_dir():
    """Cache folder of this release: CONCRETEBENCH_CACHE, or the platform's user cache folder, + /concretebench/<version>."""
    root = os.environ.get(ENV_CACHE)
    if not root:
        if sys.platform == "win32":
            root = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local"), "concretebench", "Cache")
        elif sys.platform == "darwin":
            root = os.path.expanduser("~/Library/Caches/concretebench")
        else:
            root = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "concretebench")
    return os.path.join(root, VERSION)


def clone_data_dir():
    """data/ of the repository this package sits in (a clone or an editable install), or None for an installed package."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    d = os.path.join(root, "data")
    if os.path.isfile(os.path.join(root, "SHA256SUMS")) and os.path.isfile(os.path.join(d, "records_core.parquet")):
        return d
    return None


def locate(path=None):
    """(folder, cached): the folder of the release files and whether it is the download cache."""
    if path:
        return os.fspath(path), False
    if os.environ.get(ENV_DATA):
        return os.environ[ENV_DATA], False
    d = clone_data_dir()
    return (d, False) if d else (cache_dir(), True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


RULES = ("apply_clean_rules.py", "clean_rules.py", "water_from_wb.py")


def rules_dir():
    """Folder of the fill-rule code (data/scripts of the release): installed with the package as concretebench/_rules
    (pyproject.toml maps that package to data/scripts, so there is one copy of the code), or data/scripts of the clone the
    package sits in. Never the download cache."""
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (os.path.join(here, "_rules"), os.path.join(os.path.dirname(here), "data", "scripts")):
        if all(os.path.isfile(os.path.join(d, f)) for f in RULES):
            return d
    raise FileNotFoundError("the fill rules (apply_clean_rules.py, clean_rules.py, water_from_wb.py) are not installed with "
                            f"this copy of concretebench; reinstall it from {REPOSITORY_URL} or use a clone of the repository")


def get(name, path=None):
    """Local path of the release data file `name` (e.g. "records_core.parquet", "deposits.csv"), downloading it into the
    cache first when no local copy of the release is given. Code files are not served."""
    if name not in SHA256 or not name.endswith((".parquet", ".csv")):
        raise ValueError(f"{name!r} is not a data file of release {VERSION}")
    folder, cached = locate(path)
    p = os.path.join(folder, *name.split("/"))
    if not cached:
        if not os.path.isfile(p):
            raise FileNotFoundError(f"{name} not found in {folder!r}. Pass data='<folder with the release files>', set "
                                    f"{ENV_DATA}, or unset it to use a clone's data/ folder or the download cache.")
        return p
    if os.path.isfile(p) and sha256(p) == SHA256[name]:
        return p
    _download(name, p)
    return p


def _download(name, dest):
    base = os.environ.get(ENV_BASE_URL) or BASE_URL
    url = base.rstrip("/") + "/" + name
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f"concretebench: downloading {name} (release {VERSION}) to {os.path.dirname(dest)}", file=sys.stderr)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dest), prefix=".download-")
    h = hashlib.sha256()
    try:
        with os.fdopen(fd, "wb") as out, urllib.request.urlopen(url, timeout=60) as r:
            for chunk in iter(lambda: r.read(1 << 20), b""):
                h.update(chunk)
                out.write(chunk)
    except (OSError, ValueError) as e:              # urllib.error.URLError and HTTPError are OSErrors
        _remove(tmp)
        raise DataDownloadError(
            f"could not download {name} from {url} ({e}). On first use the data files of release {VERSION} are fetched "
            f"from GitHub and cached in {os.path.dirname(dest)}. If you are offline, or the repository or the tag "
            f"v{VERSION} cannot be reached, clone the repository ({REPOSITORY_URL}) and use it from the clone, or pass "
            f"data='<folder with the release files>' or set {ENV_DATA}.") from e
    if h.hexdigest() != SHA256[name]:
        _remove(tmp)
        raise DataChecksumError(f"{url} has SHA-256 {h.hexdigest()}, not the {SHA256[name]} recorded for release "
                                f"{VERSION}; the download was deleted. Retry, or use a clone of the repository.")
    os.replace(tmp, dest)


def _remove(p):
    try:
        os.remove(p)
    except OSError:
        pass
