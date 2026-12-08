import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common

import bpy


def main():
    args = common.script_args()
    output = Path(args[0]) if args else common.DOCS_DIR / "demo.blend"
    common.load_addon()
    from plantL.ui import run_generation

    scene = common.empty_scene()
    common.add_ground(size=40.0, color=(0.16, 0.22, 0.08))
    common.add_lighting()
    settings = scene.plantl
    settings.auto_update = False
    settings.preset = "WILDFLOWER"
    settings.seed = 7
    settings.variation = 0.8
    settings.count = 9
    settings.area = 2.4
    ok, message = run_generation(scene, settings)
    print(message)
    if not ok:
        raise SystemExit(message)
    common.frame_camera(direction=(1.0, -1.8, 0.7))
    common.configure_render((1280, 800), 64)
    settings.auto_update = True
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print(f"Saved {output}")


main()
