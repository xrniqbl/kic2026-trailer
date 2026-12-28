"""Hutan dengan altar, kotak, dan piala dalam satu ruang 3D.

Hero berjalan ke arah -Y dari titik asal; altar ada di ujung jalan setapak.
Uji: blender -b --python forest.py -- <folder_proyek> <keluaran>
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy
from mathutils import Vector, noise

import assets as A
import chest
import trophy3d

ALTAR = Vector((-1.0, -9.0, 0))
CHEST_DX, TOP = .32, .885
PH = "/v3/dl/polyhaven/"


def ground_z(x, y):
    d = min(1, max(0, (abs(x) - 1.0) / 3))
    return .55 * d * noise.noise(Vector((x * .16, y * .16, 3))) + .10 * d + .015 * noise.noise(Vector((x, y, 0)))


def fetch(root, name, objects=(), materials=()):
    """Ambil objek atau material tertentu dari berkas Poly Haven (CC0)."""
    with bpy.data.libraries.load(f"{root}{PH}{name}/{name}.blend", link=False) as (a, b):
        b.objects = [o for o in a.objects if any(o == k or (k.endswith("*") and o.startswith(k[:-1])) for k in objects)]
        b.materials = [m for m in a.materials if m in materials or materials == "all"]
    return [o for o in b.objects if o and o.type == "MESH"], [m for m in b.materials if m]


def build(root, seed=4):
    rnd = random.Random(seed)
    col = bpy.context.collection

    def put(src, x, y, s, rz=None, sink=0., tilt=0.):
        o = bpy.data.objects.new(src.name, src.data)
        col.objects.link(o)
        o.location = (x, y, ground_z(x, y) - sink)
        o.scale = (s,) * 3
        o.rotation_euler = (rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rnd.uniform(0, 6.28) if rz is None else rz)
        return o

    # tanah
    n, size = 200, 70
    v = []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - .5) * size, (j / n - .5) * size - 6
            v.append((x, y, ground_z(x, y)))
    _, gm = fetch(root, "forrest_ground_01", materials="all")
    g = A.mesh("ground", v, A.grid_faces(n, n), gm[0] if gm else A.mat("g", (.05, .04, .02), 0, .9))
    uv = g.data.uv_layers.new(name="UVMap")
    for l in g.data.loops:
        c = g.data.vertices[l.vertex_index].co
        uv.data[l.index].uv = (c.x / 2.2, c.y / 2.2)

    # pohon: cemara di belakang, batang dekat jalan supaya ada kedalaman
    firs, _ = fetch(root, "fir_tree_01", ("fir_tree_01_a_LOD1", "fir_tree_01_b_LOD1", "fir_tree_01_c_LOD1"))
    spots = []
    tries = 0
    while len(spots) < 95 and tries < 6000:
        tries += 1
        x, y = rnd.uniform(-24, 24), rnd.uniform(-34, 18)
        if abs(x) < 2.6 + 1.6 * (y < -8) or (Vector((x, y)) - ALTAR.xy).length < 4.2:
            continue
        if all((x - a) ** 2 + (y - b) ** 2 > 2.3 ** 2 for a, b in spots):
            spots.append((x, y))
            put(rnd.choice(firs), x, y, rnd.uniform(.75, 1.25), sink=.08, tilt=.03)
    isl, _ = fetch(root, "island_tree_02", ("island_tree_02_LOD1",))
    for x, y, s in ((-3.1, -5.2, 1.5), (3.3, -7.4, 1.35), (-3.6, -11.6, 1.6), (3.9, -2.2, 1.45), (4.1, -12.6, 1.7)):
        put(isl[0], x, y, s, sink=.05)

    # semak, rumput, batu
    fern, _ = fetch(root, "fern_02", ("fern_02_*",))
    grass, _ = fetch(root, "grass_medium_02", ("grass_medium_02_b", "grass_medium_02_c", "grass_medium_02_d", "grass_medium_02_e"))
    nettle, _ = fetch(root, "nettle_plant", ("nettle_plant_tall_a_LOD1", "nettle_plant_tall_b_LOD1"))
    rock, _ = fetch(root, "boulder_01", ("boulder_01_LOD2",))
    logs, _ = fetch(root, "dead_tree_trunk_02", ("dead_tree_trunk_02_LOD2",))

    def near_path(lo, hi, y0=-16, y1=6):
        x = rnd.uniform(lo, hi) * rnd.choice((-1, 1))
        return x, rnd.uniform(y0, y1)

    def free(x, y):
        return not (abs(x - ALTAR.x) < 1.7 and abs(y - ALTAR.y) < 1.0 or abs(x) < .95 and y > -8.4 or abs(x - ALTAR.x) < 1.3 and -8.2 < y < -6.2)
    for _ in range(900):
        x, y = near_path(.95, 17, -26, 12)
        if free(x, y):
            put(rnd.choice(fern), x, y, rnd.uniform(.6, 1.25), sink=.02, tilt=.1)
    for _ in range(1500):
        x, y = near_path(.62, 6)
        if free(x, y):
            put(rnd.choice(grass), x, y, rnd.uniform(.5, 1.1), sink=.01, tilt=.12)
    for _ in range(420):
        x, y = near_path(1.0, 13, -24, 10)
        if free(x, y):
            put(rnd.choice(nettle), x, y, rnd.uniform(1.4, 2.6), tilt=.1)
    for x, y, s in ((-1.75, -7.9, .42), (1.9, -9.9, .55), (-2.4, -2.6, .7), (2.1, -4.6, .5), (-1.5, .8, .35), (1.55, -.6, .28)):
        put(rock[0], x, y, s, sink=.12 * s, tilt=.3)
    put(logs[0], 2.9, -5.6, .9, .7, .1)

    # altar batu bertangga
    _, stone = fetch(root, "castle_wall_slates", materials="all")
    sm = stone[0] if stone else A.mat("st", (.12, .12, .12), 0, .8)

    def block(size, loc, bev=.02):
        o = A.cube("altar", size, loc, sm, 0)
        u = o.data.uv_layers.new(name="UVMap")
        for p in o.data.polygons:
            k = max(range(3), key=lambda i: abs(p.normal[i]))
            for l in p.loop_indices:
                c = o.data.vertices[o.data.loops[l].vertex_index].co
                u.data[l].uv = [(c.y, c.z), (c.x, c.z), (c.x, c.y)][k]
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bev, 3
        return o
    ax, ay = ALTAR.x, ALTAR.y
    block((3.0, 1.30, .16), (ax, ay, .06))
    block((2.7, 1.12, .16), (ax, ay, .20))
    block((2.35, .86, .52), (ax, ay, .52), .03)
    block((2.6, 1.06, .11), (ax, ay, .83), .03)
    top = TOP
    # kotak dan piala menghadap ke arah datangnya hero (+Y)
    c, lid, core = chest.build(root, 1.0, .66, .44)
    c.location, c.rotation_euler.z = (ax + CHEST_DX, ay + .02, top), math.pi
    cup = trophy3d.build(f"{root}/assets/logo/kic.json")
    cup.location, cup.scale, cup.rotation_euler.z = (ax - .72, ay + .04, top), (.72,) * 3, math.pi

    # cahaya: matahari rendah dari balik altar, langit hutan, kabut
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    e = nt.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(root + PH + "autumn_forest_04/autumn_forest_04.hdr")
    nt.links.new(e.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = .32
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 5.5, (1, .78, .50), .02
    so = bpy.data.objects.new("sun", sun)
    col.objects.link(so)
    so.rotation_euler = Vector((-.34, .80, -.50)).to_track_quat("-Z", "Y").to_euler()
    fog = A.cube("fog", (60, 60, 14), (0, -8, 6.5), A.mat("fogm", (1, 1, 1)), 0)
    m = fog.data.materials[0]
    f = m.node_tree
    vs = f.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Density"].default_value, vs.inputs["Anisotropy"].default_value = .018, .55
    vs.inputs["Color"].default_value = (.80, .90, 1, 1)
    out = next(q for q in f.nodes if q.type == "OUTPUT_MATERIAL")
    for l in list(out.inputs["Surface"].links):
        f.links.remove(l)
    f.links.new(vs.outputs[0], out.inputs["Volume"])
    glow = A.light("AREA", (ax + .32, ay + .02, top + .30), (ax + .32, ay, 5), (.55, .42, 1), 0, .7)
    A.light("AREA", (ax + 1.5, ay + 2.6, 2.5), (ax, ay, 1.1), (1, .82, .58), 55, 1.2)
    return dict(chest=c, lid=lid, core=core, cup=cup, glow=glow, top=top, sun=so)


def setup(samples=32, w=1920, h=1080):
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x, s.render.resolution_y, s.render.fps = w, h, 24
    s.eevee.taa_render_samples = samples
    s.eevee.use_raytracing = True
    s.eevee.volumetric_end = 45
    s.eevee.use_volumetric_shadows = False
    s.eevee.shadow_resolution_scale = .5
    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 1, 4
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    return s


if __name__ == "__main__":
    import time
    root, out = sys.argv[-2:]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    s = setup(24, 1280, 720)
    F = build(root)
    bpy.ops.wm.save_as_mainfile(filepath=root + "/v3/forest.blend")
    views = [((.5, -1.2, 1.55), (0, -9, 1.2), 35, 7.5), ((-.35, -5.6, 1.5), (0, -9, 1.12), 50, 3.3), ((1.1, 1.5, .35), (-.2, -6, 1.0), 28, 4)]
    for i, (loc, to, lens, d) in enumerate(views):
        c = A.camera(loc, to, lens, 2.8)
        c.data.dof.focus_distance = d
        s.render.filepath = f"{out}/forest_{i}.png"
        k = time.time()
        bpy.ops.render.render(write_still=True)
        print("WAKTU", i, round(time.time() - k, 1), flush=True)
    print("DONE")
