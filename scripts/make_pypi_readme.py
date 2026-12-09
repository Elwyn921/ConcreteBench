"""Write docs/README_pypi.md, the project description shown on PyPI (the `readme` of pyproject.toml), from README.md.

    python3 scripts/make_pypi_readme.py

PyPI does not resolve relative links or images and does not support <picture>, so the description is README.md with
three changes: relative links point to the file on GitHub at the release tag (v<version>, the tag the loader downloads
the data from), relative images to their raw file at that tag, and each <picture> becomes its light-theme <img>. The
install command is the one for PyPI. tests/test_docs.py checks that docs/README_pypi.md is up to date.
"""

import importlib.util
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")
OUT = os.path.join(ROOT, "docs", "README_pypi.md")

HEADER = (
    "<!-- The project description on PyPI. Generated from README.md by scripts/make_pypi_readme.py: edit README.md, "
    "then rerun the script. -->\n\n"
)
INSTALL = ("pip install git+https://github.com/Elwyn921/ConcreteBench", "pip install concretebench")
ABSOLUTE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")  # https:, mailto:, ...
CODE = re.compile(r"(^```.*?^```|`[^`\n]*`)", flags=re.S | re.M)  # fenced blocks and inline code are left as written
PICTURE = re.compile(r"<picture>\s*(?:<source\b[^>]*>\s*)*(<img\b[^>]*>)\s*</picture>", flags=re.S)
IMAGE = re.compile(r"(!\[[^\]]*\]\()([^)\s]+)")  # Markdown image: ![alt](target
LINK = re.compile(r"(\]\()([^)\s]+)")  # any remaining Markdown link target: ](target
ATTRIBUTE = re.compile(r"""\b(src|href)=(["'])([^"']+)\2""")


def release():
    """(repository, version) from concretebench/_release.py, read without importing the package (no pandas needed)."""
    spec = importlib.util.spec_from_file_location("_release", os.path.join(ROOT, "concretebench", "_release.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.REPOSITORY, module.VERSION


def absolute(target: str, image: bool, repository: str, version: str) -> str:
    """The address of a link or image target of README.md on GitHub at tag v<version>; absolute targets unchanged."""
    if ABSOLUTE.match(target):
        return target
    path, hash_, anchor = target.partition("#")
    path = path or "README.md"  # an anchor of README.md itself
    if image:
        return f"https://raw.githubusercontent.com/{repository}/v{version}/{path}"
    kind = "tree" if os.path.isdir(os.path.join(ROOT, path)) else "blob"
    return f"https://github.com/{repository}/{kind}/v{version}/{path.rstrip('/')}{hash_}{anchor}"


def render(readme: str, repository: str, version: str) -> str:
    """README.md as PyPI should show it."""

    def text(part: str) -> str:
        part = PICTURE.sub(r"\1", part)
        part = IMAGE.sub(lambda m: m[1] + absolute(m[2], True, repository, version), part)
        part = LINK.sub(lambda m: m[1] + absolute(m[2], False, repository, version), part)
        return ATTRIBUTE.sub(lambda m: f"{m[1]}={m[2]}{absolute(m[3], m[1] == 'src', repository, version)}{m[2]}", part)

    parts = CODE.split(readme)
    out = "".join(text(p) if i % 2 == 0 else p.replace(*INSTALL) for i, p in enumerate(parts))
    return HEADER + out


def main() -> None:
    with open(README, encoding="utf-8") as f:
        readme = f.read()
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(render(readme, *release()))
    print(f"wrote {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
