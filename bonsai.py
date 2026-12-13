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
from dataclasses import dataclass, replace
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

# The word also picks the pot and the backdrop.
POT_COLORS = [
    ("素焼き", "#a15c3f", "#7d4630"),
    ("藍", "#33526e", "#243c52"),
    ("青磁", "#7fa08e", "#5d7d6c"),
    ("黒陶", "#3a3a3c", "#262628"),
    ("白磁", "#e8e2d4", "#c9c0aa"),
    ("苔緑", "#5d6f4a", "#445236"),
    ("梅紫", "#6e4a5e", "#523644"),
    ("砂色", "#c2a878", "#9c855a"),
]
POT_PATTERNS = {"plain": "無地", "band": "帯", "dots": "水玉", "wave": "波"}
SCENES = {"mountains": "山並み", "mist": "霧", "circle": "円相", "hills": "丘"}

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
class Tree:
    seed: str
    season: str
    style: str
    style_label: str
    leaf_shape: str
    leaf_shape_label: str
    pot_half_width: float
    pot_height: float
    pot_label: str
    pot_color: str
    pot_dark: str
    pot_pattern: str
    scene: str
    stones: tuple[tuple[float, float, float], ...]
    moss: tuple[tuple[float, float, float], ...]
    bases: tuple[tuple[float, float, float], ...]  # trunk bases (x, y, width) for roots
    gold_pot: bool
    variegated: bool
    rarity: str
    rarity_stars: int
    age: int
    title: str
    segments: tuple[Segment, ...]
    leaves: tuple[Leaf, ...]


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

# Newer archetypes. A separate roll sends about a third of words here,
# so most existing trees keep their shape when the roster grows.
NEW_STYLES = [
    ("slant", "斜幹", (0.38, 0.55), (150, 185), (18, 26), (0.50, 0.75),
     (0.70, 0.78), (0.30, 0.55), (0.04, 0.10), (0.85, 1.10), (0.90, 1.10), 0.10, 6,
     0.01, ("heart", "ellipse", "fan")),
    ("forest", "寄せ植え", (0.02, 0.10), (120, 160), (13, 19), (0.45, 0.70),
     (0.68, 0.76), (0.20, 0.40), (0.0, 0.02), (0.75, 1.00), (0.80, 1.00), 0.10, 5,
     0.005, ("clover", "round", "ellipse")),
    ("umbrella", "傘形", (0.0, 0.06), (150, 180), (16, 22), (1.15, 1.45),
     (0.66, 0.74), (0.10, 0.25), (0.0, 0.01), (1.00, 1.30), (1.10, 1.40), 0.35, 5,
     0.045, ("fan", "pad", "round")),
    ("ancient", "老木", (0.08, 0.22), (75, 105), (34, 46), (0.80, 1.10),
     (0.66, 0.74), (0.70, 1.10), (0.01, 0.04), (0.90, 1.20), (0.85, 1.10), 0.20, 5,
     0.03, ("heart", "clover", "ellipse")),
    ("column", "円柱形", (0.0, 0.04), (190, 225), (14, 19), (0.22, 0.38),
     (0.70, 0.78), (0.05, 0.15), (0.0, 0.01), (0.70, 0.95), (1.20, 1.50), 0.30, 6,
     0.0, ("fan", "needle", "ellipse")),
]

# Third roster, reached by another separate roll (see grow()).
NEW_STYLES_2 = [
    ("topiary", "玉仕立て", (0.0, 0.05), (95, 125), (20, 28), (0.75, 1.00),
     (0.70, 0.78), (0.08, 0.20), (0.0, 0.01), (0.70, 0.95), (1.35, 1.70), 0.50, 5,
     0.01, ("round", "clover", "diamond")),
    ("giant", "大樹", (0.02, 0.12), (195, 235), (36, 48), (0.90, 1.20),
     (0.68, 0.76), (0.25, 0.50), (0.0, 0.03), (1.05, 1.35), (1.00, 1.30), 0.25, 6,
     0.01, ("ellipse", "drop", "heart")),
    ("miniature", "豆盆栽", (0.02, 0.14), (55, 80), (16, 24), (0.60, 0.90),
     (0.66, 0.74), (0.30, 0.60), (0.0, 0.03), (0.55, 0.80), (0.90, 1.20), 0.20, 4,
     0.01, ("clover", "diamond", "round")),
    ("flame", "炎形", (0.0, 0.06), (175, 215), (15, 21), (0.35, 0.55),
     (0.70, 0.78), (0.35, 0.65), (0.0, 0.02), (0.75, 1.00), (1.10, 1.40), 0.30, 6,
     -0.025, ("drop", "crescent", "willow")),
    ("spiral", "螺旋幹", (0.05, 0.18), (160, 200), (16, 23), (0.45, 0.70),
     (0.68, 0.76), (1.15, 1.60), (0.14, 0.24), (0.80, 1.05), (0.85, 1.10), 0.12, 6,
     0.0, ("crescent", "fan", "ellipse")),
]

LEAF_SHAPES = {
    "ellipse": ("楕円葉", "*"),
    "round": ("丸葉", "o"),
    "needle": ("針葉", "#"),
    "willow": ("柳葉", "|"),
    "star": ("星葉", "+"),
    "pad": ("平葉", "="),
    "heart": ("ハート葉", "v"),
    "fan": ("扇葉", "Y"),
    "clover": ("三つ葉", "8"),
    "drop": ("雫葉", "'"),
    "crescent": ("三日月葉", ")"),
    "diamond": ("菱葉", "x"),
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
    expansion = _rng(f"v2:{seed}")
    if expansion.random() < 1 / 3:
        style = NEW_STYLES[int(expansion.random() * len(NEW_STYLES))]
    expansion2 = _rng(f"v3:{seed}")
    if expansion2.random() < 0.25:
        style = NEW_STYLES_2[int(expansion2.random() * len(NEW_STYLES_2))]
    rare = _rng(f"rare:{seed}")
    gold_pot = rare.random() < 0.04
    variegated = rare.random() < 0.07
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
    # Sometimes the leaf shape breaks the style's usual list, so every
    # style x leaf combination (20 x 12 = 240) is reachable.
    leaf_roll = _rng(f"leaf-v2:{seed}")
    if leaf_roll.random() < 0.35:
        all_shapes = list(LEAF_SHAPES)
        leaf_shape = all_shapes[int(leaf_roll.random() * len(all_shapes))]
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
        bases = ((base_x - 18, base_y, trunk_width * 0.78),
                 (base_x + 18, base_y, trunk_width * 0.58))
        branch(base_x - 18, base_y, -math.pi / 2 + lean - 0.16,
               trunk_length * 0.88, trunk_width * 0.78, depth)
        branch(base_x + 18, base_y, -math.pi / 2 + lean + 0.20,
               trunk_length * 0.66, trunk_width * 0.58, depth)
    elif style_name == "forest":
        grove = ((-66, 0.78, 0.62, -0.14), (-22, 0.95, 0.85, -0.04),
                 (22, 1.0, 1.0, 0.05), (66, 0.85, 0.72, 0.15))
        bases = tuple((base_x + dx, base_y, trunk_width * ws)
                      for dx, _, ws, _ in grove)
        for dx, length_scale, width_scale, tilt in grove:
            branch(base_x + dx, base_y, -math.pi / 2 + lean + tilt,
                   trunk_length * length_scale, trunk_width * width_scale, depth)
    else:
        bases = ((base_x, base_y, trunk_width),)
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

    # Pot and backdrop, drawn after growth so the tree itself never changes.
    pot_label, pot_color, pot_dark = rand.choice(POT_COLORS)
    if gold_pot:
        pot_label, pot_color, pot_dark = "金", "#c9a227", "#9c7c1c"
    pot_pattern = rand.choice(list(POT_PATTERNS))
    scene = rand.choice(list(SCENES))
    stones = tuple(
        (WIDTH / 2 + (rand.random() - 0.5) * pot_half_width * 1.6,
         HEIGHT - 162 + rand.random() * 7,
         6 + rand.random() * 13)
        for _ in range(3 + int(rand.random() * 4))
    )
    moss = tuple(
        (WIDTH / 2 + (rand.random() - 0.5) * pot_half_width * 1.5,
         HEIGHT - 160 + rand.random() * 6,
         14 + rand.random() * 22)
        for _ in range(2 + int(rand.random() * 3))
    )

    # Rarity: rare traits stack. Gold pot 4%, variegated leaves 7%.
    rarity, rarity_stars = (
        ("UR", 5) if gold_pot and variegated else
        ("SSR", 4) if gold_pot else
        ("SR", 3) if variegated else
        ("R", 2) if len(leaf_shapes) >= 2 else
        ("N", 1)
    )

    age = int(20 + max(b[2] for b in bases) * 6 + len(segments) * 0.08 + 0.5)
    title = ("幻の樹" if rarity == "UR" else
             "千年樹" if age >= 320 else
             "古木" if age >= 240 else
             "壮年樹" if age >= 160 else
             "若木" if age >= 90 else "苗木")

    return Tree(seed=seed, season=season, style=style_name, style_label=style_label,
                leaf_shape=leaf_shape, leaf_shape_label=LEAF_SHAPES[leaf_shape][0],
                pot_half_width=pot_half_width, pot_height=pot_height,
                pot_label=pot_label, pot_color=pot_color, pot_dark=pot_dark,
                pot_pattern=pot_pattern, scene=scene, stones=stones, moss=moss,
                bases=bases, gold_pot=gold_pot, variegated=variegated,
                rarity=rarity, rarity_stars=rarity_stars, age=age, title=title,
                segments=tuple(segments), leaves=tuple(leaves))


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
    if shape == "heart":
        return (f'<path d="M{x:.1f} {y + r * 0.95:.1f} '
                f'C{x - r * 1.25:.1f} {y + r * 0.1:.1f} {x - r * 0.72:.1f} {y - r * 0.95:.1f} '
                f'{x:.1f} {y - r * 0.28:.1f} '
                f'C{x + r * 0.72:.1f} {y - r * 0.95:.1f} {x + r * 1.25:.1f} {y + r * 0.1:.1f} '
                f'{x:.1f} {y + r * 0.95:.1f} Z" fill="{leaf.color}" opacity="0.92" {transform}/>')
    if shape == "fan":
        return (f'<path d="M{x:.1f} {y + r * 0.55:.1f} '
                f'L{x - r * 1.05:.1f} {y - r * 0.72:.1f} '
                f'Q{x:.1f} {y - r * 1.5:.1f} {x + r * 1.05:.1f} {y - r * 0.72:.1f} Z" '
                f'fill="{leaf.color}" opacity="0.92" {transform}/>')
    if shape == "clover":
        circles = "".join(
            f'<circle cx="{x + math.cos(a) * r * 0.52:.1f}" '
            f'cy="{y + math.sin(a) * r * 0.52:.1f}" r="{r * 0.58:.1f}" '
            f'fill="{leaf.color}" opacity="0.92"/>'
            for a in (-math.pi / 2, math.pi / 6, math.pi * 5 / 6)
        )
        return circles
    if shape == "drop":
        return (f'<path d="M{x:.1f} {y - r * 1.25:.1f} '
                f'C{x + r * 0.85:.1f} {y - r * 0.1:.1f} {x + r * 0.72:.1f} {y + r * 0.85:.1f} '
                f'{x:.1f} {y + r * 0.85:.1f} '
                f'C{x - r * 0.72:.1f} {y + r * 0.85:.1f} {x - r * 0.85:.1f} {y - r * 0.1:.1f} '
                f'{x:.1f} {y - r * 1.25:.1f} Z" fill="{leaf.color}" opacity="0.92" {transform}/>')
    if shape == "crescent":
        return (f'<path d="M{x + r * 0.85:.1f} {y - r * 1.05:.1f} '
                f'A{r * 1.25:.1f} {r * 1.25:.1f} 0 1 0 {x + r * 0.85:.1f} {y + r * 1.05:.1f} '
                f'A{r * 1.0:.1f} {r * 1.0:.1f} 0 1 1 {x + r * 0.85:.1f} {y - r * 1.05:.1f} Z" '
                f'fill="{leaf.color}" opacity="0.92" {transform}/>')
    if shape == "diamond":
        return (f'<polygon points="{x:.1f},{y - r * 1.2:.1f} {x + r * 0.78:.1f},{y:.1f} '
                f'{x:.1f},{y + r * 1.2:.1f} {x - r * 0.78:.1f},{y:.1f}" '
                f'fill="{leaf.color}" opacity="0.92" {transform}/>')
    rx, ry = {"willow": (r * 1.9, r * 0.26), "pad": (r * 1.75, r * 0.40)}.get(
        shape, (r, r * 0.62))
    return (f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="{leaf.color}" opacity="0.92" {transform}/>')



def _scene_svg(tree: Tree, night: bool) -> list[str]:
    horizon = HEIGHT - 130
    if tree.scene == "mountains":
        far = "#5a6b7d" if night else "#a8b8c4"
        near = "#41505f" if night else "#8499a8"
        return [
            f'<polygon points="0,{horizon} 180,{horizon-190} 360,{horizon-70} '
            f'560,{horizon-230} 760,{horizon-90} 1000,{horizon-170} 1000,{horizon}" '
            f'fill="{far}" opacity="0.45"/>',
            f'<polygon points="0,{horizon} 240,{horizon-120} 470,{horizon-40} '
            f'700,{horizon-150} 1000,{horizon-60} 1000,{horizon}" fill="{near}" opacity="0.5"/>',
        ]
    if tree.scene == "mist":
        color = "#cdd8e4" if night else "#ffffff"
        return [
            f'<rect x="-40" y="{y}" width="{WIDTH + 80}" height="{h}" rx="{h // 2}" '
            f'fill="{color}" opacity="{op}"/>'
            for y, h, op in ((210, 34, 0.35), (330, 44, 0.45), (460, 38, 0.5))
        ]
    if tree.scene == "circle":
        color = "#e8e0c8" if night else "#c9a86a"
        return [
            f'<circle cx="{WIDTH // 2}" cy="300" r="215" fill="none" stroke="{color}" '
            f'stroke-width="16" opacity="0.4" stroke-linecap="round" '
            f'stroke-dasharray="1250 110" transform="rotate(-38 {WIDTH // 2} 300)"/>'
        ]
    # hills
    color = "#3d4c42" if night else "#b9c8a8"
    return [
        f'<ellipse cx="90" cy="{horizon + 26}" rx="330" ry="105" fill="{color}" opacity="0.65"/>',
        f'<ellipse cx="920" cy="{horizon + 30}" rx="360" ry="118" fill="{color}" opacity="0.55"/>',
    ]


def _pot_pattern_svg(tree: Tree) -> list[str]:
    hw, ph = tree.pot_half_width, tree.pot_height
    top, cx = HEIGHT - 148, WIDTH / 2
    if tree.pot_pattern == "band":
        y = top + ph * 0.42
        half = hw * (1 - 0.26 * 0.42)
        return [f'<rect x="{cx - half:.0f}" y="{y:.0f}" width="{half * 2:.0f}" '
                f'height="{max(7, ph * 0.16):.0f}" fill="{tree.pot_dark}" opacity="0.85"/>']
    if tree.pot_pattern == "dots":
        y = top + ph * 0.52
        return [
            f'<circle cx="{cx + dx * hw * 0.62:.0f}" cy="{y:.0f}" r="6.5" '
            f'fill="{tree.pot_dark}" opacity="0.8"/>'
            for dx in (-1, -0.5, 0, 0.5, 1)
        ]
    if tree.pot_pattern == "wave":
        y = top + ph * 0.55
        points = " ".join(
            f"{cx - hw * 0.72 + i * hw * 1.44 / 24:.0f},"
            f"{y + math.sin(i / 24 * math.pi * 4) * 7:.0f}"
            for i in range(25)
        )
        return [f'<polyline points="{points}" fill="none" stroke="{tree.pot_dark}" '
                f'stroke-width="5" opacity="0.8" stroke-linecap="round"/>']
    return []


def to_svg(tree: Tree, night: bool = False) -> str:
    """Render *tree* as a standalone SVG document."""
    p = SEASONS[tree.season]
    sky = ("#141c2e", "#26334d") if night else p["sky"]
    ground = "#2c3644" if night else p["ground"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Bonsai grown from {tree.seed}">',
        "<defs>",
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">',
        f'<stop offset="0" stop-color="{sky[0]}"/>',
        f'<stop offset="1" stop-color="{sky[1]}"/>',
        "</linearGradient>",
        "</defs>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>',
    ]
    if night:
        star_rand = random.Random(
            int.from_bytes(hashlib.sha256(f"night:{tree.seed}".encode()).digest(), "big"))
        for _ in range(90):
            parts.append(
                f'<circle cx="{star_rand.random() * WIDTH:.0f}" '
                f'cy="{star_rand.random() * 430:.0f}" r="{0.8 + star_rand.random() * 1.7:.1f}" '
                f'fill="#f5efdc" opacity="{0.35 + star_rand.random() * 0.6:.2f}"/>')
        parts.append(f'<circle cx="{WIDTH - 160}" cy="112" r="42" fill="#f2ead2"/>')
        parts.append(f'<circle cx="{WIDTH - 182}" cy="98" r="36" fill="{sky[0]}" opacity="0.92"/>')
    else:
        parts.append(f'<circle cx="{WIDTH - 160}" cy="112" r="46" fill="#f4c46a" opacity="0.55"/>')
    parts += _scene_svg(tree, night)
    parts += [
        f'<ellipse cx="{WIDTH // 2}" cy="{HEIGHT - 72}" rx="290" ry="36" fill="{ground}"/>',
        # Pot (colour, pattern and shape all vary with the word)
        f'<polygon points="{WIDTH/2-tree.pot_half_width:.0f},{HEIGHT-148} '
        f'{WIDTH/2+tree.pot_half_width:.0f},{HEIGHT-148} '
        f'{WIDTH/2+tree.pot_half_width*0.74:.0f},{HEIGHT-148+tree.pot_height:.0f} '
        f'{WIDTH/2-tree.pot_half_width*0.74:.0f},{HEIGHT-148+tree.pot_height:.0f}" '
        f'fill="{tree.pot_color}"/>',
    ]
    parts += _pot_pattern_svg(tree)
    parts += [
        f'<rect x="{WIDTH/2-tree.pot_half_width-12:.0f}" y="{HEIGHT-162}" '
        f'width="{(tree.pot_half_width+12)*2:.0f}" height="22" rx="4" fill="{tree.pot_dark}"/>',
        f'<ellipse cx="{WIDTH//2}" cy="{HEIGHT-160}" rx="{tree.pot_half_width:.0f}" ry="11" fill="#4a3828"/>',
    ]
    for x, y, r in tree.moss:
        parts.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{r:.0f}" ry="{r * 0.22:.0f}" '
                     f'fill="#5d7d4a" opacity="0.85"/>')
    for x, y, r in tree.stones:
        parts.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{r:.0f}" ry="{r * 0.55:.0f}" '
                     f'fill="#8d9299"/>')
    # Nebari: surface roots fanning out from the trunk base.
    for bx, by, bw in tree.bases:
        parts.append(f'<ellipse cx="{bx:.0f}" cy="{by - 4:.0f}" rx="{bw * 0.98:.0f}" '
                     f'ry="{bw * 0.40:.0f}" fill="#4a3428"/>')
        for f in (-3.1, -2.0, -1.05, 1.05, 2.0, 3.1):
            tip_x = bx + f * bw * 0.92
            tip_y = by - 3 + abs(f) * 1.6
            sign = 1 if f > 0 else -1
            parts.append(
                f'<polygon points="{bx - sign * 2:.0f},{by - bw * 0.52:.0f} '
                f'{tip_x:.0f},{tip_y:.0f} {bx + sign * bw * 0.20:.0f},{by + 2:.0f}" '
                f'fill="#5d4232"/>')
            parts.append(
                f'<line x1="{bx:.0f}" y1="{by - bw * 0.34:.0f}" x2="{tip_x:.0f}" '
                f'y2="{tip_y - 1:.0f}" stroke="#7a5a44" stroke-width="2" '
                f'stroke-linecap="round" opacity="0.7"/>')
    for s in tree.segments:
        color = "#4a3428" if s.depth > 5 else "#5d4232"
        parts.append(
            f'<line x1="{s.x1:.1f}" y1="{s.y1:.1f}" x2="{s.x2:.1f}" y2="{s.y2:.1f}" '
            f'stroke="{color}" stroke-width="{max(1.0, s.width):.1f}" stroke-linecap="round"/>'
        )
        if s.width > 5:
            # Bark texture: a lit ridge and a shadow groove along the trunk.
            dx, dy = s.x2 - s.x1, s.y2 - s.y1
            length = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / length, dx / length
            for offset, shade, opacity in ((0.24, "#8a6a50", 0.65), (-0.26, "#33241a", 0.55)):
                ox, oy = nx * s.width * offset, ny * s.width * offset
                parts.append(
                    f'<line x1="{s.x1 + ox:.1f}" y1="{s.y1 + oy:.1f}" '
                    f'x2="{s.x2 + ox:.1f}" y2="{s.y2 + oy:.1f}" stroke="{shade}" '
                    f'stroke-width="{max(1.0, s.width * 0.26):.1f}" '
                    f'stroke-linecap="round" opacity="{opacity}"/>'
                )
    for i, leaf in enumerate(tree.leaves):
        if tree.variegated and i % 4 == 0:
            leaf = replace(leaf, color="#f4f1e2")
        parts.append(_leaf_svg(tree.leaf_shape, leaf))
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
    parser.add_argument("--night", action="store_true", help="night sky with moon and stars (SVG)")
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

    traits = "".join([" · 金の鉢" if tree.gold_pot else "",
                      " · 斑入り" if tree.variegated else ""])
    print(f"\n🌱 {tree.seed} · {tree.season} · {tree.style_label} ({tree.style}) · "
          f"{tree.leaf_shape_label} · {tree.pot_label}の鉢（{POT_PATTERNS[tree.pot_pattern]}）· "
          f"{SCENES[tree.scene]} · {'★' * tree.rarity_stars} {tree.rarity}{traits} · "
          f"推定樹齢{tree.age}年（{tree.title}）· "
          f"{len(tree.segments)} branches · {len(tree.leaves)} leaves")

    if args.svg:
        path = Path(args.svg)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(to_svg(tree, night=args.night), encoding="utf-8")
        print(f"🖼  wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
