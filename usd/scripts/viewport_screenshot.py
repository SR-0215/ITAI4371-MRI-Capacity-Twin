import bpy, sys, math
from mathutils import Euler

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]


def areas(kind):
    win = bpy.context.window_manager.windows[0]
    return win, [a for a in win.screen.areas if a.type == kind]


def setup():
    win, views = areas('VIEW_3D')
    arm = bpy.data.objects["MRI_01_MagnetHousing"]
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm

    for area in views:
        space = area.spaces.active
        space.shading.type = 'SOLID'
        space.shading.color_type = 'MATERIAL'
        space.show_region_ui = False
        space.overlay.show_relationship_lines = False
        region = next(r for r in area.regions if r.type == 'WINDOW')
        r3d = space.region_3d
        r3d.view_perspective = 'PERSP'
        r3d.view_rotation = Euler((math.radians(68), 0, math.radians(-38))).to_quaternion()
        r3d.view_location = (0, -1.1, 0.95)
        r3d.view_distance = 7.2

    view = views[0]
    with bpy.context.temp_override(window=win, screen=win.screen, area=view):
        print("area_split", bpy.ops.screen.area_split(direction='VERTICAL', factor=0.72))
    _, views = areas('VIEW_3D')
    min(views, key=lambda a: a.width).type = 'OUTLINER'
    return None


def expand():
    win, outliners = areas('OUTLINER')
    for area in outliners:
        area.spaces.active.use_filter_object_content = False
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=win, area=area, region=region):
            for name in ("Sensor_01_TablePositionEncoder", "PatientTable_Cradle",
                         "MRI_01_BoreLiner"):
                bpy.context.view_layer.objects.active = bpy.data.objects[name]
                print("show_active", name, bpy.ops.outliner.show_active())
    arm = bpy.data.objects["MRI_01_MagnetHousing"]
    bpy.context.view_layer.objects.active = arm
    return None


def shoot():
    win = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=win):
        bpy.ops.screen.screenshot(filepath=OUT)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(setup, first_interval=2.0)
bpy.app.timers.register(expand, first_interval=3.0)
bpy.app.timers.register(shoot, first_interval=5.0)
