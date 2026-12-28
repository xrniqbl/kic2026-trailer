"""Empat langkah perbaikan wajah dengan pengaturan warna adegan malam: keadaan sekarang, bahan asli, cahaya lembut, kamera setinggi mata."""
import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V, Quaternion
out = sys.argv[sys.argv.index("--") + 1]
B = lambda n: next(q for q in bpy.data.materials[n].node_tree.nodes if q.type == "BSDF_PRINCIPLED")
asli = {n: (B(n).inputs["Roughness"].default_value, B(n).inputs["Specular IOR Level"].default_value) for n in ("Part1_Mat", "Part2_Mat", "Part3_Mat")}
import musashi as M, kertas as K
rig, parts = M.build()
s = K.setup(800, 32); s.render.resolution_y = 800; s.view_settings.exposure = .55
s.world = s.world or bpy.data.worlds.new("w"); s.world.use_nodes = True
bg = s.world.node_tree.nodes["Background"]; bg.inputs[0].default_value, bg.inputs[1].default_value = (.05, .085, .22, 1), .5
c = K.link(bpy.data.objects.new("c", bpy.data.cameras.new("c"))); s.camera = c
t = V((0, -.03, 1.60))
def lamp(off, col, e, size):
    o = K.link(bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))); o.data.energy, o.data.color, o.data.size = e, col, size
    o.location = t + V(off); o.rotation_euler = (-V(off)).to_track_quat("-Z", "Y").to_euler(); return o
L = []
def light(rows):
    for o in L: bpy.data.objects.remove(o)
    L[:] = [lamp(*r) for r in rows]
old = [((-1.8, -2.1, .3), (1, .86, .72), 34, 1.5), ((1.5, 1.9, .9), (.55, .72, 1), 150, 1.)]
new = [((-.9, -1.9, .35), (1, .90, .80), 42, 2.2), ((1.3, -1.6, .0), (.80, .88, 1), 20, 2.2), ((0, -1.2, -1.0), (1, .84, .72), 5, 1.5), ((1.3, 1.6, .9), (.55, .72, 1), 95, 1.)]
def shot(i, off, lens, look=V()):
    c.location, c.data.lens = t + V(off), lens
    c.rotation_euler = (t + look - c.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = f"{out}_{i}.jpg"; bpy.ops.render.render(write_still=True)
light(old); shot(0, (-.52, -1.25, .10), 62)
for n, (r, p) in asli.items(): B(n).inputs["Roughness"].default_value, B(n).inputs["Specular IOR Level"].default_value = r, p
shot(1, (-.52, -1.25, .10), 62)
b = B("Part2_Mat"); b.inputs["Subsurface Weight"].default_value = .18; b.inputs["Subsurface Radius"].default_value = (1, .4, .25); b.inputs["Subsurface Scale"].default_value = .006
light(new); shot(2, (-.52, -1.25, .10), 62)
pb = rig.pose.bones["Head"]; pb.rotation_mode = "QUATERNION"
r = pb.bone.matrix_local.to_3x3(); pb.rotation_quaternion = (r.inverted() @ Quaternion((1, 0, 0), math.radians(-9)).to_matrix() @ r).to_quaternion()
shot(3, (-.55, -1.75, -.06), 85)
print("BAHAN ASLI", {k: tuple(round(x, 2) for x in v) for k, v in asli.items()})
