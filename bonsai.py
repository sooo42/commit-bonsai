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
class Tree:
    seed: str
    season: str
    segments: tuple[Segment, ...]
    leaves: tuple[Leaf, ...]


def grow(seed: str, season: str = "spring") -> Tree:
    """Grow a tree deterministically from *seed*."""
    if season not in SEASONS:
        raise ValueError(f"unknown season: {season!r} (choose from {', '.join(SEASONS)})")
    seed = seed.strip() or "hello-world"
    palette = SEASONS[season]
    digest = hashlib.sha256(f"{season}:{seed}".encode("utf-8")).digest()
    rand = random.Random(int.from_bytes(digest[:8], "big"))

    segments: list[Segment] = []
    leaves: list[Leaf] = []

    def add_leaves(x: float, y: float, count: int) -> None:
        for _ in range(count):
            if rand.random() > palette["leaf_chance"]:
                continue
            leaves.append(
                Leaf(
                    x=x + (rand.random() - 0.5) * 42,
                    y=y + (rand.random() - 0.5) * 34,
                    r=6 + rand.random() * 10,
                    rotation=rand.random() * 180,
                    color=rand.choice(palette["leaves"]),
                )
            )

    def branch(x: float, y: float, angle: float, length: float, width: float, depth: int) -> None:
        bend = (rand.random() - 0.5) * 0.35
        steps = 4
        cx, cy, a = x, y, angle
        for i in range(steps):
            a += bend / steps + (rand.random() - 0.5) * 0.08
            nx = cx + math.cos(a) * (length / steps)
            ny = cy + math.sin(a) * (length / steps)
            segments.append(Segment(cx, cy, nx, ny, width * (1 - i / (steps * 1.6)), depth))
            cx, cy = nx, ny

        if depth <= 0 or width < 1.1:
            add_leaves(cx, cy, 3 + int(rand.random() * 4))
            return

        children = 3 if rand.random() < 0.12 else 2
        for i in range(children):
            spread = (i / (children - 1) - 0.5) * (0.55 + rand.random() * 0.35)
            branch(
                cx,
                cy,
                a + spread + (rand.random() - 0.5) * 0.18,
                length * (0.68 + rand.random() * 0.14),
                width * 0.68,
                depth - 1,
            )
        if depth <= 3 and rand.random() < 0.7:
            add_leaves(cx, cy, 1)

    branch(
        WIDTH / 2,
        HEIGHT - 148,
        -math.pi / 2 + (rand.random() - 0.5) * 0.16,
        138 + rand.random() * 28,
        24,
        6,
    )
    return Tree(seed=seed, season=season, segments=tuple(segments), leaves=tuple(leaves))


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
        # Pot
        f'<polygon points="{WIDTH//2-132},{HEIGHT-148} {WIDTH//2+132},{HEIGHT-148} '
        f'{WIDTH//2+98},{HEIGHT-66} {WIDTH//2-98},{HEIGHT-66}" fill="{p["pot"]}"/>',
        f'<rect x="{WIDTH//2-144}" y="{HEIGHT-162}" width="288" height="22" rx="4" fill="{p["pot_dark"]}"/>',
        f'<ellipse cx="{WIDTH//2}" cy="{HEIGHT-160}" rx="132" ry="11" fill="#4a3828"/>',
    ]
    for s in tree.segments:
        color = "#4a3428" if s.depth > 5 else "#5d4232"
        parts.append(
            f'<line x1="{s.x1:.1f}" y1="{s.y1:.1f}" x2="{s.x2:.1f}" y2="{s.y2:.1f}" '
            f'stroke="{color}" stroke-width="{max(1.0, s.width):.1f}" stroke-linecap="round"/>'
        )
    for leaf in tree.leaves:
        parts.append(
            f'<ellipse cx="{leaf.x:.1f}" cy="{leaf.y:.1f}" rx="{leaf.r:.1f}" ry="{leaf.r * 0.62:.1f}" '
            f'fill="{leaf.color}" opacity="0.92" '
            f'transform="rotate({leaf.rotation:.0f} {leaf.x:.1f} {leaf.y:.1f})"/>'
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
            plot(leaf.x, leaf.y, p["glyph"], "leaf")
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
    for c in range(center - 9, center + 10):
        grid[pot_row][c] = "="
        kinds[pot_row][c] = "pot"
    for r, half in ((pot_row + 1, 7), (pot_row + 2, 5)):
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

    print(f"\n🌱 {tree.seed} · {tree.season} · {len(tree.segments)} branches · {len(tree.leaves)} leaves")

    if args.svg:
        path = Path(args.svg)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(to_svg(tree), encoding="utf-8")
        print(f"🖼  wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
