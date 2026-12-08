import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common

import bpy

AREAS = {"WILDFLOWER": 1.1, "FLOWERING_BUSH": 1.6, "SMALL_TREE": 3.6, "FERN": 2.2}


def parse():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(common.DOCS_DIR))
    parser.add_argument("--presets", nargs="*", default=list(AREAS))
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--size", type=int, default=900)
    parser.add_argument("--seed", type=int, default=3)
    parser.add_argument("--no-gardens", action="store_true")
    parser.add_argument("--variation-study", action="store_true")
    return parser.parse_args(common.script_args())


def render_case(settings, output, name, preset, seed, count, variation, size, samples):
    settings.preset = preset
    settings.seed = seed
    settings.count = count
    settings.area = AREAS[preset] * (count ** 0.5)
    settings.variation = variation
    from plantL.ui import run_generation

    ok, message = run_generation(bpy.context.scene, settings)
    print(name, message)
    if not ok:
        raise SystemExit(message)
    common.frame_camera()
    common.configure_render((size, size), samples)
    common.render_to(Path(output) / f"{name}.png")


def main():
    args = parse()
    common.load_addon()
    scene = common.empty_scene()
    common.add_ground()
    common.add_lighting()
    settings = scene.plantl
    settings.auto_update = False
    for preset in args.presets:
        render_case(settings, args.output, preset.lower(), preset, args.seed, 1, 0.6, args.size, args.samples)
        if not args.no_gardens:
            render_case(
                settings, args.output, f"{preset.lower()}_garden", preset, args.seed, 6, 0.6, args.size, args.samples
            )
    if args.variation_study:
        for variation in (0.0, 0.5, 1.0):
            render_case(
                settings,
                args.output,
                f"variation_{int(variation * 100):03d}",
                "WILDFLOWER",
                args.seed,
                6,
                variation,
                args.size,
                args.samples,
            )


main()
