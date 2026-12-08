bl_info = {
    "name": "PlantL – Stochastic L-System Plants",
    "author": "caided_design",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > PlantL",
    "description": "Generate varied plants and flowers with stochastic 3D L-systems",
    "category": "Add Mesh",
}


def register():
    from . import ui

    ui.register()


def unregister():
    from . import ui

    ui.unregister()
