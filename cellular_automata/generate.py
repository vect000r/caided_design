#!/usr/bin/env python3
"""Generate organic room layouts with a 2D cellular automaton."""

import argparse
import csv
import random
from pathlib import Path


def evolve(width: int, height: int, seed: int, steps: int, initial_fill: float, births: int, survive: int):
    random.seed(seed)
    grid = [[1 if random.random() < initial_fill else 0 for _ in range(width)] for _ in range(height)]

    for _ in range(steps):
        next_grid = [[0] * width for _ in range(height)]
        for y in range(height):
            for x in range(width):
                neighbors = 0
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx = (x + dx) % width
                        ny = (y + dy) % height
                        neighbors += grid[ny][nx]

                is_wall = grid[y][x] == 1
                next_grid[y][x] = 1 if neighbors >= (births if not is_wall else survive) else 0
        grid = next_grid
    return grid


def to_svg(grid, cell_size: int) -> str:
    height = len(grid)
    width = len(grid[0])
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width * cell_size}" height="{height * cell_size}" viewBox="0 0 {width * cell_size} {height * cell_size}">',
        '<rect width="100%" height="100%" fill="#e8e5dc"/>',
    ]
    for y, row in enumerate(grid):
        for x, wall in enumerate(row):
            if wall:
                parts.append(f'<rect x="{x * cell_size}" y="{y * cell_size}" width="{cell_size}" height="{cell_size}" fill="#5d5a53"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def write_csv(path: Path, grid):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerows(grid)


def main():
    parser = argparse.ArgumentParser(description="Generate an organic room layout with a cellular automaton.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--width", type=int, default=50)
    parser.add_argument("--height", type=int, default=36)
    parser.add_argument("--steps", type=int, default=6)
    parser.add_argument("--fill", type=float, default=0.46)
    parser.add_argument("--birth", type=int, default=5)
    parser.add_argument("--survive", type=int, default=4)
    parser.add_argument("--cell-size", type=int, default=12)
    parser.add_argument("--svg", type=Path, default=Path(__file__).with_name("layout.svg"))
    parser.add_argument("--csv", type=Path, default=Path(__file__).with_name("layout.csv"))
    args = parser.parse_args()

    if args.width < 3 or args.height < 3:
        parser.error("--width and --height must be at least 3")
    grid = evolve(args.width, args.height, args.seed, args.steps, args.fill, args.birth, args.survive)
    args.svg.write_text(to_svg(grid, args.cell_size), encoding="utf-8")
    write_csv(args.csv, grid)
    print(f"Wrote {args.svg}")
    print(f"Wrote {args.csv}")


if __name__ == "__main__":
    main()
