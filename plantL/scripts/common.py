import math
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ADDON_DIR = SCRIPTS_DIR.parent
REPO_DIR = ADDON_DIR.parent
DOCS_DIR = ADDON_DIR / "docs"

if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

import bpy
from mathutils import Vector


def script_args():
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []


def load_addon():
    import plantL

    if not hasattr(bpy.types.Scene, "plantl"):
        plantL.register()
    return plantL


def empty_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    return scene


def add_ground(size=30.0, color=(0.32, 0.27, 0.2)):
    mesh = bpy.data.meshes.new("Ground")
    half = size / 2.0
    mesh.from_pydata([(-half, -half, 0), (half, -half, 0), (half, half, 0), (-half, half, 0)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.new("Ground")
    material.use_nodes = True
    bsdf = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    mesh.materials.append(material)
    ground = bpy.data.objects.new("Ground", mesh)
    bpy.context.scene.collection.objects.link(ground)
    return ground


def add_lighting(strength=3.5):
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = strength
    sun_data.angle = math.radians(4.0)
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    bpy.context.scene.collection.objects.link(sun)
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    background = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1.0)
    background.inputs["Strength"].default_value = 0.9
    return sun


def generated_bounds():
    import plantL.geometry as geometry

    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in bpy.data.objects:
        if obj.get(geometry.MARKER) and obj.type in {"CURVE", "MESH"}:
            evaluated = obj.evaluated_get(depsgraph)
            points.extend(evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box)
    low = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    high = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return low, high


def frame_camera(direction=(1.0, -1.6, 0.55), lens=50.0, margin=1.12):
    low, high = generated_bounds()
    center = (low + high) / 2.0
    radius = max((high - low).length / 2.0, 0.05)
    camera_data = bpy.data.cameras.get("Camera") or bpy.data.cameras.new("Camera")
    camera_data.lens = lens
    camera = bpy.data.objects.get("Camera") or bpy.data.objects.new("Camera", camera_data)
    if camera.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(camera)
    fov = 2.0 * math.atan(camera_data.sensor_width / (2.0 * lens))
    distance = radius * margin / math.sin(fov / 2.0)
    offset = Vector(direction).normalized() * distance
    camera.location = center + offset
    camera.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
    camera_data.clip_end = distance * 4.0
    bpy.context.scene.camera = camera
    return camera


def configure_render(resolution=(900, 900), samples=48, engine="CYCLES"):
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX" if "AgX" in [
        item.identifier for item in scene.view_settings.bl_rna.properties["view_transform"].enum_items
    ] else "Filmic"


def render_to(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {path}")
