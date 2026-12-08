import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common

import bpy


def prepare_viewports():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.show_region_ui = True
            space.shading.type = "MATERIAL"
            space.overlay.show_floor = False
            for region in area.regions:
                if region.type == "UI":
                    try:
                        region.active_panel_category = "PlantL"
                    except (AttributeError, TypeError):
                        pass
            space.region_3d.view_perspective = "CAMERA"
    return None


common.load_addon()
bpy.app.timers.register(prepare_viewports, first_interval=2.0)
