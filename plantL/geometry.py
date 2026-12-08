import bpy

from .pipeline import build_plant, with_seed
from .presets import PRESETS
from .shapes import garden_layout

MARKER = "plantl_generated"
COLLECTION_NAME = "PlantL"
COLOR_ATTRIBUTE = "plantl_color"


def set_input(node, names, value):
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return


def principled_material(name):
    material = bpy.data.materials.get(name)
    if material is not None:
        return material, False
    material = bpy.data.materials.new(name)
    material[MARKER] = True
    material.use_nodes = True
    return material, True


def principled_node(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def stem_material(preset):
    material, created = principled_material(f"PlantL Stem {preset.label}")
    if created:
        bsdf = principled_node(material)
        set_input(bsdf, ["Base Color"], (*preset.stem_color, 1.0))
        set_input(bsdf, ["Roughness"], 0.75)
        material.diffuse_color = (*preset.stem_color, 1.0)
    return material


def attribute_material(name, roughness, translucency):
    material, created = principled_material(name)
    if created:
        tree = material.node_tree
        bsdf = principled_node(material)
        attribute = tree.nodes.new("ShaderNodeAttribute")
        attribute.attribute_name = COLOR_ATTRIBUTE
        attribute.location = (bsdf.location.x - 300, bsdf.location.y)
        tree.links.new(attribute.outputs["Color"], bsdf.inputs["Base Color"])
        set_input(bsdf, ["Roughness"], roughness)
        set_input(bsdf, ["Subsurface Weight", "Subsurface"], translucency)
        set_input(bsdf, ["Sheen Weight", "Sheen"], 0.2)
        material.use_backface_culling = False
    return material


def leaf_material():
    return attribute_material("PlantL Leaf", 0.55, 0.15)


def petal_material():
    return attribute_material("PlantL Petal", 0.4, 0.3)


def mark(datablock):
    datablock[MARKER] = True
    return datablock


def build_stems(name, plant, material):
    curve = mark(bpy.data.curves.new(name, "CURVE"))
    curve.dimensions = "3D"
    curve.bevel_mode = "ROUND"
    curve.bevel_depth = 1.0
    curve.bevel_resolution = 2
    curve.resolution_u = 3
    curve.use_fill_caps = True
    for branch in plant.branches:
        spline = curve.splines.new("NURBS")
        spline.points.add(len(branch) - 1)
        for point, (x, y, z, radius) in zip(spline.points, branch):
            point.co = (x, y, z, 1.0)
            point.radius = radius
        spline.order_u = min(3, len(branch))
        spline.use_endpoint_u = True
    curve.materials.append(material)
    return mark(bpy.data.objects.new(name, curve))


def build_mesh(name, builder, material):
    mesh = mark(bpy.data.meshes.new(name))
    mesh.from_pydata(builder.vertices, [], builder.faces)
    attribute = mesh.color_attributes.new(COLOR_ATTRIBUTE, "FLOAT_COLOR", "POINT")
    attribute.data.foreach_set("color", [c for color in builder.colors for c in color])
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.materials.append(material)
    mesh.update()
    return mark(bpy.data.objects.new(name, mesh))


def generated_collection(scene):
    collection = bpy.data.collections.get(COLLECTION_NAME)
    if collection is None or not collection.get(MARKER):
        collection = mark(bpy.data.collections.new(COLLECTION_NAME))
    if collection.name not in scene.collection.children:
        scene.collection.children.link(collection)
    return collection


def clear_generated():
    for collection in [c for c in bpy.data.collections if c.get(MARKER)]:
        for obj in list(collection.all_objects):
            if obj.get(MARKER):
                bpy.data.objects.remove(obj, do_unlink=True)
    for datablocks in (bpy.data.curves, bpy.data.meshes):
        for datablock in list(datablocks):
            if datablock.get(MARKER) and datablock.users == 0:
                datablocks.remove(datablock)


def link(collection, obj, parent=None):
    collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def create_plant(collection, request, index, location, rotation):
    preset = PRESETS[request.preset]
    plant, leaves, flowers = build_plant(request)
    root = mark(bpy.data.objects.new(f"{preset.label} {index + 1:02d}", None))
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.1
    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation)
    root["plantl_seed"] = request.seed
    root["plantl_preset"] = request.preset
    link(collection, root)
    link(collection, build_stems(f"{root.name} Stems", plant, stem_material(preset)), root)
    if not leaves.is_empty():
        link(collection, build_mesh(f"{root.name} Leaves", leaves, leaf_material()), root)
    if not flowers.is_empty():
        link(collection, build_mesh(f"{root.name} Flowers", flowers, petal_material()), root)
    return root, plant


def generate_garden(scene, request, count=1, area=3.0):
    clear_generated()
    collection = generated_collection(scene)
    roots = []
    statistics = {"symbols": 0, "segments": 0, "leaves": 0, "flowers": 0}
    for index, (x, y, rotation) in enumerate(garden_layout(count, area, request.seed)):
        plant_request = with_seed(request, request.seed + index * 101)
        root, plant = create_plant(collection, plant_request, index, (x, y, 0.0), rotation)
        roots.append(root)
        statistics["symbols"] += len(plant.commands)
        statistics["segments"] += plant.segment_count()
        statistics["leaves"] += len(plant.leaves)
        statistics["flowers"] += len(plant.flowers)
    return roots, statistics
