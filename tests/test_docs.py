"""Documentation checks (release files only): every relative link, image and anchor in the Markdown files resolves, every
image has alt text, and the README quickstart is the script it quotes, with the output it prints."""
import os, re, subprocess, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DIRS = ["docs", "validation", "build", "concretebench", "scripts", "tests", "data", "LICENSES", ".github"]


def markdown_files():
    """The Markdown files of the repository: top level and the published folders (local working folders are not checked)."""
    out = [os.path.join(ROOT, f) for f in os.listdir(ROOT) if f.endswith(".md")]
    for d in PUBLIC_DIRS:
        for dp, dn, fn in os.walk(os.path.join(ROOT, d)):
            dn[:] = [x for x in dn if x != "__pycache__"]
            out += [os.path.join(dp, f) for f in fn if f.endswith(".md")]
    return sorted(out)


def strip_code(text):
    """Text without fenced code blocks and inline code (links there are examples, not links)."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def slug(heading):
    """GitHub's anchor for a heading: lower case, punctuation removed (letters of any script kept), spaces to hyphens."""
    h = re.sub(r"`([^`]*)`", r"\1", heading.strip()).lower()
    h = re.sub(r"<[^>]+>", "", h)
    h = "".join(ch for ch in h if ch.isalnum() or ch in " -_")
    return h.replace(" ", "-")


def anchors(path):
    text = re.sub(r"^```.*?^```", "", open(path, encoding="utf-8").read(), flags=re.S | re.M)
    seen, out = {}, set()
    for h in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, flags=re.M):
        s = slug(h)
        out.add(s if s not in seen else f"{s}-{seen[s]}")
        seen[s] = seen.get(s, 0) + 1
    return out


def targets(text):
    t = strip_code(text)
    links = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", t)
    links += re.findall(r"""(?:src|href)=["']([^"']+)["']""", t)
    for s in re.findall(r"""srcset=["']([^"']+)["']""", t):
        links += [p.strip().split()[0] for p in s.split(",") if p.strip()]
    return links


FILES = markdown_files()


@pytest.mark.parametrize("md", FILES, ids=[os.path.relpath(f, ROOT) for f in FILES])
def test_relative_links_resolve(md):
    text = open(md, encoding="utf-8").read()
    bad = []
    for link in targets(text):
        if re.match(r"^(https?:|mailto:)", link):
            continue
        path, _, anchor = link.partition("#")
        dest = os.path.normpath(os.path.join(os.path.dirname(md), path)) if path else md
        if not os.path.exists(dest):
            bad.append(link)
        elif anchor and dest.endswith(".md") and anchor not in anchors(dest):
            bad.append(link)
    assert not bad, f"broken links in {os.path.relpath(md, ROOT)}: {bad}"


@pytest.mark.parametrize("md", FILES, ids=[os.path.relpath(f, ROOT) for f in FILES])
def test_images_have_alt_text(md):
    t = strip_code(open(md, encoding="utf-8").read())
    assert not re.search(r"!\[\s*\]\(", t), "Markdown image without alt text"
    for tag in re.findall(r"<img\b[^>]*>", t):
        assert re.search(r"""alt=["'][^"']+["']""", tag), tag


@pytest.mark.parametrize("readme", ["README.md", "README_zh.md"])
def test_readme_quickstart_is_the_script(readme):
    """The README's Python block is scripts/quickstart.py without its path header, and its output block is what it prints."""
    text = open(os.path.join(ROOT, readme), encoding="utf-8").read()
    blocks = re.findall(r"^```(\w*)\n(.*?)^```", text, flags=re.S | re.M)
    code = next(b for lang, b in blocks if lang == "python" and "cb.load_tests()" in b)
    script = open(os.path.join(ROOT, "scripts", "quickstart.py"), encoding="utf-8").read()
    strip = lambda s: [re.sub(r"\s*#.*$", "", l).rstrip() for l in s.splitlines() if l.strip()]
    assert strip(code) == strip(script.split("sys.path.insert", 1)[1].split("\n", 1)[1])
    out = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "scripts", "quickstart.py")], capture_output=True, text=True,
                         check=True, env={k: v for k, v in os.environ.items() if k != "CONCRETEBENCH_DATA"}).stdout.strip()
    printed = blocks[[i for i, (lang, b) in enumerate(blocks) if b is code][0] + 1][1].strip()
    assert printed == out, (printed, out)
