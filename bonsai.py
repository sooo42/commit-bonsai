#!/usr/bin/env python3
"""Commit Bonsai — grow a deterministic bonsai from any word.

Same word, same tree. Different word, different tree.
Standard library only.

Examples:
    python3 bonsai.py hello-world
    python3 bonsai.py sakura --season autumn
    python3 bonsai.py my-name --svg my-tree.svg
    python3 bonsai.py orbit --animate
"""

from __future__ import annotations

import argparse
import hashlib
import math
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path

SEASONS = {
    "spring": {
        "sky": ("#fdf6ec", "#f7e8e4"),
        "ground": "#e7dcc8",
        "pot": "#8a5a44",
        "pot_dark": "#6f4634",
        "leaves": ["#f2a7bb", "#f7c3d0", "#e98aa5", "#fff0f3"],
        "leaf_chance": 0.92,
        "glyph": "*",
        "ansi": "\033[95m",
    },
    "summer": {
        "sky": ("#eef7ee", "#dcefe2"),
        "ground": "#d8e2c8",
        "pot": "#5d6f5a",
        "pot_dark": "#47573f",
        "leaves": ["#2f7d5b", "#43a06f", "#7fbf7a", "#1f5c40"],
        "leaf_chance": 1.0,
        "glyph": "@",
        "ansi": "\033[32m",
    },
    "autumn": {
        "sky": ("#fdf3e3", "#f6e3c8"),
        "ground": "#e5d3ae",
        "pot": "#7a4a35",
        "pot_dark": "#5f3826",
        "leaves": ["#d96f32", "#e9a13b", "#b84a2b", "#f2c14e"],
        "leaf_chance": 0.9,
        "glyph": "o",
        "ansi": "\033[33m",
    },
    "winter": {
        "sky": ("#eef3f7", "#dde8ef"),
        "ground": "#eef2f4",
        "pot": "#4c5a66",
        "pot_dark": "#394650",
        "leaves": ["#ffffff", "#dfeaf2", "#c9d9e6"],
        "leaf_chance": 0.28,
        "glyph": ".",
        "ansi": "\033[97m",
    },
}

WIDTH, HEIGHT = 1000, 700
RESET = "\033[0m"
BARK = "\033[33m"


@dataclass(frozen=True)
class Segment:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    depth: int


@dataclass(frozen=True)
class Leaf:
    x: float
    y: float
    r: float
    rotation: float
    color: str


@dataclass(frozen=True)
class Decoration:
    """Seasonal extras: spring flowers, summer fireflies, autumn fruit, winter snow."""
    x: float
    y: float
    r: float
    kind: str
    color: str


@dataclass(frozen=True)
class Tree:
    seed: str
    season: str
    style: str
    style_label: str
    leaf_shape: str
    leaf_shape_label: str
    pot_half_width: float
    pot_height: float
    segments: tuple[Segment, ...]
    leaves: tuple[Leaf, ...]
    decorations: tuple[Decoration, ...]


# Tree archetypes. The word picks one, so different words differ at a
# glance (lean, height, canopy width, leaf size), not just in detail.
# Ranges: lean, trunk length/width, branch spread, length decay, bend,
# sideways drift, leaf scale, leaf density, 3-way split chance, depth,
# droop (how much branches arc downward), possible leaf shapes.
STYLES = [
    ("upright", "直幹", (0.02, 0.14), (150, 190), (22, 30), (0.55, 0.80),
     (0.70, 0.78), (0.25, 0.45), (0.0, 0.03), (0.90, 1.15), (0.90, 1.10), 0.10, 6,
     0.005, ("ellipse", "round", "star")),
    ("windswept", "吹き流し", (0.35, 0.60), (120, 160), (20, 28), (0.50, 0.75),
     (0.68, 0.76), (0.40, 0.70), (0.08, 0.16), (0.80, 1.05), (0.80, 1.05), 0.12, 6,
     0.02, ("ellipse", "willow")),
    ("round", "丸樹冠", (0.0, 0.10), (80, 115), (24, 34), (0.95, 1.30),
     (0.72, 0.82), (0.20, 0.40), (0.0, 0.02), (1.15, 1.50), (1.10, 1.40), 0.25, 6,
     0.01, ("round", "ellipse")),
    ("tall", "高木", (0.0, 0.08), (175, 205), (15, 21), (0.32, 0.50),
     (0.64, 0.70), (0.15, 0.30), (0.0, 0.02), (0.65, 0.90), (0.65, 0.90), 0.05, 6,
     0.0, ("needle", "ellipse")),
    ("cascade", "懸崖", (0.75, 1.05), (110, 145), (20, 28), (0.45, 0.70),
     (0.70, 0.78), (0.35, 0.60), (0.10, 0.20), (0.85, 1.10), (0.90, 1.15), 0.10, 6,
     0.05, ("ellipse", "pad")),
    ("broom", "箒立ち", (0.0, 0.06), (70, 100), (18, 26), (0.70, 1.00),
     (0.68, 0.76), (0.10, 0.25), (0.0, 0.01), (0.80, 1.00), (1.00, 1.30), 0.45, 5,
     0.005, ("round", "star")),
    ("pine", "松", (0.08, 0.28), (110, 150), (24, 34), (1.05, 1.40),
     (0.54, 0.64), (0.30, 0.55), (0.02, 0.06), (1.00, 1.30), (1.20, 1.60), 0.30, 5,
     0.0, ("pad", "needle")),
    ("weeping", "枝垂れ", (0.0, 0.12), (130, 170), (18, 26), (0.80, 1.10),
     (0.78, 0.86), (0.15, 0.30), (0.0, 0.02), (1.00, 1.30), (1.10, 1.40), 0.20, 6,
     0.09, ("willow",)),
    ("twin", "双幹", (0.0, 0.10), (130, 170), (20, 28), (0.55, 0.85),
     (0.68, 0.76), (0.25, 0.45), (0.0, 0.02), (0.85, 1.10), (0.90, 1.15), 0.12, 6,
     0.01, ("ellipse", "round", "star")),
    ("literati", "文人", (0.05, 0.20), (205, 245), (10, 15), (0.25, 0.42),
     (0.60, 0.68), (0.60, 1.00), (0.01, 0.04), (0.60, 0.85), (0.50, 0.75), 0.05, 5,
     0.0, ("needle", "ellipse")),
]

LEAF_SHAPES = {
    "ellipse": ("楕円葉", "*"),
    "round": ("丸葉", "o"),
    "needle": ("針葉", "#"),
    "willow": ("柳葉", "|"),
    "star": ("星葉", "+"),
    "pad": ("平葉", "="),
}


def _rng(text: str) -> random.Random:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def grow(seed: str, season: str = "spring") -> Tree:
    """Grow a tree deterministically from *seed*.

    The word alone decides the tree's shape and style; the season only
    changes the leaves, so the same word keeps its silhouette all year.
    """
    if season not in SEASONS:
        raise ValueError(f"unknown season: {season!r} (choose from {', '.join(SEASONS)})")
    seed = seed.strip() or "hello-world"
    palette = SEASONS[season]
    rand = _rng(seed)                      # shape stream
    leaf_rand = _rng(f"{season}:{seed}")   # leaf stream

    style = STYLES[int(rand.random() * len(STYLES))]
    (style_name, style_label, lean_r, length_r, width_r, spread_r, decay_r,
     bend_r, drift_r, leaf_scale_r, density_r, three_chance, depth,
     droop, leaf_shapes) = style
    direction = -1 if rand.random() < 0.5 else 1

    def pick(rng_range: tuple[float, float]) -> float:
        return rng_range[0] + rand.random() * (rng_range[1] - rng_range[0])

    lean = pick(lean_r) * direction
    trunk_length = pick(length_r)
    trunk_width = pick(width_r)
    spread_base = pick(spread_r)
    decay = pick(decay_r)
    bend_mag = pick(bend_r)
    drift = pick(drift_r) * direction
    leaf_scale = pick(leaf_scale_r)
    density = pick(density_r)
    leaf_shape = leaf_shapes[int(rand.random() * len(leaf_shapes))]
    pot_half_width = 100 + rand.random() * 70
    pot_height = 50 + rand.random() * 40
    offset_u = rand.random()
    if style_name == "cascade":
        base_x = WIDTH / 2 - direction * (60 + 40 * offset_u)
    elif style_name == "windswept":
        base_x = WIDTH / 2 - direction * 40 * offset_u
    else:
        base_x = WIDTH / 2 + (offset_u - 0.5) * 60
    base_y = HEIGHT - 148

    segments: list[Segment] = []
    leaves: list[Leaf] = []

    def add_leaves(x: float, y: float, count: int) -> None:
        for _ in range(count):
            if leaf_rand.random() > palette["leaf_chance"]:
                continue
            rotation = leaf_rand.random() * 180
            if leaf_shape == "willow":
                rotation = 55 + rotation / 180 * 70   # hang downward
            elif leaf_shape == "pad":
                rotation = (rotation - 90) * 0.25     # stay near-horizontal
            leaves.append(
                Leaf(
                    x=x + (leaf_rand.random() - 0.5) * 42 * leaf_scale,
                    y=y + (leaf_rand.random() - 0.5) * 34 * leaf_scale,
                    r=(5 + leaf_rand.random() * 11) * leaf_scale,
                    rotation=rotation,
                    color=leaf_rand.choice(palette["leaves"]),
                )
            )

    def branch(x: float, y: float, angle: float, length: float, width: float, depth: int) -> None:
        bend = (rand.random() - 0.5) * bend_mag
        steps = 4
        cx, cy, a = x, y, angle
        for i in range(steps):
            # droop amplifies the deviation from vertical, so branches
            # arc outward and downward (weeping / cascade styles)
            a += bend / steps + (rand.random() - 0.5) * 0.08 + (a + math.pi / 2) * droop
            nx = cx + math.cos(a) * (length / steps)
            ny = cy + math.sin(a) * (length / steps)
            segments.append(Segment(cx, cy, nx, ny, width * (1 - i / (steps * 1.6)), depth))
            cx, cy = nx, ny

        if depth <= 0 or width < 1.1:
            count = int((3 + int(leaf_rand.random() * 4)) * density + 0.5)
            add_leaves(cx, cy, max(1, count))
            return

        children = 3 if rand.random() < three_chance else 2
        for i in range(children):
            spread = (i / (children - 1) - 0.5) * spread_base * (0.7 + rand.random() * 0.6)
            if spread * direction > 0:
                spread *= 1.25  # branches reach further downwind
            branch(
                cx,
                cy,
                a + spread + drift + (rand.random() - 0.5) * 0.18,
                length * (decay + (rand.random() - 0.5) * 0.12),
                width * 0.68,
                depth - 1,
            )
        if depth <= 3 and rand.random() < 0.7:
            add_leaves(cx, cy, 1)

    if style_name == "twin":
        branch(base_x - 18, base_y, -math.pi / 2 + lean - 0.16,
               trunk_length * 0.88, trunk_width * 0.78, depth)
        branch(base_x + 18, base_y, -math.pi / 2 + lean + 0.20,
               trunk_length * 0.66, trunk_width * 0.58, depth)
    else:
        branch(base_x, base_y, -math.pi / 2 + lean, trunk_length, trunk_width, depth)

    # Keep the whole canopy in frame without changing its shape.
    xs = [s.x1 for s in segments] + [s.x2 for s in segments] + [leaf.x for leaf in leaves]
    ys = [s.y1 for s in segments] + [s.y2 for s in segments] + [leaf.y for leaf in leaves]
    scale = 1.0
    if min(ys) < 30:
        scale = min(scale, (base_y - 30) / (base_y - min(ys)))
    if min(xs) < 40:
        scale = min(scale, (base_x - 40) / (base_x - min(xs)))
    if max(xs) > WIDTH - 40:
        scale = min(scale, (WIDTH - 40 - base_x) / (max(xs) - base_x))
    if scale < 1.0:
        segments = [
            Segment(base_x + (s.x1 - base_x) * scale, base_y + (s.y1 - base_y) * scale,
                    base_x + (s.x2 - base_x) * scale, base_y + (s.y2 - base_y) * scale,
                    s.width * scale, s.depth)
            for s in segments
        ]
        leaves = [
            Leaf(base_x + (leaf.x - base_x) * scale, base_y + (leaf.y - base_y) * scale,
                 leaf.r * scale, leaf.rotation, leaf.color)
            for leaf in leaves
        ]

    # Seasonal decorations, sprinkled over the leaves.
    deco_kind, deco_chance, deco_colors = {
        "spring": ("flower", 0.10, ["#fff0f3", "#f7c3d0", "#e98aa5"]),
        "summer": ("firefly", 0.03, ["#ffe89a"]),
        "autumn": ("fruit", 0.07, ["#c0392b", "#e67e22", "#d4ac0d"]),
        "winter": ("snow", 0.12, ["#ffffff"]),
    }[season]
    decorations: list[Decoration] = []
    for leaf in leaves:
        if leaf_rand.random() > deco_chance:
            continue
        decorations.append(Decoration(
            x=leaf.x + (leaf_rand.random() - 0.5) * 20,
            y=leaf.y + (leaf_rand.random() - 0.5) * 16,
            r=4 + leaf_rand.random() * 5,
            kind=deco_kind,
            color=deco_colors[int(leaf_rand.random() * len(deco_colors))],
        ))

    return Tree(seed=seed, season=season, style=style_name, style_label=style_label,
                leaf_shape=leaf_shape, leaf_shape_label=LEAF_SHAPES[leaf_shape][0],
                pot_half_width=pot_half_width, pot_height=pot_height,
                segments=tuple(segments), leaves=tuple(leaves),
                decorations=tuple(decorations))


def _leaf_svg(shape: str, leaf: Leaf) -> str:
    """One leaf as SVG, in the tree's leaf shape."""
    x, y, r, rot = leaf.x, leaf.y, leaf.r, leaf.rotation
    transform = f'transform="rotate({rot:.0f} {x:.1f} {y:.1f})"'
    if shape == "round":
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.82:.1f}" '
                f'fill="{leaf.color}" opacity="0.92"/>')
    if shape == "needle":
        # a fan of three needles
        lines = []
        for da in (-0.5, 0.0, 0.5):
            a = math.radians(rot) + da
            lines.append(f'M{x:.1f} {y:.1f} L{x + math.cos(a) * r * 2.1:.1f} '
                         f'{y + math.sin(a) * r * 2.1:.1f}')
        return (f'<path d="{" ".join(lines)}" stroke="{leaf.color}" stroke-width="2.4" '
                f'stroke-linecap="round" opacity="0.92" fill="none"/>')
    if shape == "star":
        points = []
        for i in range(10):
            a = math.radians(rot) + i * math.pi / 5
            rad = r * 1.15 if i % 2 == 0 else r * 0.5
            points.append(f"{x + math.cos(a) * rad:.1f},{y + math.sin(a) * rad:.1f}")
        return (f'<polygon points="{" ".join(points)}" fill="{leaf.color}" opacity="0.92"/>')
    rx, ry = {"willow": (r * 1.9, r * 0.26), "pad": (r * 1.75, r * 0.40)}.get(
        shape, (r, r * 0.62))
    return (f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="{leaf.color}" opacity="0.92" {transform}/>')


def _decoration_svg(deco: Decoration) -> str:
    x, y, r = deco.x, deco.y, deco.r
    if deco.kind == "flower":
        petals = "".join(
            f'<circle cx="{x + math.cos(i * math.pi * 2 / 5) * r * 0.62:.1f}" '
            f'cy="{y + math.sin(i * math.pi * 2 / 5) * r * 0.62:.1f}" r="{r * 0.58:.1f}" '
            f'fill="{deco.color}" opacity="0.95"/>'
            for i in range(5)
        )
        return petals + f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.34:.1f}" fill="#f2c14e"/>'
    if deco.kind == "fruit":
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{deco.color}"/>'
                f'<circle cx="{x - r * 0.35:.1f}" cy="{y - r * 0.35:.1f}" r="{r * 0.3:.1f}" '
                f'fill="#ffffff" opacity="0.55"/>')
    if deco.kind == "snow":
        return (f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{r * 1.5:.1f}" ry="{r * 0.55:.1f}" '
                f'fill="#ffffff" opacity="0.95"/>')
    # firefly
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 1.6:.1f}" fill="{deco.color}" opacity="0.25"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.55:.1f}" fill="{deco.color}"/>')  


def to_svg(tree: Tree) -> str:
    """Render *tree* as a standalone SVG document."""
    p = SEASONS[tree.season]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Bonsai grown from {tree.seed}">',
        "<defs>",
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">',
        f'<stop offset="0" stop-color="{p["sky"][0]}"/>',
        f'<stop offset="1" stop-color="{p["sky"][1]}"/>',
        "</linearGradient>",
        "</defs>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>',
        f'<circle cx="{WIDTH - 160}" cy="112" r="46" fill="#f4c46a" opacity="0.55"/>',
        f'<ellipse cx="{WIDTH // 2}" cy="{HEIGHT - 72}" rx="290" ry="36" fill="{p["ground"]}"/>',
        # Pot (shape varies with the word too)
        f'<polygon points="{WIDTH/2-tree.pot_half_width:.0f},{HEIGHT-148} '
        f'{WIDTH/2+tree.pot_half_width:.0f},{HEIGHT-148} '
        f'{WIDTH/2+tree.pot_half_width*0.74:.0f},{HEIGHT-148+tree.pot_height:.0f} '
        f'{WIDTH/2-tree.pot_half_width*0.74:.0f},{HEIGHT-148+tree.pot_height:.0f}" fill="{p["pot"]}"/>',
        f'<rect x="{WIDTH/2-tree.pot_half_width-12:.0f}" y="{HEIGHT-162}" '
        f'width="{(tree.pot_half_width+12)*2:.0f}" height="22" rx="4" fill="{p["pot_dark"]}"/>',
        f'<ellipse cx="{WIDTH//2}" cy="{HEIGHT-160}" rx="{tree.pot_half_width:.0f}" ry="11" fill="#4a3828"/>',
    ]
    for s in tree.segments:
        color = "#4a3428" if s.depth > 5 else "#5d4232"
        parts.append(
            f'<line x1="{s.x1:.1f}" y1="{s.y1:.1f}" x2="{s.x2:.1f}" y2="{s.y2:.1f}" '
            f'stroke="{color}" stroke-width="{max(1.0, s.width):.1f}" stroke-linecap="round"/>'
        )
    for leaf in tree.leaves:
        parts.append(_leaf_svg(tree.leaf_shape, leaf))
    for deco in tree.decorations:
        parts.append(_decoration_svg(deco))
    parts.append(
        f'<text x="36" y="{HEIGHT - 62}" font-family="monospace" font-size="20" fill="#718078">'
        f'{tree.style_label} · {tree.leaf_shape_label}</text>'
    )
    parts.append(
        f'<text x="36" y="{HEIGHT - 32}" font-family="monospace" font-size="20" fill="#718078">'
        f'commit-bonsai · {tree.seed} · {tree.season}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def to_ascii(tree: Tree, cols: int = 79, rows: int = 30, color: bool = True, fraction: float = 1.0) -> str:
    """Render *tree* as terminal art. *fraction* (0–1) shows partial growth."""
    p = SEASONS[tree.season]
    grid = [[" "] * cols for _ in range(rows)]
    kinds = [[" "] * cols for _ in range(rows)]

    def plot(x: float, y: float, ch: str, kind: str) -> None:
        c = int(x / WIDTH * (cols - 1))
        # Crop the empty sky / ground so the tree fills the terminal.
        r = int((y - 30) / 610 * (rows - 1))
        if 0 <= c < cols and 0 <= r < rows:
            grid[r][c] = ch
            kinds[r][c] = kind

    visible = tree.segments[: int(len(tree.segments) * fraction)]
    # Leaves first, branches on top so the structure stays readable.
    if fraction >= 1.0:
        for leaf in tree.leaves:
            plot(leaf.x, leaf.y, LEAF_SHAPES[tree.leaf_shape][1], "leaf")
    for s in visible:
        if s.width < 2.2:
            continue  # the finest twigs would just fill the canopy solid
        steps = max(2, int(math.hypot(s.x2 - s.x1, s.y2 - s.y1) / 11))
        ch = "#" if s.width > 7 else ("+" if s.width > 3.5 else ":")
        for i in range(steps + 1):
            t = i / steps
            plot(s.x1 + (s.x2 - s.x1) * t, s.y1 + (s.y2 - s.y1) * t, ch, "bark")

    if fraction >= 1.0:
        glyph = {"flower": "*", "fruit": "o", "snow": ".", "firefly": "+"}
        for deco in tree.decorations:
            plot(deco.x, deco.y, glyph[deco.kind], "leaf")

    # Pot
    pot_row = rows - 4
    center = cols // 2
    rim = max(6, round(tree.pot_half_width / WIDTH * cols))
    for c in range(center - rim, center + rim + 1):
        if 0 <= c < cols:
            grid[pot_row][c] = "="
            kinds[pot_row][c] = "pot"
    for r, half in ((pot_row + 1, rim - 2), (pot_row + 2, rim - 4)):
        if r < rows:
            grid[r][center - half] = "\\"
            grid[r][center + half] = "/"
            for c in range(center - half + 1, center + half):
                grid[r][c] = "_"
            for c in range(center - half, center + half + 1):
                kinds[r][c] = "pot"

    lines = []
    for r in range(rows):
        if not color:
            lines.append("".join(grid[r]).rstrip())
            continue
        out, current = [], None
        for c in range(cols):
            kind = kinds[r][c]
            if kind != current:
                if kind == "leaf":
                    out.append(p["ansi"])
                elif kind in ("bark", "pot"):
                    out.append(BARK)
                elif current is not None:
                    out.append(RESET)
                current = kind
            out.append(grid[r][c])
        out.append(RESET)
        lines.append("".join(out).rstrip())
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bonsai",
        description="Grow a deterministic bonsai from any word. Same word, same tree.",
    )
    parser.add_argument("seed", nargs="?", default="hello-world",
                        help="the word to grow from (default: hello-world)")
    parser.add_argument("--season", choices=sorted(SEASONS), default="spring",
                        help="spring, summer, autumn or winter (default: spring)")
    parser.add_argument("--svg", metavar="PATH", help="also write an SVG image to PATH")
    parser.add_argument("--animate", action="store_true", help="watch it grow in the terminal")
    parser.add_argument("--no-color", action="store_true", help="plain output, no ANSI colors")
    parser.add_argument("--width", type=int, default=79, help="terminal art width (default: 79)")
    args = parser.parse_args(argv)

    tree = grow(args.seed, args.season)
    use_color = not args.no_color and sys.stdout.isatty()

    if args.animate:
        for step in range(1, 21):
            print("\033[H\033[2J", end="")
            print(to_ascii(tree, cols=args.width, color=use_color, fraction=step / 20))
            time.sleep(0.07)
    else:
        print(to_ascii(tree, cols=args.width, color=use_color))

    print(f"\n🌱 {tree.seed} · {tree.season} · {tree.style_label} ({tree.style}) · "
          f"{tree.leaf_shape_label} · {len(tree.segments)} branches · {len(tree.leaves)} leaves")

    if args.svg:
        path = Path(args.svg)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(to_svg(tree), encoding="utf-8")
        print(f"🖼  wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
