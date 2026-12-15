import sys
import traceback
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_DIR))

import bpy

failures = []


def check(condition, message):
    if condition:
        print(f"ok   {message}")
    else:
        print(f"FAIL {message}")
        failures.append(message)


def main():
    import plantL

    plantL.register()
    from plantL import geometry
    from plantL.presets import PRESETS

    scene = bpy.context.scene
    check(hasattr(bpy.types.Scene, "plantl"), "scene settings registered")
    check(hasattr(bpy.types, "PLANTL_PT_main"), "panel registered")

    bystander_mesh = bpy.data.meshes.new("Bystander")
    bystander = bpy.data.objects.new("Bystander", bystander_mesh)
    scene.collection.objects.link(bystander)

    settings = scene.plantl
    settings.auto_update = False
    for key in PRESETS:
        settings.preset = key
        settings.seed = 4
        result = bpy.ops.plantl.generate()
        check(result == {"FINISHED"}, f"{key}: generate operator finished")
        collection = bpy.data.collections.get(geometry.COLLECTION_NAME)
        objects = list(collection.all_objects)
        stems = [o for o in objects if o.type == "CURVE"]
        leaves = [o for o in objects if o.name.endswith("Leaves")]
        check(len(stems) == 1 and len(stems[0].data.splines) > 3, f"{key}: stem curve with splines")
        check(len(leaves) == 1 and len(leaves[0].data.polygons) > 0, f"{key}: leaf mesh")
        check(leaves[0].data.color_attributes.get(geometry.COLOR_ATTRIBUTE) is not None, f"{key}: leaf colors")
        if PRESETS[key].flower_size > 0:
            flowers = [o for o in objects if o.name.endswith("Flowers")]
            check(len(flowers) == 1 and len(flowers[0].data.polygons) > 0, f"{key}: flower mesh")

    settings.count = 6
    bpy.ops.plantl.generate()
    roots = [o for o in bpy.data.collections[geometry.COLLECTION_NAME].objects if o.type == "EMPTY"]
    check(len(roots) == 6, "garden creates six plants")
    check(len({o["plantl_seed"] for o in roots}) == 6, "garden plants use distinct seeds")
    check(len({tuple(round(c, 3) for c in o.location) for o in roots}) == 6, "garden plants are spread out")

    meshes_before = len(bpy.data.meshes)
    bpy.ops.plantl.generate()
    check(len(bpy.data.meshes) == meshes_before, "regeneration does not leak meshes")
    check(bpy.data.objects.get("Bystander") is bystander, "regeneration keeps unrelated objects")
    check("Bystander" in bpy.data.meshes, "regeneration keeps unrelated meshes")

    settings.count = 1
    settings.auto_update = True
    settings.seed = 10
    first = bpy.data.collections[geometry.COLLECTION_NAME].objects[0]["plantl_seed"]
    check(first == 10, "live update regenerates on seed change")

    settings.preset = "SMALL_TREE"
    settings.auto_update = False
    settings.iterations = 14
    try:
        bpy.ops.plantl.generate()
        reported = False
    except RuntimeError as error:
        reported = "exceeds" in str(error)
    check(reported and settings.status.startswith("Error"), "oversized grammar is reported")

    settings.iterations = 5
    settings.preset = "WILDFLOWER"
    check(settings.grammar_loaded and len(settings.rules) == 8, "preset loads editable rules")
    check(settings.axiom == PRESETS["WILDFLOWER"].grammar.axiom, "preset loads axiom")
    bpy.ops.plantl.generate()
    baseline = settings.symbol_count
    settings.rules[0].successor = "F/[&B][^B]F!A"
    bpy.ops.plantl.generate()
    check(settings.symbol_count != baseline, "edited production changes the plant")
    from plantL.ui import grammar_is_modified

    check(grammar_is_modified(settings), "edited grammar is flagged as custom")
    count = len(settings.rules)
    settings.active_rule = 2
    bpy.ops.plantl.rule_add()
    check(len(settings.rules) == count + 1 and settings.active_rule == 3, "rule added below selection")
    check(settings.rules[3].symbol == settings.rules[2].symbol, "new rule copies selected symbol")
    bpy.ops.plantl.rule_move(direction="UP")
    check(settings.active_rule == 2, "rule moves up")
    bpy.ops.plantl.rule_remove()
    check(len(settings.rules) == count, "rule removed")
    settings.rules[0].successor = "F[+A"
    try:
        bpy.ops.plantl.generate()
        reported = False
    except RuntimeError as error:
        reported = "Rule 1" in str(error)
    check(reported and settings.status.startswith("Error"), "invalid rule is reported with its number")
    settings.axiom = "FFFK"
    settings.rules[0].enabled = False
    check(bpy.ops.plantl.generate() == {"FINISHED"} and settings.symbol_count == 4, "custom axiom drives the plant")
    bpy.ops.plantl.reset_grammar()
    check(not grammar_is_modified(settings), "reset restores preset grammar")
    settings.angle = 50.0
    bpy.ops.plantl.reset_preset()
    check(settings.angle == PRESETS["WILDFLOWER"].angle, "reset parameters restores angle")

    bpy.ops.plantl.clear()
    check(not any(o.get(geometry.MARKER) for o in bpy.data.objects), "clear removes generated objects")
    check(bpy.data.objects.get("Bystander") is not None, "clear keeps unrelated objects")

    plantL.unregister()
    check(not hasattr(bpy.types.Scene, "plantl"), "unregister removes scene settings")
    check(not hasattr(bpy.types, "PLANTL_PT_main"), "unregister removes panel")


try:
    main()
except Exception:
    traceback.print_exc()
    failures.append("exception")

print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
