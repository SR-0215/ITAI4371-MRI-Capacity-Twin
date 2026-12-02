# Lab 5 seed render: MRI_01 in a plain scan room (temp scene, blend file not saved)
import bpy, sys, math
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene

def mat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m

def plane(name, size, loc, rot, m):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(m)

floor = mat("Room_Floor", (0.55, 0.56, 0.58), 0.4)
wall = mat("Room_Wall", (0.82, 0.84, 0.86), 0.8)
plane("Room_Floor", (7, 7, 1), (0, -0.5, 0), (0, 0, 0), floor)
plane("Room_BackWall", (7, 3, 1), (0, 1.6, 1.5), (math.radians(90), 0, 0), wall)
plane("Room_SideWall", (7, 3, 1), (-2.2, -0.5, 1.5), (math.radians(90), 0, math.radians(90)), wall)

bpy.ops.object.light_add(type='AREA', location=(0.5, -1.5, 2.9)); L = bpy.context.object
L.data.energy = 900; L.data.size = 2.5
bpy.ops.object.light_add(type='SUN', location=(3, -3, 4)); S = bpy.context.object
S.data.energy = 2.0; S.rotation_euler = (math.radians(50), 0, math.radians(35))

bpy.ops.object.camera_add(location=(4.3, -5.0, 2.7)); cam = bpy.context.object
d = Vector((0, -0.6, 0.9)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 30
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
if sc.world is None: sc.world = bpy.data.worlds.new("W")
sc.world.color = (0.05, 0.05, 0.05)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
