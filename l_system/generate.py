#!/usr/bin/env python3
"""Generate branching floor lamps with a stochastic L-system."""

import argparse
import math
import random
from pathlib import Path


def rewrite(axiom: str, iterations: int, seed: int) -> str:
    random.seed(seed)
    rules = {"X": "F[+X][-X]F[+X][-X]", "F": "FF"}
    result = axiom
    for _ in range(iterations):
        result = "".join(rules.get(symbol, symbol) for symbol in result)
    return result


def to_svg(commands: str, angle_deg: float, segment: float) -> str:
    start = (300, 520)
    heading = -math.pi / 2
    stack = []
    points = []

    for symbol in commands:
        if symbol == "F":
            ex = start[0] + math.cos(heading) * segment
            ey = start[1] + math.sin(heading) * segment
            points.extend([start, (ex, ey)])
            start = (ex, ey)
        elif symbol == "+":
            heading -= math.radians(angle_deg)
        elif symbol == "-":
            heading += math.radians(angle_deg)
        elif symbol == "[":
            stack.append((start, heading))
        elif symbol == "]":
            start, heading = stack.pop()

    min_x = min(p[0] for p in points)
    max_x = max(p[0] for p in points)
    min_y = min(p[1] for p in points)
    max_y = max(p[1] for p in points)
    margin = 30
    canvas_w = int(max_x - min_x + 2 * margin)
    canvas_h = int(max_y - min_y + 2 * margin)
    dx = margin - min_x
    dy = margin - min_y

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas_w}" height="{canvas_h}" viewBox="0 0 {canvas_w} {canvas_h}">',
        '<rect width="100%" height="100%" fill="#f5f2e8"/>',
    ]
    # Base and all branch line segments.
    translated = [(x + dx, y + dy) for x, y in points]
    for i in range(0, len(translated), 2):
        x1, y1 = translated[i]
        x2, y2 = translated[i + 1]
        lines.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#3c3a36" stroke-width="5" stroke-linecap="round"/>')

    bx = 300 + dx
    by = 520 + dy
    lines.append(f'<ellipse cx="{bx:.1f}" cy="{by + 8:.1f}" rx="55" ry="12" fill="#77716a"/>')
    lines.append("</svg>")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate branching floor lamps with an L-system.")
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--iterations", type=int, default=4)
    parser.add_argument("--angle", type=float, default=24)
    parser.add_argument("--segment", type=float, default=12)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("lamp.svg"))
    args = parser.parse_args()

    if args.iterations < 1:
        parser.error("--iterations must be positive")
    commands = rewrite("X", args.iterations, args.seed)
    args.output.write_text(to_svg(commands, args.angle, args.segment), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
