"""Documentation checks (release files only): every relative link, image and anchor in the Markdown files resolves,
every image has alt text, the README quickstart is the script it quotes, with the output it prints, and the PyPI
description is the README with absolute links."""

import importlib.util
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def markdown_files() -> list[str]:
    """The Markdown files of the repository, wherever they are kept.

    In a git checkout: the files git tracks or would add (local working folders are left out by git's ignore rules).
    Without git (an unpacked archive): every Markdown file outside hidden folders.
    """
    try:
        listing = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "*.md"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        found = []
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "__pycache__"]
            found += [os.path.join(dirpath, f) for f in filenames if f.endswith(".md")]
        return sorted(found)
    paths = (os.path.join(ROOT, f) for f in listing.split("\0") if f)
    return sorted({p for p in paths if os.path.isfile(p)})  # a file deleted but still in the index is not checked


def find_markdown(name: str) -> str:
    """The one Markdown file called `name`, wherever it is kept (README.md: the top-level one)."""
    if name == "README.md":
        return os.path.join(ROOT, name)
    hits = [f for f in FILES if os.path.basename(f) == name]
    assert len(hits) == 1, f"expected one {name}, found {[os.path.relpath(f, ROOT) for f in hits]}"
    return hits[0]


def strip_code(text: str) -> str:
    """Text without fenced code blocks and inline code (links there are examples, not links)."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation removed (letters of any script kept), spaces to dashes."""
    h = re.sub(r"`([^`]*)`", r"\1", heading.strip()).lower()
    h = re.sub(r"<[^>]+>", "", h)
    h = "".join(ch for ch in h if ch.isalnum() or ch in " -_")
    return h.replace(" ", "-")


def anchors(path: str) -> set[str]:
    text = re.sub(r"^```.*?^```", "", read(path), flags=re.S | re.M)
    seen, out = {}, set()
    for h in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, flags=re.M):
        s = slug(h)
        out.add(s if s not in seen else f"{s}-{seen[s]}")
        seen[s] = seen.get(s, 0) + 1
    return out


def targets(text: str) -> list[str]:
    t = strip_code(text)
    links = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", t)
    links += re.findall(r"""(?:src|href)=["']([^"']+)["']""", t)
    for s in re.findall(r"""srcset=["']([^"']+)["']""", t):
        links += [p.strip().split()[0] for p in s.split(",") if p.strip()]
    return links


def code_lines(code: str) -> list[str]:
    """Non-empty lines of Python code with comments and trailing spaces removed."""
    return [re.sub(r"\s*#.*$", "", line).rstrip() for line in code.splitlines() if line.strip()]


FILES = markdown_files()
IDS = [os.path.relpath(f, ROOT) for f in FILES]


@pytest.mark.parametrize("md", FILES, ids=IDS)
def test_relative_links_resolve(md):
    bad = []
    for link in targets(read(md)):
        if re.match(r"^(https?:|mailto:)", link):
            continue
        path, _, anchor = link.partition("#")
        dest = os.path.normpath(os.path.join(os.path.dirname(md), path)) if path else md
        if not os.path.exists(dest) or (anchor and dest.endswith(".md") and anchor not in anchors(dest)):
            bad.append(link)
    assert not bad, f"broken links in {os.path.relpath(md, ROOT)}: {bad}"


@pytest.mark.parametrize("md", FILES, ids=IDS)
def test_images_have_alt_text(md):
    t = strip_code(read(md))
    assert not re.search(r"!\[\s*\]\(", t), "Markdown image without alt text"
    for tag in re.findall(r"<img\b[^>]*>", t):
        assert re.search(r"""alt=["'][^"']+["']""", tag), tag


@pytest.mark.parametrize("readme", ["README.md", "README_zh.md"])
def test_readme_quickstart_is_the_script(readme):
    """The README's Python block is scripts/quickstart.py without its path header, and its output block is what it
    prints."""
    blocks = re.findall(r"^```(\w*)\n(.*?)^```", read(find_markdown(readme)), flags=re.S | re.M)
    code = next(b for lang, b in blocks if lang == "python" and "cb.load_tests()" in b)
    script = read(os.path.join(ROOT, "scripts", "quickstart.py"))
    assert code_lines(code) == code_lines(script.split("sys.path.insert", 1)[1].split("\n", 1)[1])
    out = subprocess.run(
        [sys.executable, "-B", os.path.join(ROOT, "scripts", "quickstart.py")],
        capture_output=True,
        text=True,
        check=True,
        env={k: v for k, v in os.environ.items() if k != "CONCRETEBENCH_DATA"},
    ).stdout.strip()
    printed = blocks[[i for i, (_, b) in enumerate(blocks) if b is code][0] + 1][1].strip()
    assert printed == out, (printed, out)


# ---------------------------------------------------------------- the PyPI description (docs/README_pypi.md)
def make_pypi_readme():
    path = os.path.join(ROOT, "scripts", "make_pypi_readme.py")
    spec = importlib.util.spec_from_file_location("make_pypi_readme", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pypi_readme_is_generated_from_readme():
    """pyproject.toml's readme is docs/README_pypi.md, written from README.md: rerun scripts/make_pypi_readme.py after
    editing README.md."""
    module = make_pypi_readme()
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as f:
        assert tomllib.load(f)["project"]["readme"] == os.path.relpath(module.OUT, ROOT).replace(os.sep, "/")
    expected = module.render(read(module.README), *module.release())
    assert read(module.OUT) == expected, "docs/README_pypi.md is out of date: run python3 scripts/make_pypi_readme.py"


def test_pypi_readme_links_are_absolute():
    """PyPI resolves no relative link or image and drops <picture>: every target is absolute, and every target in this
    repository at the release tag is a file (and anchor) that exists here."""
    module = make_pypi_readme()
    repository, version = module.release()
    text = read(module.OUT)
    assert "<picture" not in text and "<source" not in text and "srcset" not in text
    here = rf"https://(?:github\.com/{repository}/(?:blob|tree)|raw\.githubusercontent\.com/{repository})/v{version}/"
    links = targets(text)
    assert links and all(re.match(r"^(https?:|mailto:)", link) for link in links), links
    for link in links:
        m = re.match(here + r"([^#]+)(?:#(.+))?$", link)
        if m:
            path = os.path.join(ROOT, m[1])
            assert os.path.exists(path), link
            assert not m[2] or m[2] in anchors(path), link
