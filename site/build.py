"""Build the ConcreteBench website (https://concretedataset.org/) into site/dist.

    pip install pandas pyarrow jinja2 markdown-it-py pygments
    python3 site/build.py

The words are in content.py and in docs/ (usage, FAQ), the markup in templates/. Every number is computed from data/
with the loader. The site is an inventory like the README: counts, sources and how often a field is reported. The
search page lists the tests one by one as they are in data/, without summaries of the measured values. The build stops
if a link inside the site leads nowhere.
"""

import contextlib
import datetime
import io
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from markupsafe import Markup, escape
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = HERE / "dist"
sys.path[:0] = [str(ROOT), str(HERE), str(ROOT / "scripts")]

import content  # noqa: E402
from release_numbers import count_countries  # noqa: E402

import concretebench as cb  # noqa: E402

SITE = "https://concretedataset.org/"
REPO = f"https://github.com/{cb._release.REPOSITORY}"
RAW = f"https://raw.githubusercontent.com/{cb._release.REPOSITORY}/v{cb._release.VERSION}/data/"
HF = "https://huggingface.co/datasets/EWAN921/ConcreteBench"
KAGGLE = "https://www.kaggle.com/datasets/yuyuezhang1/concretebench"
MODELSCOPE = "https://modelscope.cn/datasets/Ewan921/ConcreteBench"
PYPI = "https://pypi.org/project/concretebench/"
DOI = "10.5281/zenodo.24637120"
EMAIL = "zhan6013@purdue.edu"
VERSION = cb._release.VERSION
DATE = "2026-12-21"  # of the release
GOOGLE_META = "CYCAGzStm0yna2jbgOBWIA3FAzJ3wno1UC9sC_t7RjQ"  # Search Console, the owner's account
BING_META = "B8A96F8470E7852E433B8D72DD1FF759"  # Bing Webmaster Tools, the owner's account

REPOSITORIES = [  # name in deposits.csv, name shown, CSS class
    ("Mendeley Data", "Mendeley Data", "c-mendeley"),
    ("Zenodo", "Zenodo", "c-zenodo"),
    ("Figshare", "Figshare", "c-figshare"),
    ("GitHub", "GitHub", "c-github"),
    ("UCI ML Repository", "UCI", "c-uci"),
    ("University of Kassel DaKS", "Kassel DaKS", "c-daks"),
    ("Journal article", "Journal article", "c-article"),
]


# ---------------------------------------------------------------- numbers
def pct(share):
    return f"{share:.1%}" if share < 1 else "100%"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def read_data():
    rows = cb.load_rows(include_withheld=True)
    reps = rows[rows.is_representative]
    default = cb.load_tests()
    deposits = cb.load_table("deposits")
    deposits = deposits[deposits.ingest_status == "ingested"].sort_values("rows_raw", ascending=False, kind="stable")
    return rows, reps, default, deposits


def deposit_entry(row, count):
    name, _, cls = next(x for x in REPOSITORIES if row.repository.startswith(x[0]))
    journal = re.search(r"\((?:.*, )?([^,()]+)\)$", row.repository)
    unresolved = row.title == "(not retrieved)"
    return {
        "anchor": slug(row.deposit_id),
        "title": f"Article {row.doi_or_url.removeprefix('https://doi.org/')}" if unresolved else tidy(row.title),
        "creators": "Authors not resolved" if unresolved else tidy(row.creators),
        "year": str(row.pub_year)[:4],
        "url": row.url,
        "doi": row.doi_or_url,
        "repository": journal[1] if name == "Journal article" and journal else name,
        "cls": cls,
        "licence": licence(row),
        "count": int(count),
    }


def licence(row):
    stated = str(row.license_as_stated)
    if row.release_tier == "map_only":
        return "Lineage only"
    if row.release_tier == "ext_ccbync":
        return "CC BY-NC 3.0" if "3.0" in stated else "CC BY-NC 4.0"
    if stated.startswith("MIT"):
        return "MIT"
    if "4.0" not in stated:
        raise SystemExit(f"licence of {row.deposit_id} not recognised: {stated}")
    return "CC BY 4.0"


def tidy(text):
    return re.sub(r"\s+", " ", str(text)).strip()


def overall(rows, reps, default, deposits):
    in_pages = reps.material_family.isin(["normal", "UHPC", "geopolymer", "recycled", "mortar", "fiber", "HPC"])
    return {
        "rows": f"{len(rows):,}",
        "tests": f"{rows.obs_cluster.nunique():,}",
        "valued": f"{len(reps):,}",
        "default": f"{len(default):,}",
        "left_out": f"{len(reps) - len(default):,}",
        "rest": f"{(~in_pages).sum():,}",
        "overlap": f"{((reps.material_family == 'normal') & (reps.material_subfamily == 'SCC')).sum():,}",
        "deposits": str(len(deposits)),
        "papers": f"{rows.paper_level_source.nunique():,}",
        "columns": str(rows.shape[1]),
        "flags": str(sum(c.startswith("flag_") for c in rows.columns)),
        "mix": pct(1 - reps.flag_no_mix_kg.mean()),
        "age": pct(reps.age_d.notna().mean()),
        "countries": str(count_countries(reps.country)),
        "version": VERSION,
        "repo": REPO,
        "hf": HF,
        "kaggle": KAGGLE,
        "modelscope": MODELSCOPE,
        "pypi": PYPI,
        "doi": DOI,
    }


# ---------------------------------------------------------------- the cut face
def place(radii, width, height, seed):
    """Centres for circles that do not overlap: take and place, the largest first, as mesoscale concrete models do."""
    rng = np.random.default_rng(seed)
    centres = np.zeros((0, 2))
    done = np.zeros(0)
    for i, r in enumerate(radii):
        for _ in range(40):
            low, high = [r + 3, r + 3], [width - r - 3, height - r - 3]
            tries = rng.uniform(low, high, size=(4000, 2))
            if not i:
                gap = np.abs(tries - [width * 0.36, height * 0.45]).sum(axis=1)
            else:
                gap = (np.linalg.norm(tries[:, None] - centres[None], axis=2) - done).min(axis=1) - r
            free = np.flatnonzero(gap >= 2.5)
            if len(free):
                # large particles close to their neighbours, small ones wherever there is room
                best = free[np.argmin(gap[free])] if r > 14 else free[0]
                centres = np.vstack([centres, tries[best]])
                done = np.append(done, r)
                break
        else:
            raise SystemExit(f"cut face: no room for particle {i} (radius {r:.1f})")
    return centres


def pebble(x, y, area, rng):
    """Closed path of a rounded, slightly irregular particle around (x, y) with exactly this area."""
    r = math.sqrt(area / math.pi)
    if r < 4:
        return f"M{x - r:.1f} {y:.1f}a{r:.1f} {r:.1f} 0 1 0 {2 * r:.1f} 0a{r:.1f} {r:.1f} 0 1 0 {-2 * r:.1f} 0z"
    n = 9 if r < 20 else 12
    angle = (np.arange(n) + rng.uniform(-0.28, 0.28, n)) * 2 * math.pi / n
    radius = 1 + rng.uniform(-0.085, 0.085, n)
    p = np.column_stack([radius * np.cos(angle), radius * np.sin(angle)])
    before, after, second = np.roll(p, 1, 0), np.roll(p, -1, 0), np.roll(p, -2, 0)
    c1, c2 = p + (after - before) / 6, after - (second - p) / 6  # Catmull-Rom as cubic Bezier
    t = np.linspace(0, 1, 12, endpoint=False)[:, None, None]
    curve = (1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t**2 * c2 + t**3 * after
    q = curve.transpose(1, 0, 2).reshape(-1, 2)
    now = abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) / 2
    k = math.sqrt(area / now)
    p, c1, c2, after = (np.array([x, y]) + k * v for v in (p, c1, c2, after))
    path = f"M{p[0][0]:.1f} {p[0][1]:.1f}"
    for a, b, c in zip(c1, c2, after, strict=True):
        path += f"C{a[0]:.1f} {a[1]:.1f} {b[0]:.1f} {b[1]:.1f} {c[0]:.1f} {c[1]:.1f}"
    return path + "z"


def cut_face(deposits, width, height, fill, seed, cls, root, unit):
    """SVG of the dataset as a cut concrete face: one particle per deposit, area proportional to its records."""
    rng = np.random.default_rng(seed)
    per_row = fill * width * height / sum(d["count"] for d in deposits)
    areas = [max(d["count"] * per_row, math.pi * 1.6**2) for d in deposits]  # the smallest stay visible
    centres = place([math.sqrt(a / math.pi) * 1.09 for a in areas], width, height, seed)
    sand = "".join(
        f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}"/>'
        for x, y, r in zip(rng.uniform(3, 117, 46), rng.uniform(3, 117, 46), rng.uniform(0.5, 1.7, 46), strict=True)
    )
    out = [
        f'<svg class="face {cls}" viewBox="0 0 {width} {height}" aria-hidden="true">',
        f'<defs><pattern id="sand-{cls}" width="120" height="120" patternUnits="userSpaceOnUse">',
        f'<g class="sand">{sand}</g></pattern></defs>',
        f'<rect class="paste" width="{width}" height="{height}"/>',
        f'<rect fill="url(#sand-{cls})" width="{width}" height="{height}"/>',
    ]
    for d, area, (x, y) in zip(deposits, areas, centres, strict=True):
        r = math.sqrt(area / math.pi)
        tip = f"{d['title']}|{d['repository']}, {d['count']:,} {unit}"
        out.append(f'<a href="{root}sources/#{d["anchor"]}" tabindex="-1" data-tip="{escape(tip)}">')
        out.append(f'<path class="{d["cls"]}" d="{pebble(x, y, area, rng)}"/>')
        if r > 25:
            out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{min(20, r / 2.6):.1f}">{d["count"]:,}</text>')
        out.append("</a>")
    return Markup("".join(out) + "</svg>")


# ---------------------------------------------------------------- code and documents
def code(text, lexer):
    text = text.strip("\n")
    return Markup(highlight(text, get_lexer_by_name(lexer), HtmlFormatter(nowrap=False, cssclass="hl")))


def fenced(markdown, language, containing=""):
    blocks = re.findall(rf"^```{language}\n(.*?)^```", markdown, flags=re.S | re.M)
    return next(b for b in blocks if containing in b).strip("\n")


def run(source):
    """What a code example prints when it is run on the files in data/."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(source, "<example>", "exec"), {})  # noqa: S102 (examples written in this folder)
    return out.getvalue().strip()


def github_slug(heading):
    """GitHub's anchor for a heading (the same rule as in tests/test_docs.py)."""
    h = re.sub(r"<[^>]+>", "", re.sub(r"`([^`]*)`", r"\1", heading.strip()).lower())
    return "".join(ch for ch in h if ch.isalnum() or ch in " -_").replace(" ", "-")


def document(path, root, pages):
    """HTML of a file in docs/: headings get GitHub's anchors, links go to the page here or to the file on GitHub."""
    md = MarkdownIt("commonmark", {"html": True, "highlight": lambda t, lang, _: str(code(t, lang or "text"))})
    md.enable("table")
    source = (ROOT / "docs" / path).read_text(encoding="utf-8")
    tokens = md.parse(source)
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            token.attrSet("id", github_slug(tokens[i + 1].content))
        for child in token.children or []:
            if child.type == "link_open":
                target, _, anchor = child.attrGet("href").partition("#")
                if not target or re.match(r"[a-z]+:", target):
                    continue
                full = (ROOT / "docs" / target).resolve().relative_to(ROOT).as_posix()
                kind = "tree" if (ROOT / full).is_dir() else "blob"
                here = pages.get(full)
                where = f"{REPO}/{kind}/main/{full}" if here is None else root + here
                child.attrSet("href", where + (f"#{anchor}" if anchor else ""))
    html = md.renderer.render(tokens, md.options, {})
    fence = r'<pre><code class="language-\w+">(<div class="hl">.*?</div>)\s*</code></pre>'
    html = re.sub(fence, r"\1", html, flags=re.S)
    return Markup(html.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>"))


# ---------------------------------------------------------------- structured data
PERSON = {
    "@type": "Person",
    "name": "Yuyue Zhang",
    "email": EMAIL,
    "affiliation": {"@type": "CollegeOrUniversity", "name": "Department of Statistics, Purdue University"},
}
FILES = [
    ("records_core.parquet", "application/vnd.apache.parquet"),
    ("records_ext.parquet", "application/vnd.apache.parquet"),
    ("records_core.csv", "text/csv"),
    ("records_ext.csv", "text/csv"),
]


def variables():
    out = [
        {"@type": "PropertyValue", "name": "fc_MPa", "description": "compressive strength", "unitText": "MPa"},
        {"@type": "PropertyValue", "name": "age_d", "description": "age at testing", "unitText": "days"},
    ]
    names = dict(content.FIELDS)
    for c in cb.MIX:
        out.append({"@type": "PropertyValue", "name": c, "description": names[c].lower(), "unitText": "kg/m³"})
    return out


def dataset_ref(name, description, url):
    """A dataset as hasPart and isPartOf name it. Google reads it as a dataset of its own, so an @id is not enough."""
    return {
        "@type": "Dataset",
        "@id": f"{url}#dataset",
        "name": name,
        "description": description,
        "url": url,
        "license": "https://creativecommons.org/licenses/by-nc/4.0/",
        "creator": PERSON,
    }


def dataset(name, description, url, keywords, **more):
    return {
        **dataset_ref(name, description, url),
        "version": VERSION,
        "datePublished": "2026-11-28",
        "dateModified": DATE,
        "isAccessibleForFree": True,
        "keywords": keywords,
        "variableMeasured": variables(),
        "distribution": [
            {"@type": "DataDownload", "name": f, "encodingFormat": kind, "contentUrl": RAW + f} for f, kind in FILES
        ],
        **more,
    }


def webpage(path, name, image, main):
    """The page, to say which picture stands for it in search results."""
    picture = {"@type": "ImageObject", "url": f"{SITE}{image}.jpg", "width": 1280, "height": 670}
    page = {"@type": "WebPage", "@id": SITE + path, "url": SITE + path, "name": name}
    return {**page, "primaryImageOfPage": picture, "mainEntity": {"@id": main["@id"]}}


def graph(*nodes):
    text = json.dumps({"@context": "https://schema.org", "@graph": list(nodes)}, ensure_ascii=False)
    return Markup(text.replace("<", "\\u003c"))


def breadcrumbs(*items):
    steps = [("ConcreteBench", ""), *items]
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": SITE + path}
            for i, (name, path) in enumerate(steps, 1)
        ],
    }


def questions(html):
    """FAQPage entries from the rendered FAQ: one per second-level heading, the answer as plain text."""
    found = []
    for q, a in re.findall(r"<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|\Z)", str(html), flags=re.S):
        answer = Markup(re.sub(r'<div class="hl">.*?</div>|<table>.*?</table>', "", a, flags=re.S)).striptags()
        found.append(
            {
                "@type": "Question",
                "name": Markup(q).striptags(),
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            }
        )
    return {"@type": "FAQPage", "mainEntity": found}


# ---------------------------------------------------------------- pages
def fill(value, n):
    """Every {placeholder} of a text, or of the texts in a list or dict, from the numbers n."""
    if isinstance(value, str):
        return Markup(re.sub(r"\{(\w+)\}", lambda m: str(n[m[1]]), value))
    if isinstance(value, dict):
        return {k: fill(v, n) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [fill(v, n) for v in value]
    return value


def material(spec, rows, reps, default, by_id):
    choose = lambda table: table[eval(spec["where"], {"tests": table})]  # noqa: E731, S307 (filters from content.py)
    tests, kept = choose(reps), choose(default)
    counts = tests.deposit_id.value_counts()
    n = {
        "tests": f"{len(tests):,}",
        "rows": f"{len(choose(rows[rows.fc_MPa.notna()])):,}",
        "default": f"{len(kept):,}",
        "deposits": str(len(counts)),
        "papers": str(tests.paper_level_source.nunique()),
        "printed": f"{(tests.material_subfamily == '3DP').sum():,}",
        "overlap": f"{((tests.material_family == 'normal') & (tests.material_subfamily == 'SCC')).sum():,}",
        "what": spec["what"],
        "short": spec["short"],
    }
    source = (
        "import concretebench as cb\n\n"
        "tests = cb.load_tests()\n"
        f"{spec['var']} = tests[{spec['where']}]\n"
        f'print(f"{{len({spec["var"]}):,}} tests from {{{spec["var"]}.deposit_id.nunique()}} deposits")'
    )
    fields = [{"column": c, "name": name, "share": float(tests[c].notna().mean())} for c, name in content.FIELDS]
    texts = {k: fill(spec[k], n) for k in ("title", "dataset", "about", "name", "zh")}
    return {
        **spec,
        **texts,
        **fill(content.MATERIAL_PAGE, n),
        "h1": texts["title"].partition(" | ")[0],  # a search engine takes the one or the other as its title
        "n": n,
        "age": float(tests.age_d.notna().mean()),
        "mix": float(1 - tests.flag_no_mix_kg.mean()),
        "code": {"html": code(source, "python"), "plain": source, "output": run(source)},
        "fields": [f for f in fields if f["share"] > 0],
        "deposits": [{**deposit_entry(by_id.loc[i], c), "anchor": None} for i, c in counts.items()],
    }


# ---------------------------------------------------------------- the search page
def search_filter(column, values):
    """(mask of a table, the same filter as pandas code)"""
    if len(values) == 1:
        return lambda t: t[column] == values[0], f'tests["{column}"] == "{values[0]}"'
    return lambda t: t[column].isin(values), f'tests["{column}"].isin({json.dumps(values)})'


def search_data(reps, default, entries, deposits):
    """The columns of the tests that the search page reads: numbers as in data/, names as positions in a list."""
    number = lambda v: None if np.isnan(v) else int(v) if v == int(v) else float(v)  # noqa: E731

    def names(column):
        found = sorted(reps[column].dropna().unique())
        if len(found) > 10:
            raise SystemExit(f"search: {column} needs one digit per value")
        code = {name: str(i) for i, name in enumerate(found)}
        return {"names": found, "codes": "".join(reps[column].map(code).fillna("-"))}

    position = {name: i for i, name in enumerate(deposits.deposit_id)}
    keep = ("title", "creators", "year", "url", "repository", "cls", "licence")
    listed = [{"id": i, **{k: d[k] for k in keep}} for i, d in zip(deposits.deposit_id, entries, strict=True)]
    ids = reps.record_id.str[1:].astype(int)
    return {
        "release": VERSION,
        "deposits": listed,
        "id": [int(v) for v in np.diff(ids, prepend=0)],
        "deposit": [position[i] for i in reps.deposit_id],
        "left_out": "".join(np.where(reps.record_id.isin(set(default.record_id)), "0", "1")),
        "material_family": names("material_family"),
        "material_subfamily": names("material_subfamily"),
        "specimen_shape": names("specimen_shape"),
        "age_d": [number(v) for v in reps.age_d],
        "fc_MPa": [number(v) for v in reps.fc_MPa],
        "mix": {c: [number(v) for v in reps[c]] for c in cb.MIX},
    }


class Site:
    def __init__(self):
        env = Environment(
            loader=FileSystemLoader(HERE / "templates"),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=StrictUndefined,
        )
        env.globals.update(
            SITE=SITE,
            REPO=REPO,
            HF=HF,
            KAGGLE=KAGGLE,
            MODELSCOPE=MODELSCOPE,
            PYPI=PYPI,
            DOI=DOI,
            EMAIL=EMAIL,
            VERSION=VERSION,
            DATE=DATE,
            GOOGLE_META=GOOGLE_META,
            BING_META=BING_META,
            pct=pct,
        )
        self.env, self.paths = env, []

    def write(
        self,
        template,
        path,
        title,
        description,
        jsonld=None,
        lang="en",
        alternates=(),
        other=None,
        image=None,
        **context,
    ):
        root = "../" * path.count("/") or "./"
        if path == "404.html":
            root = SITE  # served at any depth
        page = {
            "path": path,
            "title": title,
            "description": description,
            "jsonld": jsonld,
            "image": image or "concrete-dataset",
            "alternates": alternates,
            "other": other if other is not None else ("" if lang == "zh" else "zh/"),
        }
        html = self.env.get_template(template).render(page=page, lang=lang, ui=content.UI[lang], root=root, **context)
        target = DIST / (path if path.endswith(".html") else path + "index.html")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        if path != "404.html":
            self.paths.append(path)


def check_links():
    """Every relative link and anchor of the built pages must exist in dist/."""
    ids, bad = {}, []
    for f in DIST.rglob("*.html"):
        text = f.read_text(encoding="utf-8")
        if "built-in method" in text or re.search(r"\{(rows|tests|deposits|papers|version|what|repo|hf|doi)\}", text):
            raise SystemExit(f"unfilled text in {f.relative_to(DIST)}")
        ids[f] = set(re.findall(r'\bid="([^"]+)"', text))
    for f in ids:
        for link in re.findall(r'(?:href|src)="([^"]+)"', f.read_text(encoding="utf-8")):
            link = link.replace(SITE, "/")
            if re.match(r"[a-z]+:", link):
                continue
            target, _, anchor = link.partition("#")
            target = target.partition("?")[0]
            place_ = DIST / target.lstrip("/") if target.startswith("/") else f.parent / target
            to = place_.resolve() if target else f.resolve()
            to = to / "index.html" if to.is_dir() else to
            if not to.exists() or (anchor and anchor not in ids.get(to, set())):
                bad.append(f"{f.relative_to(DIST)}: {link}")
    if bad:
        raise SystemExit("links that lead nowhere:\n  " + "\n  ".join(sorted(set(bad))))


def last_change():
    done = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=ROOT, capture_output=True, text=True, check=False)
    return done.stdout.strip() or datetime.date.today().isoformat()


def main():
    rows, reps, default, deposits = read_data()
    n = overall(rows, reps, default, deposits)
    by_id = deposits.set_index("deposit_id", drop=False)
    entries = [deposit_entry(d, d.rows_raw) for d in deposits.itertuples()]
    materials = [material(spec, rows, reps, default, by_id) for spec in content.MATERIALS]

    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(HERE / "static", DIST)
    site = Site()
    shutil.copy(ROOT / "llms.txt", DIST / "llms.txt")
    shutil.copy(ROOT / "docs" / "ConcreteBench.pdf", DIST)

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    quick, bib = fenced(readme, "python", "load_tests"), fenced(readme, "bibtex")
    quickstart = {"html": code(quick, "python"), "plain": quick, "output": run(quick)}
    bibtex = {"html": code(bib, "bibtex"), "plain": bib}
    repositories = [
        {"name": shown, "cls": cls, "count": int(deposits.repository.str.startswith(name).sum())}
        for name, shown, cls in REPOSITORIES
    ]
    keywords = ["concrete dataset", "concrete compressive strength dataset", "concrete compressive strength"]
    keywords += ["concrete strength data", "concrete mix design", "concrete mix proportions", "cement"]
    keywords += ["machine learning", "benchmark", "materials informatics", "UHPC", "geopolymer concrete"]
    keywords += ["recycled aggregate concrete", "self-compacting concrete", "mortar", "open data"]

    # home, English and Chinese
    name = "ConcreteBench: the largest open concrete compressive strength dataset"
    whole = dataset_ref(name, fill(content.HOME["en"], n)["summary"], SITE)
    parts = [dataset_ref(f"{m['dataset']} (ConcreteBench)", m["summary"], f"{SITE}{m['slug']}/") for m in materials]
    for lang, path in (("en", ""), ("zh", "zh/")):
        t = fill(content.HOME[lang], n)
        root, unit = "../" * path.count("/") or "./", content.UI[lang]["records"]
        about = dataset(
            whole["name"],
            t["summary"],
            SITE,
            keywords,
            alternateName="ConcreteBench",
            identifier=f"https://doi.org/{DOI}",
            sameAs=[f"https://doi.org/{DOI}", REPO, HF, KAGGLE, MODELSCOPE, PYPI],
            isBasedOn=[d["doi"] for d in entries],
            hasPart=parts,
            image=f"{SITE}concrete-dataset.jpg",
        )
        website = {
            "@type": "WebSite",
            "name": "ConcreteBench",
            "alternateName": SITE.split("/")[2],  # what a search engine may show if it does not take the name
            "url": SITE,
            "inLanguage": ["en", "zh-CN"],
        }
        site.write(
            "home.html",
            path,
            t["title"],
            t["description"],
            graph(website, webpage(path, t["title"], "concrete-dataset", about), about),
            lang,
            (("en", ""), ("zh", "zh/"), ("x-default", "")),
            t=t,
            materials=materials,
            repositories=repositories,
            quickstart=quickstart,
            bibtex=bibtex,
            cut_wide=cut_face(entries, 1120, 440, 0.6, 11, "wide", root, unit),
            cut_tall=cut_face(entries, 360, 480, 0.55, 5, "tall", root, unit),
        )

    # one page per material
    for m in materials:
        path = f"{m['slug']}/"
        part = dataset(
            f"{m['dataset']} (ConcreteBench)",
            m["summary"],
            SITE + path,
            [*m["keywords"], "compressive strength", "dataset", "machine learning"],
            isPartOf=whole,
            isBasedOn=[d["doi"] for d in m["deposits"]],
            image=f"{SITE}{m['slug']}.jpg",
        )
        jsonld = graph(webpage(path, m["title"], m["slug"], part), part, breadcrumbs((m["name"], path)))
        site.write(
            "material.html", path, m["title"], m["description"], jsonld, image=m["slug"], x=m, materials=materials
        )

    # the search page, English and Chinese
    filters = {key: search_filter(column, values) for key, _, _, column, values in content.SEARCH_MATERIALS}
    where = {
        key: {"column": column, "values": values, "python": filters[key][1]}
        for key, _, _, column, values in content.SEARCH_MATERIALS
    }
    both = (("en", "search/"), ("zh", "zh/search/"), ("x-default", "search/"))
    for lang in ("en", "zh"):
        s = fill(content.SEARCH[lang], n)
        path = s["path"]
        options = [
            {"key": key, "name": zh if lang == "zh" else en, "count": f"{int(filters[key][0](default).sum()):,}"}
            for key, en, zh, _, _ in content.SEARCH_MATERIALS
        ]
        used = ("found", "test", "source", "none", "crossed", "credit", "more", "failed")
        words = {k: s[k] for k in (*used, "families", "subfamilies", "shapes", "mix")} | {"materials": where}
        strings = Markup(json.dumps(words, ensure_ascii=False).replace("<", "\\u003c"))
        app = {
            "@type": "WebApplication",
            "name": s["h1"],
            "url": SITE + path,
            "description": s["description"],
            "applicationCategory": "ReferenceApplication",
            "browserRequirements": "Requires JavaScript",
            "isAccessibleForFree": True,
            "about": {"@id": f"{SITE}#dataset"},
        }
        jsonld = graph(app, breadcrumbs((content.UI[lang]["search"], path)))
        other = "search/" if lang == "zh" else "zh/search/"
        context = {"s": s, "n": n, "options": options, "strings": strings}
        site.write("search.html", path, s["title"], s["description"], jsonld, lang, both, other, **context)
    table = json.dumps(search_data(reps, default, entries, deposits), ensure_ascii=False, separators=(",", ":"))
    (DIST / "search" / "tests.json").write_text(table, encoding="utf-8")

    # the deposits
    s = fill(content.SOURCES, n)
    listing = {
        "@type": "ItemList",
        "name": s["h1"],
        "numberOfItems": len(entries),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": d["title"], "url": d["doi"]} for i, d in enumerate(entries, 1)
        ],
    }
    jsonld = graph(listing, breadcrumbs(("Sources", "sources/")))
    site.write("sources.html", "sources/", s["title"], s["description"], jsonld, s=s, deposits=entries)

    # documents
    pages = {"docs/USAGE.md": "usage/", "docs/FAQ.md": "faq/", "docs/FAQ_zh.md": "zh/faq/"}
    pages |= {"README.md": "", "docs/README_zh.md": "zh/"}
    both = (("en", "faq/"), ("zh", "zh/faq/"), ("x-default", "faq/"))
    body = document("USAGE.md", "../", pages)
    title = "Load concrete strength data in Python: ConcreteBench usage"
    about = "Install the loader, load the concrete strength tests as one pandas table, and split them without leakage."
    site.write("doc.html", "usage/", title, about, graph(breadcrumbs(("Usage", "usage/"))), body=body)
    body = document("FAQ.md", "../", pages)
    title = "Concrete strength dataset FAQ: size, licence, use | ConcreteBench"
    about = "How large ConcreteBench is, what it can be used for, how to load it in Python and what the licence allows."
    crumbs = breadcrumbs(("FAQ", "faq/"))
    site.write("doc.html", "faq/", title, about, graph(questions(body), crumbs), "en", both, "zh/faq/", body=body)
    body = document("FAQ_zh.md", "../../", pages)
    title = "混凝土抗压强度数据集常见问题：规模、许可、加载 | ConcreteBench"
    about = "ConcreteBench 有多大、能做什么、怎么在 Python 里加载、许可允许什么。"
    crumbs = breadcrumbs(("常见问题", "zh/faq/"))
    site.write("doc.html", "zh/faq/", title, about, graph(questions(body), crumbs), "zh", both, "faq/", body=body)

    site.write("404.html", "404.html", "Page not found | ConcreteBench", "This page does not exist.")
    changed = last_change()
    urls = "".join(f"  <url><loc>{SITE}{p}</loc><lastmod>{changed}</lastmod></url>\n" for p in site.paths)
    urlset = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?>\n{urlset}\n{urls}</urlset>\n'
    (DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")
    check_links()
    print(f"built {len(site.paths)} pages in {DIST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
