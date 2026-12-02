import bpy, math, sys

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND, USDA = argv[0], argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'METERS'
scene.unit_settings.scale_length = 1.0


def mat(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color, 1)
    return m


M = {
    "white": mat("Gantry_White", (0.90, 0.91, 0.92), 0.35),
    "accent": mat("Gantry_Accent_Teal", (0.05, 0.45, 0.55), 0.35, 0.1),
    "bore": mat("Bore_Liner_Grey", (0.70, 0.72, 0.74), 0.4),
    "pad": mat("Table_Pad_Navy", (0.10, 0.14, 0.28), 0.7),
    "dark": mat("Equipment_Charcoal", (0.07, 0.07, 0.08), 0.5),
    "sensor": mat("Sensor_Amber", (0.95, 0.55, 0.08), 0.4),
    "estop": mat("Quench_Red", (0.80, 0.05, 0.05), 0.4),
    "status": mat("Status_Green", (0.10, 0.75, 0.30), 0.3),
}


def empty(name, parent=None):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = 'PLAIN_AXES'
    o.empty_display_size = 0.25
    scene.collection.objects.link(o)
    o.parent = parent
    return o


def finish(o, name, m, parent):
    o.name = name
    o.data.name = name
    if m:
        o.data.materials.append(m)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.parent = parent
    return o


def box(name, dims, loc, m, parent, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.scale = dims
    finish(o, name, m, parent)
    if bevel:
        mod = o.modifiers.new("Bevel_EdgeBreak", 'BEVEL')
        mod.width = bevel
        mod.segments = 3
    return o


def cyl(name, r, depth, loc, m, parent, rot=(0, 0, 0), verts=64):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    bpy.ops.object.shade_smooth()
    return finish(bpy.context.active_object, name, m, parent)


def tube(name, r_out, r_in, depth, loc, m, parent):
    """Hollow ring along the Y axis (the bore axis)."""
    o = cyl(name, r_out, depth, loc, m, parent, rot=(math.radians(90), 0, 0))
    cutter = cyl(name + "_Cutter", r_in, depth + 0.2, loc, None, None, rot=(math.radians(90), 0, 0))
    mod = o.modifiers.new("Boolean_Bore", 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return o


# MRI_01: one closed-bore MRI scanner. Bore axis runs along Y; the patient table
# approaches from -Y. Dimensions follow the capstone proposal: magnet housing
# 2.0 m wide x 2.2 m tall x 1.8 m deep, 0.70 m bore, table 2.5 x 0.6 m at 0.9 m.
BORE_Z = 1.05          # bore centre height (table top at 0.90 m sits inside the bore)
BORE_R = 0.35          # 0.70 m diameter
root = empty("MRI_01_Assembly")
gantry = empty("Gantry_Assembly", root)
table = empty("PatientTable_Assembly", root)
sensors = empty("Sensor_Assembly", root)

# Magnet housing: 2.0 x 1.8 x 2.2 m block with the bore cut through it
h = box("MRI_01_MagnetHousing", (2.0, 1.8, 2.2), (0, 0, 1.1), M["white"], gantry)
cutter = cyl("MagnetHousing_Cutter", BORE_R + 0.03, 2.2, (0, 0, BORE_Z), None, None, rot=(math.radians(90), 0, 0))
mod = h.modifiers.new("Boolean_Bore", 'BOOLEAN')
mod.operation = 'DIFFERENCE'
mod.object = cutter
bpy.context.view_layer.objects.active = h
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(cutter, do_unlink=True)
bev = h.modifiers.new("Bevel_EdgeBreak", 'BEVEL')
bev.width = 0.06
bev.segments = 3

tube("MRI_01_BoreLiner", BORE_R + 0.03, BORE_R, 1.82, (0, 0, BORE_Z), M["bore"], gantry)
tube("MRI_01_FrontBezelRing", 0.62, BORE_R + 0.02, 0.06, (0, -0.93, BORE_Z), M["accent"], gantry)
tube("MRI_01_RearBezelRing", 0.62, BORE_R + 0.02, 0.06, (0, 0.93, BORE_Z), M["accent"], gantry)
box("MRI_01_BaseSkirt", (2.04, 1.84, 0.10), (0, 0, 0.05), M["dark"], gantry)

# Gantry controls (operator-facing, front face)
for side, x in (("Left", -0.78), ("Right", 0.78)):
    box(f"MRI_01_GantryControlPanel{side}", (0.22, 0.03, 0.30), (x, -0.915, 1.05), M["dark"], gantry)
    box(f"MRI_01_TableMoveButtons{side}", (0.12, 0.02, 0.06), (x, -0.93, 1.12), M["accent"], gantry)
cyl("MRI_01_MagnetStopButton", 0.035, 0.03, (0.78, -0.94, 0.96), M["estop"], gantry, rot=(math.radians(90), 0, 0))
box("MRI_01_StatusLightBar", (0.60, 0.03, 0.04), (0, -0.92, 1.85), M["status"], gantry)

# Patient table: 2.5 m long x 0.6 m wide, top surface at 0.90 m, docked so the
# head end of the cradle reaches 0.4 m into the bore
TABLE_Y0, TABLE_Y1 = -2.90, -0.40
ty = (TABLE_Y0 + TABLE_Y1) / 2
box("PatientTable_Cradle", (0.60, 2.50, 0.06), (0, ty, 0.87), M["white"], table, bevel=0.015)
box("PatientTable_Pad", (0.54, 2.30, 0.03), (0, ty - 0.05, 0.915), M["pad"], table, bevel=0.01)
box("PatientTable_Pedestal", (0.50, 1.40, 0.70), (0, -2.05, 0.45), M["white"], table, bevel=0.03)
box("PatientTable_Plinth", (0.70, 1.60, 0.10), (0, -2.05, 0.05), M["dark"], table)
box("PatientTable_HeadCoil", (0.32, 0.36, 0.26), (0, -0.62, 1.06), M["accent"], table, bevel=0.03)

# Telemetry points the twin reads
box("Sensor_01_TablePositionEncoder", (0.08, 0.06, 0.05), (0.27, -1.35, 0.80), M["sensor"], sensors)
cyl("Sensor_02_HeliumLevelGauge", 0.06, 0.10, (0.6, 0.4, 2.25), M["sensor"], sensors)
box("Sensor_03_ScanRoomCamera", (0.10, 0.08, 0.06), (-0.8, -0.93, 2.05), M["dark"], sensors)
box("Sensor_04_PatientIntercom", (0.10, 0.03, 0.08), (-0.78, -0.94, 0.88), M["sensor"], sensors)

for o in bpy.data.objects:
    assert '.' not in o.name and ' ' not in o.name, o.name
    assert tuple(round(s, 6) for s in o.scale) == (1.0, 1.0, 1.0), (o.name, o.scale)
hd = bpy.data.objects["MRI_01_MagnetHousing"].dimensions
print("HOUSING_DIMS", tuple(round(v, 3) for v in hd))
print("TABLE_DIMS", tuple(round(v, 3) for v in bpy.data.objects["PatientTable_Cradle"].dimensions))
print("OBJECTS", len(bpy.data.objects))

bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.wm.usd_export(filepath=USDA, export_materials=True, root_prim_path="/MRI_01_Root")
