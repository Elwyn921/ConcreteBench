"""The pictures of the website: the dataset as a sawn concrete cube, and the icon.

Every large stone in the cube is one public deposit. Its area is proportional to the number of records, its colour is
the repository, and the 81 stones are shared out over the three visible faces. On the picture of a material page only
the deposits with tests of that material keep their colour. The small grey grains are only sand.

Run by hand when data/ changes, the results are committed: python site/cube.py (needs Pillow and SciPy, about 40 s).
"""

import math
from pathlib import Path

import content
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import build

STATIC = Path(__file__).resolve().parent / "static"
SIDE = 1400  # texture pixels along one face
STONES = {
    "c-mendeley": "#2a74c9",
    "c-zenodo": "#0e9a83",
    "c-figshare": "#e08a1c",
    "c-github": "#8257d6",
    "c-uci": "#d93f57",
    "c-daks": "#7f9a2c",
    "c-article": "#5d6975",
}
PLAIN = "#808a94"  # a stone without colour
SAND = ["#8d8a84", "#a79c8b", "#77787a", "#e4e2dc", "#6b6660", "#b9a98f"]
BACKGROUNDS = {  # centre and corners, per page
    "concrete-dataset": ("#f6c65b", "#eda52f"),
    "normal-concrete-dataset": ("#9ccbf0", "#4b93d3"),
    "uhpc-dataset": ("#234a76", "#0d1f35"),
    "geopolymer-concrete-dataset": ("#f0a07a", "#cf5f38"),
    "recycled-aggregate-concrete-dataset": ("#b5d88b", "#6ea34a"),
    "mortar-3d-printed-concrete-dataset": ("#b7a0ea", "#7455bf"),
    "fiber-reinforced-concrete-dataset": ("#f49aa9", "#d5506a"),
    "self-compacting-concrete-dataset": ("#7fd8d2", "#279c99"),
}


def linear(colour):
    return (np.array([int(colour[i : i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2


def unit(v):
    return np.asarray(v, float) / np.linalg.norm(v)


# ---------------------------------------------------------------- the faces
def stone(area, rng):
    """Outline of a slightly angular, slightly long particle with exactly this area, around (0, 0)."""
    n = int(rng.integers(8, 12))
    angle = (np.arange(n) + rng.uniform(-0.3, 0.3, n)) * 2 * math.pi / n
    radius, stretch = 1 + rng.uniform(-0.13, 0.13, n), rng.uniform(1.0, 1.28)
    p = np.column_stack([radius * np.cos(angle) * stretch, radius * np.sin(angle) / stretch])
    for _ in range(2):  # cut the corners, keep the facets
        q = np.roll(p, -1, 0)
        p = np.stack([0.8 * p + 0.2 * q, 0.2 * p + 0.8 * q], 1).reshape(-1, 2)
    turn = rng.uniform(0, 2 * math.pi)
    p = p @ np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
    now = abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) / 2
    return p * math.sqrt(area / now)


def drawn(outline, size):
    image = Image.new("L", (size, size))
    ImageDraw.Draw(image).polygon([tuple(v) for v in outline * size], fill=255)
    return np.asarray(image) > 0


def place(deposits, per_record, rng, size=350, gap=0.010):
    """Take the stones from large to small and place each where it touches no other; None if one finds no room."""
    taken, placed = np.zeros((size, size), bool), []
    for count, repository, deposit in deposits:
        area = max(count * per_record, math.pi * 0.0065**2)  # the smallest stay visible
        for attempt in range(6000):
            if attempt % 60 == 0:
                shape = stone(area, rng)
            reach = np.abs(shape).max(0) + gap
            if (reach > 0.5).any():
                continue
            outline = shape + rng.uniform(reach, 1 - reach)
            mask = drawn(outline, size)
            if not (mask & taken).any():
                taken |= ndi.binary_dilation(mask, iterations=round(gap * size * 0.8))
                placed.append((outline, repository, deposit))
                break
        else:
            return None
    return placed


def noise(rng, *layers):
    """Sum of smooth random fields. layers: (size of the features in pixels, weight)."""
    total = 0
    for sigma, weight in layers:
        step = max(1, int(sigma // 3))
        n = SIDE // step + 1
        field = ndi.gaussian_filter(rng.standard_normal((n, n)), sigma / step, mode="wrap")
        if step > 1:
            field = ndi.zoom(field, SIDE / (n - 1), order=1)
        total = total + weight * field[:SIDE, :SIDE] / field.std()
    return total


def texture(stones, rng):
    """One face: an array of colour (3), colour with plain stones (3), slope (2), gloss (1), and the deposit of a pixel.

    The deposit is an empty string where there is no stone.
    """
    colour = np.ones((SIDE, SIDE, 3)) * linear("#cfcfca")
    colour *= (1 + 0.055 * noise(rng, (1.2, 0.5), (7, 0.6), (60, 0.8)))[..., None]
    height, gloss = 0.35 * noise(rng, (1.6, 1.0), (5, 0.7)), np.full((SIDE, SIDE), 0.03)

    grains, cover = Image.new("RGB", (SIDE, SIDE)), Image.new("L", (SIDE, SIDE))
    draw_grain, draw_cover = ImageDraw.Draw(grains), ImageDraw.Draw(cover)
    for _ in range(5200):
        x, y = rng.uniform(0, SIDE, 2)
        r = rng.uniform(1.4, 3.2) if rng.random() < 0.8 else rng.uniform(3.2, 7.5)
        e = rng.uniform(0.7, 1.3)
        fill, box = rng.choice(SAND), [x - r * e, y - r / e, x + r * e, y + r / e]
        draw_grain.ellipse(box, fill=fill)
        draw_cover.ellipse(box, fill=int(rng.uniform(110, 215)))
    alpha = ndi.gaussian_filter(np.asarray(cover) / 255, 0.6)[..., None]
    colour = colour * (1 - alpha) + (np.asarray(grains) / 255) ** 2.2 * alpha

    pores = Image.new("L", (SIDE, SIDE))
    draw_pore = ImageDraw.Draw(pores)
    for _ in range(95):
        x, y = rng.uniform(0, SIDE, 2)
        r = rng.uniform(1.5, 4) if rng.random() < 0.75 else rng.uniform(4, 9)
        draw_pore.ellipse([x - r, y - r, x + r, y + r], fill=255)
    pore = ndi.gaussian_filter(np.asarray(pores) / 255, 0.9)
    colour, height = colour * (1 - 0.72 * pore[..., None]), height - 5 * pore

    plain, owner = colour.copy(), np.full((SIDE, SIDE), -1)
    for i, (outline, repository, _) in enumerate(stones):
        inside = ndi.distance_transform_edt(drawn(outline, SIDE))
        alpha = np.clip(inside / 1.6, 0, 1)[..., None]
        bright = rng.uniform(0.86, 1.18)
        vein = 0.10 * np.exp(-np.abs(noise(rng, (26, 1), (9, 0.35))) * 9)[..., None]
        tone = bright * (1 + 0.10 * noise(rng, (2, 0.5), (9, 0.6), (34, 0.9)))[..., None]
        rim = 0.62 + 0.38 * np.clip(inside / 5, 0, 1)[..., None]
        colour = colour * (1 - alpha) + np.clip((linear(STONES[repository]) * tone + vein) * rim, 0, 1) * alpha
        plain = plain * (1 - alpha) + np.clip((linear(PLAIN) * tone + vein) * rim, 0, 1) * alpha
        owner[inside > 0] = i
        raised = 2.6 * np.clip(inside / 9, 0, 1) ** 0.5 + 0.10 * noise(rng, (3, 1))
        height = height * (1 - alpha[..., 0]) + raised * alpha[..., 0]
        gloss = gloss * (1 - alpha[..., 0]) + 0.30 * alpha[..., 0]
    down, across = np.gradient(ndi.gaussian_filter(height, 0.8))
    layers = np.dstack([np.clip(colour, 0, 1), np.clip(plain, 0, 1), across, down, gloss])
    return layers.astype(np.float32), np.array([d for *_, d in stones] + [""])[owner]


def faces(fill=0.56, seed=11):
    """Textures of the right, top and left face. All three have the same scale: equal areas are equal counts."""
    *_, deposits = build.read_data()
    entries = [(d.rows_raw, build.deposit_entry(d, d.rows_raw)["cls"], d.deposit_id) for d in deposits.itertuples()]
    share, load = [[], [], []], [0, 0, 0]
    for item in sorted(entries, key=lambda d: d[:2], reverse=True):
        lightest = int(np.argmin(load))
        share[lightest].append(item)
        load[lightest] += item[0]
    rng, per_record = np.random.default_rng(seed), fill * 3 / sum(load)
    out = []
    for side in (share[2], share[0], share[1]):
        while (placed := place(side, per_record, rng)) is None:
            pass
        out.append(texture(placed, rng))
    return out


# ---------------------------------------------------------------- the picture
def sample(tex, u, v):
    x, y = np.clip(u, 0, 1) * (SIDE - 1.001), np.clip(v, 0, 1) * (SIDE - 1.001)
    i, j = x.astype(int), y.astype(int)
    f, g = (x - i)[:, None], (y - j)[:, None]
    above = tex[j, i] * (1 - f) + tex[j, i + 1] * f
    below = tex[j + 1, i] * (1 - f) + tex[j + 1, i + 1] * f
    return above * (1 - g) + below * g


def shadow(floor, on_floor, light, rows, columns):
    """Share of a soft light that the cube hides, on every fourth pixel and enlarged again."""
    points, inside = floor.reshape(rows, columns, 3)[::4, ::4], on_floor.reshape(rows, columns)[::4, ::4]
    small, rng = points.shape[:2], np.random.default_rng(5)
    points, hidden = points.reshape(-1, 3), np.zeros(small[0] * small[1])
    for _ in range(140):
        ray = unit(light + rng.normal(0, 0.085, 3))
        one, two = (-1 - points) / ray, (1 - points) / ray
        hidden += (np.minimum(one, two).max(1) < np.maximum(one, two).min(1) - 1e-3) & inside.ravel()
    soft = ndi.gaussian_filter(hidden.reshape(small) / 140, rows / 4 * 0.006).astype(np.float32)
    return np.asarray(Image.fromarray(soft).resize((columns, rows), Image.BILINEAR)).ravel()


def scene(textures, width, height, zoom):
    """What does not depend on the colours: which ray meets which point of the cube, and how much light arrives there.

    The cube reaches from -1 to 1, stands on a floor and is seen from its corner. Four rays make a pixel.
    """
    columns, rows = width * 2, height * 2
    eye = np.array([5.6, 4.3, 6.5])
    ahead = unit(np.array([0, -0.10, 0]) - eye)
    right = unit(np.cross(ahead, [0, 1, 0]))
    up = np.cross(right, ahead)
    scale = math.tan(math.radians(12.2)) / zoom / min(columns, rows)
    y, x = np.mgrid[0:rows, 0:columns]
    across, upward = (2 * x + 1 - columns) * scale, (rows - 2 * y - 1) * scale + 0.006
    ray = (ahead + across.reshape(-1, 1) * right + upward.reshape(-1, 1) * up).astype(np.float32)
    ray /= np.linalg.norm(ray, axis=1, keepdims=True)
    light, fill = unit([0.10, 1.0, 0.72]), unit([1.0, 0.25, 0.1])

    far = np.clip(np.hypot((x / columns - 0.5) * columns / rows, y / rows - 0.42) / 0.85, 0, 1).ravel()
    distance = (-1 - eye[1]) / np.minimum(ray[:, 1], -1e-6)
    floor, on_floor = eye + distance[:, None] * ray, (ray[:, 1] < -1e-6) & (distance < 60)
    gap = np.hypot(np.maximum(np.abs(floor[:, 0]) - 1, 0), np.maximum(np.abs(floor[:, 2]) - 1, 0))
    contact = np.where(on_floor, 1 - 0.45 * np.exp(-gap / 0.16), 1)
    dark = (1 - 0.62 * shadow(floor, on_floor, light, rows, columns)) * contact

    # per axis: the directions of the texture coordinates of that face
    along = {0: ([0, 0, -1], [0, -1, 0]), 1: ([1, 0, 0], [0, 0, 1]), 2: ([1, 0, 0], [0, -1, 0])}
    parts = []
    for axis, (tex, owner) in enumerate(textures):
        distance = (1 - eye[axis]) / ray[:, axis]
        point, others = eye + distance[:, None] * ray, [i for i in range(3) if i != axis]
        hit = (distance > 0) & (np.abs(point[:, others]) <= 1).all(1)
        p, (du, dv) = point[hit], map(np.array, along[axis])
        u, v = np.clip((p @ du + 1) / 2, 0, 1), np.clip((p @ dv + 1) / 2, 0, 1)
        s = sample(tex, u, v)
        normal = np.eye(3)[axis] - 0.42 * (s[:, 6:7] * du + s[:, 7:8] * dv)
        for i in others:  # rounded edges catch the light
            edge = np.clip((np.abs(p[:, i]) - 0.975) / 0.025, 0, 1)
            normal[:, i] += np.sign(p[:, i]) * edge**2 * 0.9
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        half = light - ray[hit]
        half /= np.linalg.norm(half, axis=1, keepdims=True)
        shade = 0.30 + 0.92 * np.clip(normal @ light, 0, None) + 0.16 * np.clip(normal @ fill, 0, None)
        if axis != 1:
            shade *= 1 - 0.28 * np.exp(-(p[:, 1] + 1) / 0.35)  # darker near the floor
        shine = 0.9 * s[:, 8] * np.clip((normal * half).sum(1), 0, 1) ** 46
        nearest = owner[np.rint(v * (SIDE - 1)).astype(int), np.rint(u * (SIDE - 1)).astype(int)]
        parts.append((hit, s[:, :3], s[:, 3:6], nearest, shade, shine))
    return (rows, columns), far, dark, parts


def picture(view, background, lit=None):
    """The scene in colour. lit: the deposits whose stones keep their colour, all of them if None."""
    (rows, columns), far, dark, parts = view
    centre, corner = map(linear, background)
    image = (centre * (1 - far[:, None]) + corner * far[:, None]) * dark[:, None]
    for hit, colour, plain, owner, shade, shine in parts:
        shown = colour if lit is None else np.where(np.isin(owner, sorted(lit))[:, None], colour, plain)
        image[hit] = shown * shade[:, None] + shine[:, None]
    image = np.clip(image / (1 + 0.10 * image), 0, 1) ** (1 / 2.2) * 255
    image += np.random.default_rng(1).uniform(
        -1, 1, (len(image), 1)
    )  # a little grain, so that the background has no steps
    whole = Image.fromarray(np.clip(image + 0.5, 0, 255).astype(np.uint8).reshape(rows, columns, 3))
    return whole.resize((columns // 2, rows // 2), Image.LANCZOS)


# ---------------------------------------------------------------- the icon
def icon():
    """The cube with a few large stones, for 16 to 192 pixels: [(colour, outline)] on a square of 96."""
    middle, top, bottom, high, low = map(np.array, ([48, 50], [48, 4], [48, 96], [6, 27], [6, 73]))
    mirror = np.array([96, 0])
    right_high, right_low = np.abs(mirror - high), np.abs(mirror - low)
    shapes = [
        ("#e6e9eb", np.array([high, top, right_high, middle])),
        ("#c6ccd1", np.array([high, middle, bottom, low])),
        ("#98a1aa", np.array([middle, right_high, right_low, bottom])),
    ]
    sides = [  # corner, first and second edge, stones: place along both edges, area, colour
        (high, top - high, middle - high, [(0.36, 0.55, 0.26, "#0e9a83"), (0.78, 0.30, 0.09, "#e08a1c")]),
        (high, middle - high, low - high, [(0.60, 0.40, 0.30, "#2a74c9"), (0.22, 0.76, 0.10, "#d93f57")]),
        (middle, right_high - middle, bottom - middle, [(0.38, 0.62, 0.27, "#0e9a83"), (0.76, 0.24, 0.11, "#e08a1c")]),
    ]
    rng = np.random.default_rng(3)
    for corner, one, two, stones in sides:
        for u, v, area, colour in stones:
            outline = stone(area, rng) + [u, v]
            shapes.append((colour, corner + outline[:, :1] * one + outline[:, 1:] * two))
    return shapes


def save_icon(ground="#f2b63f"):
    shapes = [(colour, (outline - 48) * 0.8 + 48) for colour, outline in icon()]
    paths = [(colour, "L".join(f"{x:.1f} {y:.1f}" for x, y in outline)) for colour, outline in shapes]
    body = "".join(f'<path fill="{colour}" d="M{path}z"/>' for colour, path in paths)
    tile = f'<rect width="96" height="96" rx="20" fill="{ground}"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96">{tile}{body}</svg>\n'
    (STATIC / "favicon.svg").write_text(svg, encoding="utf-8")
    large = Image.new("RGBA", (1536, 1536))
    draw = ImageDraw.Draw(large)
    draw.rounded_rectangle([0, 0, 1535, 1535], 320, fill=ground)
    for colour, outline in shapes:
        draw.polygon([tuple(v) for v in outline * 16], fill=colour)
    large.resize((192, 192), Image.LANCZOS).save(STATIC / "icon-192.png", optimize=True)
    large.resize((48, 48), Image.LANCZOS).save(STATIC / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])


def main():
    _, tests, *_ = build.read_data()
    lit = {m["slug"]: set(tests[eval(m["where"], {"tests": tests})].deposit_id) for m in content.MATERIALS}
    view = scene(faces(), 1280, 670, 1.22)
    for name, background in BACKGROUNDS.items():
        shown = picture(view, background, lit.get(name))
        shown.save(STATIC / f"{name}.jpg", quality=86, optimize=True, progressive=True)
    save_icon()


if __name__ == "__main__":
    main()
