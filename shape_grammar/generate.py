#!/usr/bin/env python3
"""Generate modular building facades with a shape grammar."""

import argparse
import random
from pathlib import Path


def generate_facade(seed: int, floors: int, bays: int, width: int = 760, height: int = 620):
    random.seed(seed)
    bay_w = width // bays
    floor_h = height // floors
    shapes = []

    # Start shape: an unadorned rectangular building.
    for row in range(floors):
        for col in range(bays):
            x = col * bay_w + 12
            y = row * floor_h + 12
            w = bay_w - 24
            h = floor_h - 24
            frame = random.choice(("balcony", "window", "window", "brise"))

            shapes.append(("bay", x, y, w, h, frame))

    # Ground-floor split rule: every ground bay gets one door or shopfront.
    ground = [shape for shape in shapes if shape[2] == 12]
    return shapes, ground


def to_svg(shapes, ground, width: int, height: int) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ece9df"/>',
    ]
    ground_ids = {id(item) for item in ground}

    for item in shapes:
        _, x, y, w, h, frame = item
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="#d6cfc1" stroke="#343434" stroke-width="3"/>')

        if frame == "balcony":
            parts.append(f'<rect x="{x + 8}" y="{y + h // 3}" width="{w - 16}" height="{h // 2}" fill="#84a8ba" stroke="#343434" stroke-width="2"/>')
            parts.append(f'<rect x="{x - 3}" y="{y + h // 2}" width="{w + 6}" height="8" fill="#343434"/>')
        elif frame == "brise":
            cx = x + w // 2
            cy = y + h // 2
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{min(w, h) // 4}" fill="#a96f54" stroke="#343434" stroke-width="3"/>')
        else:
            parts.append(f'<rect x="{x + w // 5}" y="{y + h // 4}" width="{3 * w // 5}" height="{h // 2}" fill="#84a8ba" stroke="#343434" stroke-width="2"/>')
            parts.append(f'<line x1="{x + w // 2}" y1="{y + h // 4}" x2="{x + w // 2}" y2="{y + 3 * h // 4}" stroke="#343434" stroke-width="2"/>')

        if id(item) in ground_ids:
            door_y = y + h - h // 2
            parts.append(f'<rect x="{x + w // 3}" y="{door_y}" width="{w // 3}" height="{h // 2 - 4}" fill="#56524b"/>')

    parts.append("</svg>")
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description="Generate a facade by applying shape-grammar rewrite rules.")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--floors", type=int, default=5)
    parser.add_argument("--bays", type=int, default=6)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("facade.svg"))
    args = parser.parse_args()

    if args.floors < 1 or args.bays < 1:
        parser.error("--floors and --bays must be positive")

    shapes, ground = generate_facade(args.seed, args.floors, args.bays)
    args.output.write_text(to_svg(shapes, ground, 760, 620), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
