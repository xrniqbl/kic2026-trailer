"""Garuda | Potret Senayan. Blender 4.x, Cycles. Run Script pada salinan scene.
Tidak memulai render, mengunduh aset atau menimpa .blend. +Z adalah atas.
"""
import math
import re
from collections import defaultdict

import bpy
import numpy as np
from mathutils import Vector, Matrix

# --- Nama bisa diganti. Untuk satu mesh, isi SLOTS sesuai indeks slot (mulai 0).
# Contoh SLOTS = {"Hero_Garuda": {0:"bulu", 1:"mata", 2:"tanduk", 3:"emas"}}
HERO = ("Hero_Garuda", "Hero_Bird", "Garuda")
ROOF = ("Tennis_Indoor_Senayan", "LOC_TennisIndoor", "Tennis Indoor Senayan")
PARTS = {
    "mata": ("Garuda_Eye.L", "Garuda_Eye.R", "Mata_Kiri", "Mata_Kanan", "Eye_L", "Eye_R"),
    "tanduk": ("Garuda_Beak", "Garuda_Talons", "Paruh", "Cakar"),
    "emas": ("Garuda_Crown", "Mahkota"),
    "bulu": ("Garuda_Wings",),
}
SLOTS = {}
FOCUS = "Garuda_Focus"  # Opsional: Empty pada kornea jika tidak ada slot iris.
FRAME = None            # None = frame aktif, khusus rig v5k otomatis frame terakhir.
FRONT = None            # Misalnya (0,-1,0) dalam ruang dunia. Otomatis dari mata.
ANGLE = -5.0            # Geser sudut potret kiri/kanan dalam derajat.
LENS = 34.0
DISTANCE = .925          # Naikkan untuk komposisi lebih lebar.
UV_TIPS = True          # V=0 pangkal, V=1 ujung setiap bulu. Matikan untuk UV atlas.
# Naikkan EXPOSURE 0.3 stop bila semuanya gelap. Ubah FILL bila hanya wajah gelap.
EXPOSURE = -0.65
FILL = 1.0
SUN = 3.8
SUN_SIDE = -.21          # Geser matahari secara horizontal agar lolos di sela menara.
SKY = 0.27
DENSITY = 0.0012
EMBER_COUNT = 145
# Nama lampu/kabut lama yang digantikan, hanya disembunyikan dari render.
REPLACE = ("Atmosfer", "Cahaya senja", "Pantulan langit", "Rim Senayan")
PREFIX = "Senayan LD | "
TAG = "garuda_senayan_v1"
Z = Vector((0, 0, 1))
WORDS = {
    "mata": ("iris", "mata", "eye", "eyes", "eyeball"),
    "tanduk": ("beak", "paruh", "cakar", "talons", "talon", "keratin", "claw", "claws"),
    "emas": ("mahkota", "antique", "gold", "emas", "crown", "ornamen", "perunggu", "diadem"),
    "bulu": ("bulu", "sayap", "feather", "feathers", "wing", "wings", "tail", "ekor", "plumage"),
}


def find(scene, names):
    return next((scene.objects[n] for n in names if n in scene.objects), None)


def identify(name):
    words = set(re.findall(r"[a-z]+", name.lower()))
    if words.intersection({"pupil", "kulit", "skin", "cornea", "kornea", "eyelid", "sclera"}):
        return "keep"
    return next((key for key, tags in WORDS.items() if words.intersection(tags)), None)


def classify(scene, root):
    objects = {o for o in [root, *root.children_recursive] if o.type == "MESH"}
    explicit = {}
    for role, names in PARTS.items():
        for name in names:
            part = scene.objects.get(name)
            if part and part.type == "MESH" and (part in objects or not part.parent or name.startswith("Garuda_")):
                objects.add(part)
                explicit[part] = role
    result = {}
    for ob in sorted(objects, key=lambda x: x.name):
        if ob.library or not len(ob.data.vertices):
            continue
        roles = {}
        for i in range(max(1, len(ob.material_slots))):
            mat = ob.material_slots[i].material if ob.material_slots else None
            role = SLOTS.get(ob.name, {}).get(i)
            if role is None:
                role = (mat.get(TAG) or identify(mat.name)) if mat else None
                if role == "bulu spasial":
                    role = "bulu"
                if role != "keep":
                    role = explicit.get(ob) or role or identify(ob.name)
            if role is None and len(ob.material_slots) <= 1 and ob in (root, find(scene, ("Garuda",))):
                role = "bulu"
            if role in WORDS:
                roles[i] = role
        if roles:
            result[ob] = roles
    if not result or not any("bulu" in x.values() for x in result.values()):
        raise ValueError("Tentukan mesh bulu di PARTS atau slot bulu di SLOTS. Scene belum diubah.")
    return result


def inspect_pose(scene, roles, root):
    graph = bpy.context.evaluated_depsgraph_get()
    lo, hi, eyes, feet = [], [], [], []
    for ob, slots in roles.items():
        obj = ob.evaluated_get(graph)
        mesh = obj.data
        if not len(mesh.vertices):
            continue
        xyz = np.empty(3 * len(mesh.vertices), 'f')
        mesh.vertices.foreach_get("co", xyz)
        matrix = np.array(obj.matrix_world)
        points = xyz.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        lo.append(points.min(0))
        hi.append(points.max(0))
        if not {"mata", "tanduk"}.intersection(slots.values()):
            continue
        # Kelompokkan titik menurut material setelah deformasi rig.
        count = len(mesh.polygons)
        indices = np.empty(count, 'i')
        corners = np.empty(count, 'i')
        verts = np.empty(len(mesh.loops), 'i')
        mesh.polygons.foreach_get("material_index", indices)
        mesh.polygons.foreach_get("loop_total", corners)
        mesh.loops.foreach_get("vertex_index", verts)
        ids = np.repeat(indices, corners)
        for i, role in slots.items():
            if role not in ("mata", "tanduk"):
                continue
            sel = np.unique(verts[ids == i])
            if not len(sel):
                continue
            if role == "tanduk":
                feet.append(points[sel])
            else:
                stable = len(mesh.vertices) == len(ob.data.vertices)
                eyes.extend((ob, int(k) if stable else None, Vector(points[k])) for k in sel)
    if not lo:
        raise ValueError("Mesh tidak mempunyai titik yang bisa dievaluasi.")
    low, high = Vector(np.min(lo, 0)), Vector(np.max(hi, 0))
    height = high.z - low.z
    if height < 1e-5:
        raise ValueError("Periksa skala mesh dan sumbu Z Garuda.")
    if feet:
        feet = np.concatenate(feet)
        toes = feet[feet[:, 2] <= low.z + .035 * height]
    else:
        toes = []
    base = Vector(np.mean(toes, axis=0)) if len(toes) else (low + high) / 2
    base.z = low.z
    anchor = scene.objects.get(FOCUS)
    front = root.matrix_world.to_quaternion() @ Vector((0, 1, 0))
    front.z = 0
    if front.length < .01:
        front = Vector((0, 1, 0))
    front.normalize()
    if eyes:
        center = sum((p for _, _, p in eyes), Vector()) / len(eyes)
        inferred = center - base
        inferred.z = 0
        if inferred.length > .06 * height:
            front = inferred.normalized()
    elif anchor:
        center = anchor.matrix_world.translation.copy()
    else:
        print("PERHATIAN: iris tidak dikenali. Fokus memakai perkiraan, isi FOCUS atau SLOTS.")
        center = base + height * (.73 * Z + .19 * front)
    if FRONT is not None:
        front = Vector(FRONT)
        front.z = 0
        if front.length < .001:
            raise ValueError("FRONT harus mempunyai komponen horizontal.")
        front.normalize()
    front = Matrix.Rotation(math.radians(ANGLE), 3, 'Z') @ front
    right = Z.cross(front).normalized()
    # Pilih satu kornea, bukan titik tengah di antara kedua mata.
    near = None
    if eyes and not anchor:
        side = max(eyes, key=lambda x: (x[2] - center).dot(front))
        half = [x for x in eyes if (x[2]-center).dot(right) * (side[2]-center).dot(right) >= 0]
        mean = sum((x[2] for x in half), Vector()) / len(half)
        near = min(half, key=lambda x: (x[2]-mean).length - .33*(x[2]-mean).dot(front))
    return base, center, height, front, right, anchor, near


def set_value(tree, target, source):
    if isinstance(source, bpy.types.NodeSocket):
        tree.links.new(source, target)
    else:
        target.default_value = source


class Graph:
    """Bangun shader dari soket, lalu tata otomatis dari keluaran ke masukan."""
    def __init__(self, tree):
        self.tree = tree
        tree.nodes.clear()

    def node(self, kind, label="", **params):
        node = self.tree.nodes.new(kind)
        node.label = label
        for prop, value in params.items():
            setattr(node, prop, value)
        return node

    def feed(self, node, inputs):
        for name, value in inputs.items():
            set_value(self.tree, node.inputs[name], value)
        return node

    def math(self, mode, *values, clamp=False):
        op = self.node("ShaderNodeMath", operation=mode, use_clamp=clamp)
        return self.feed(op, dict(enumerate(values))).outputs[0]

    def mix(self, fac, dark, light, mode="MIX"):
        node = self.node("ShaderNodeMixRGB", blend_type=mode)
        return self.feed(node, {0: fac, 1: dark, 2: light}).outputs[0]

    def noise(self, xyz, scale, detail=3.0):
        node = self.node("ShaderNodeTexNoise", "Microstructure")
        return self.feed(node, {"Vector": xyz, "Scale": scale,
                                "Detail": detail, "Roughness": .64}).outputs["Fac"]

    def layout(self, end):
        level = {}
        def visit(node, depth):
            if level.get(node, -1) >= depth:
                return
            level[node] = depth
            for pin in node.inputs:
                for link in pin.links:
                    visit(link.from_node, depth+1)
        visit(end, 0)
        rows = defaultdict(int)
        for n, depth in level.items():
            n.location = (-250 * depth, -rows[depth])
            rows[depth] += 690 if n.type == 'BSDF_PRINCIPLED' else 390


def owned(bank, key, create):
    name = PREFIX + key
    block = bank.get(name)
    if block is None or block.get(TAG) != key:
        block = next((b for b in bank if b.get(TAG) == key), None)
    if block is None:
        block = create(name)
        block[TAG] = key
    return block


def material(key):
    mat = owned(bpy.data.materials, key, bpy.data.materials.new)
    mat.use_nodes = True
    graph = Graph(mat.node_tree)
    return mat, graph, graph.node("ShaderNodeOutputMaterial")


def surface(role, uv=True):
    key = "bulu spasial" if role == "bulu" and not uv else role
    mat, g, output = material(key)
    bs = g.node("ShaderNodeBsdfPrincipled", key)
    g.feed(output, {"Surface": bs.outputs[0]})
    coords = g.node("ShaderNodeTexCoord")
    pos = coords.outputs["Generated"]
    small = g.noise(pos, 265, 3.5)
    broad = g.noise(pos, 38)
    add = lambda a, b: g.math("ADD", a, b)
    mul = lambda a, b: g.math("MULTIPLY", a, b)
    sub = lambda a, b: g.math("SUBTRACT", a, b)
    if role == "bulu":
        layer = g.node("ShaderNodeLayerWeight", "Refleksi pada sudut landai")
        g.feed(layer, {"Blend": .36})
        grazing = layer.outputs["Facing"]
        if uv:
            sep = g.node("ShaderNodeSeparateXYZ", "U lebar | V pangkal ke ujung")
            g.feed(sep, {0: coords.outputs["UV"]})
            u, v = sep.outputs[:2]
            edge = g.math("ABSOLUTE", sub(mul(2, u), 1))
            tip = g.math("POWER", g.math("MULTIPLY", v, 1, clamp=True), 3.7)
            rim = g.math("POWER", edge, 5)
            seed = add(mul(485, v), mul(9, small))
            comb = g.math("SINE", sub(seed, mul(50, edge)))
            shaft = g.math("MAXIMUM", 0, sub(1, mul(52, edge)))
            micro = add(add(mul(.24, comb), small), mul(1.5, shaft))
        else:
            tip, rim, micro = mul(.44, broad), small, small
        coverage = g.math("ADD", mul(.81, tip), mul(.28, rim), clamp=True)
        gold = g.math("ADD", mul(coverage, add(.69, mul(.55, grazing))),
                      mul(.15, layer.outputs["Fresnel"]), clamp=True)
        bronze = g.mix(broad, (.012,.005,.003,1), (.116,.048,.019,1))
        color = g.mix(gold, bronze, (.82,.408,.09,1))
        color = g.mix(.21, color, add(.76, mul(.40, micro)), "MULTIPLY")
        g.feed(bs, {"Base Color": color, "Metallic": add(.08, mul(.51, gold)),
                    "Roughness": add(.30, mul(.25, small)),
                    "Subsurface Weight": .10, "Subsurface Scale": .002,
                    "Subsurface Radius": (1,.48,.21), "Sheen Weight": .16,
                    "Sheen Roughness": .39, "Anisotropic": .31})
        # Daun bulu tipis satu sisi juga butuh transmisi difus saat diterangi dari belakang.
        transmit = g.node("ShaderNodeBsdfTranslucent", "Tepi tembus cahaya")
        g.feed(transmit, {"Color": color})
        blend = g.node("ShaderNodeMixShader")
        g.feed(blend, {0: mul(.12, coverage), 1: bs.outputs[0], 2: transmit.outputs[0]})
        g.feed(output, {"Surface": blend.outputs[0]})
    elif role == "mata":
        iris = g.mix(small, (.29,.059,.004,1), (1,.56,.045,1))
        g.feed(bs, {"Base Color": iris, "Roughness": .02, "IOR": 1.376,
                    "Coat Weight": 1.0, "Coat Roughness": .02, "Coat IOR": 1.376,
                    "Emission Color": iris, "Emission Strength": .4})
    else:
        ao = g.node("ShaderNodeAmbientOcclusion", "Celah", samples=4, only_local=True)
        g.feed(ao, {"Distance": .065})
        if role == "emas":
            stretch = g.node("ShaderNodeVectorMath", operation="MULTIPLY")
            g.feed(stretch, {0: pos, 1: (1.2, 1, 14)})
            scratches = g.noise(stretch.outputs[0], 110, 2)
            micro = add(mul(.72, scratches), mul(.28, small))
            color = g.mix(broad, (.40,.139,.024,1), (.94,.58,.17,1))
            g.feed(bs, {"Metallic": .92, "Roughness": add(.28, mul(.072, sub(scratches, .5)))})
        else:
            micro = small
            color = g.mix(broad, (.008,.005,.004,1), (.116,.071,.036,1))
            g.feed(bs, {"Roughness": add(.35, mul(.15, small)), "IOR": 1.54})
        g.feed(bs, {"Base Color": g.mix(.73, color, ao.outputs["AO"], "MULTIPLY")})
    if role != "mata":
        bump = g.node("ShaderNodeBump", "Relief mikro")
        g.feed(bump, {"Height": micro, "Distance": .00065 if role == "emas" else .0012,
                      "Strength": .26 if role == "bulu" else .18})
        g.feed(bs, {"Normal": bump.outputs["Normal"]})
    g.layout(output)
    return mat


def assign(roles):
    cache = {}
    for ob, slots in roles.items():
        if not ob.material_slots:
            if ob.data.users > 1:
                ob.data = ob.data.copy()
            ob.data.materials.append(None)
        for i, role in slots.items():
            uv = role != "bulu" or bool(UV_TIPS and ob.data.uv_layers.active)
            if (role, uv) not in cache:
                cache[role, uv] = surface(role, uv)
            slot = ob.material_slots[i]
            slot.link = "OBJECT"  # Monas dan ornamen dapat berbagi material asal.
            slot.material = cache[role, uv]
        print("Material", ob.name, slots)
    for role in WORDS:
        if not any(role in slotmap.values() for slotmap in roles.values()):
            print("Belum ada slot", role, "— periksa PARTS/SLOTS.")

def setup_cycles(s):
    s.render.engine = "CYCLES"
    s.render.use_compositing = True
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.render.resolution_percentage = 100
    s.render.fps, s.render.fps_base = 24, 1
    c = s.cycles
    motion = s.render if hasattr(s.render, "use_motion_blur") else c
    motion.use_motion_blur = True
    s.render.motion_blur_shutter = .5
    c.samples = 48
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .032
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 5, 2, 2
    c.transmission_bounces, c.volume_bounces = 2, 1
    c.volume_step_rate, c.volume_max_steps = 2.0, 96
    c.sample_clamp_indirect = 6
    c.caustics_reflective = c.caustics_refractive = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = EXPOSURE
    s.view_settings.gamma = 1


def create_object(col, key, data=None):
    obj = bpy.data.objects.new(PREFIX + key, data)
    obj[TAG] = key
    col.objects.link(obj)
    return obj


def collection(s):
    col = next((c for c in s.collection.children if c.get(TAG) == 'set'), None)
    if col is None:
        col = bpy.data.collections.new(PREFIX + "Potret")
        col[TAG] = 'set'
        s.collection.children.link(col)
    # Hanya bangun ulang helper milik skrip ini.
    for ob in list(col.objects):
        if not ob.get(TAG):
            continue
        data = ob.data
        bank = {'CAMERA': bpy.data.cameras, 'LIGHT': bpy.data.lights,
                'MESH': bpy.data.meshes}.get(ob.type)
        bpy.data.objects.remove(ob, do_unlink=True)
        if data is not None and bank is not None and data.users == 0:
            bank.remove(data)
    return col


def aim(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat('-Z', 'Y').to_euler()


def camera(s, col, pose, v5):
    base, eye, h, front, right, anchor, near = pose
    focus = anchor or create_object(col, "Fokus mata")
    if anchor is None:
        focus.empty_display_size = h * .014
        if near is not None and near[1] is not None:
            focus.parent = near[0]
            focus.parent_type = 'VERTEX'
            focus.parent_vertices[0] = near[1]
        else:
            focus.location = near[2] if near else eye
    cam = create_object(col, "Potret", bpy.data.cameras.new(PREFIX + "Optik"))
    cam.data.lens, cam.data.sensor_width = LENS, 36
    cam.data.clip_start, cam.data.clip_end = h * .003, max(2000, h * 400)
    dof = cam.data.dof
    dof.use_dof, dof.focus_object = True, focus
    dof.aperture_fstop, dof.aperture_blades = 2.8, 9
    # Jarak dihitung dari tinggi pose dan kedalaman kepala terhadap kaki.
    center = base.lerp(eye, .55)
    center.z = base.z + h * .54
    cam.location = center + front * (h * LENS / 20.25 * 1.28 * DISTANCE)
    cam.location.z = base.z + .235 * h
    aim(cam, center)
    if v5:
        # Pertahankan lintasan kamera terbang dan potong ke potret setelah mendarat.
        original = s.objects.get("FPV 35mm")
        if original:
            first = s.timeline_markers.get(PREFIX+"Terbang") or s.timeline_markers.new(
                PREFIX+"Terbang", frame=s.frame_start)
            first.camera = original
            marker = s.timeline_markers.get(PREFIX+"Potret") or s.timeline_markers.new(
                PREFIX+"Potret", frame=max(s.frame_start, s.frame_current-15))
            marker.camera = cam
    s.camera = cam
    return cam


def lighting(s, col, pose):
    base, eye, h, front, right = pose[:5]
    # Matahari dan sky sejajar, dengan sudut kecil agar bayangan kontak tetap tajam.
    back = (-front + SUN_SIDE*right).normalized()
    altitude = math.radians(10)
    direction = back * math.cos(altitude) + Z * math.sin(altitude)
    world = owned(bpy.data.worlds, "Langit", bpy.data.worlds.new)
    world.use_nodes = True
    s.world = world
    g = Graph(world.node_tree)
    sky = g.node("ShaderNodeTexSky", "Senja 10 derajat", sky_type="NISHITA")
    sky.sun_elevation = altitude
    sky.sun_rotation = math.atan2(-back.x, back.y) % math.tau
    sky.sun_size, sky.sun_intensity = math.radians(.55), .32
    sky.dust_density, sky.air_density = 1.24, 1.1
    bg = g.node("ShaderNodeBackground")
    g.feed(bg, {"Color": sky.outputs[0], "Strength": SKY})
    out = g.node("ShaderNodeOutputWorld")
    g.feed(out, {"Surface": bg.outputs[0]})
    g.layout(out)
    for name in REPLACE:
        old = s.objects.get(name)
        if old:
            old.hide_render = True
    sun = create_object(col, "Sinar tepi", bpy.data.lights.new(PREFIX+"Senja", 'SUN'))
    sun.location = eye + direction * h * 5
    aim(sun, eye)
    sun.data.angle, sun.data.energy = math.radians(.58), SUN
    sun.data.color, sun.data.use_shadow = (1,.60,.285), True
    fill = create_object(col, "Fill", bpy.data.lights.new(PREFIX+"Fill", 'AREA'))
    fill.location = eye + h * (front * .93 + right * .53 + Z * .79)
    aim(fill, eye.lerp(base, .19))
    fill.data.shape, fill.data.size = 'DISK', h * 1.04
    fill.data.color, fill.data.energy = (1,.78,.56), 42 * h*h * FILL
    fill.data.use_shadow = True


def haze(s, col, pose):
    base, _, h = pose[:3]
    mat, g, out = material("Haze")
    vol = g.node("ShaderNodeVolumePrincipled", "Kabut emas")
    g.feed(vol, {"Color": (.91,.81,.67,1), "Density": DENSITY, "Anisotropy": .65})
    g.feed(out, {"Volume": vol.outputs[0]})
    g.layout(out)
    old = s.objects.get("Atmosfer")
    if old and "Atmosfer" in REPLACE:
        points = [old.matrix_world @ Vector(p) for p in old.bound_box]
    else:
        # Batasi kabut di kota. Jangan memasukkan plane tanah / skydome raksasa.
        points = [base + h*Vector((x,y,z)) for x in (-40,40)
                  for y in (-40,40) for z in (-4,23)]
        for ob in s.objects:
            key = (ob.name + ' ' + ' '.join(c.name for c in ob.users_collection)).lower()
            if ob.type == 'MESH' and any(k in key for k in ('scbd','monas','menara','tennis','jakarta')):
                if max(ob.dimensions) < 600*h:
                    points.extend(ob.matrix_world @ Vector(p) for p in ob.bound_box)
    low, high = np.min(points, axis=0) - h, np.max(points, axis=0) + h
    vertices = [(x,y,z) for z in (low[2], high[2])
                for x,y in ((low[0],low[1]),(high[0],low[1]),(high[0],high[1]),(low[0],high[1]))]
    faces = [(3,2,1,0),(4,5,6,7)] + [(i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4)]
    data = bpy.data.meshes.new(PREFIX + "Volume")
    data.from_pydata(vertices, [], faces)
    data.materials.append(mat)
    ob = create_object(col, "Atmosfer", data)
    ob.display_type = 'WIRE'
    ob.visible_shadow = True


def sparks(s, col, pose, v5):
    base, eye, h, front, right = pose[:5]
    mat, shader, end = material("Bara")
    glow = shader.node("ShaderNodeEmission", "Inti panas")
    shader.feed(glow, {"Color": (1,.324,.04,1), "Strength": 8})
    shader.feed(end, {"Surface": glow.outputs[0]})
    shader.layout(end)
    # Posisi, kecepatan, fase, dan ukuran unik disimpan di mesh titik.
    rng = np.random.default_rng(617)
    points, sizes, speeds, phases = [], [], [], []
    for i in range(EMBER_COUNT):
        depth = rng.uniform(-.65, .78)
        side = rng.uniform(-1.42, 1.42)
        if i % 4 == 0:
            depth = rng.uniform(.96, 1.64)
            side = float(rng.choice([-1,1])) * rng.uniform(.20, .70)
        p = base + h * (side*right + depth*front + Z*rng.uniform(.01, 1.23))
        points.append(tuple(p))
        size = rng.uniform(.00065, .0033)*h
        sizes.append((size, size*.73, size*rng.uniform(1.1,2.65)))
        speeds.append((rng.uniform(-.037,.037)*h, rng.uniform(-.027,.027)*h,
                       rng.uniform(.063,.22)*h))
        phases.append((rng.uniform(0,6.28), rng.uniform(0,6.28), 0))
    mesh = bpy.data.meshes.new(PREFIX+"Titik")
    mesh.from_pydata(points, [], [])
    for key, values in (("radius_xyz",sizes), ("velocity",speeds), ("phase",phases)):
        attr = mesh.attributes.new(key, 'FLOAT_VECTOR', 'POINT')
        attr.data.foreach_set("vector", np.array(values, dtype='f').ravel())
    ob = create_object(col, "Bara", mesh)
    ob.visible_shadow = False
    ob.visible_diffuse = False
    tree = owned(bpy.data.node_groups, "Bara GN",
                 lambda name: bpy.data.node_groups.new(name, 'GeometryNodeTree'))
    g = Graph(tree)
    tree.interface.clear()
    for direction in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type='NodeSocketGeometry')
    src = g.node("NodeGroupInput")
    dst = g.node("NodeGroupOutput")
    def vector(op, a, b):
        n = g.node("ShaderNodeVectorMath", operation=op)
        return g.feed(n, {0:a, "Scale" if op == "SCALE" else 1:b}).outputs[0]
    def attr(name):
        n = g.node("GeometryNodeInputNamedAttribute", name, data_type='FLOAT_VECTOR')
        return g.feed(n, {"Name": name}).outputs["Attribute"]
    frame = g.node("GeometryNodeInputSceneTime").outputs["Frame"]
    dt = g.math("SUBTRACT", frame, float(s.frame_current))
    seconds = g.math("DIVIDE", dt, s.render.fps / s.render.fps_base)
    angle = vector("ADD", attr("phase"), vector("SCALE", (2.1,1.6,0), seconds))
    wind = g.node("ShaderNodeVectorMath", operation='SINE')
    wobble = vector("SCALE", g.feed(wind, {0:angle}).outputs[0], .025*h)
    offset = vector("ADD", wobble, vector("SCALE", attr("velocity"), seconds))
    move = g.node("GeometryNodeSetPosition")
    g.feed(move, {"Geometry":src.outputs[0], "Offset":offset})
    sphere = g.node("GeometryNodeMeshIcoSphere")
    g.feed(sphere, {"Radius":1.0, "Subdivisions":1})
    paint = g.node("GeometryNodeSetMaterial")
    g.feed(paint, {"Geometry":sphere.outputs[0], "Material":mat})
    emit = g.node("GeometryNodeInstanceOnPoints", "Bara terangkat")
    scale = attr("radius_xyz")
    if v5:
        scale = vector("SCALE", scale, g.math("DIVIDE", g.math("ADD",dt,42),12,clamp=True))
    g.feed(emit, {"Points":move.outputs[0], "Instance":paint.outputs[0], "Scale":scale})
    g.feed(dst, {0:emit.outputs[0]})
    g.layout(dst)
    ob.modifiers.new("Bara bergerak", 'NODES').node_group = tree

def finish(s):
    # Jalankan pada salinan: rangkaian compositor aktif diganti.
    s.use_nodes = True
    g = Graph(s.node_tree)
    source = g.node("CompositorNodeRLayers", "Cycles")
    glare = g.node("CompositorNodeGlare", "Fog Glow | 1.2 • 7 • -0.6",
                   glare_type="FOG_GLOW", quality="HIGH")
    width, height = s.render.resolution_x, s.render.resolution_y
    if glare.inputs.get("Threshold") is not None:
        # Konversi Fog Glow sesuai versioning_440.cc, bukan ukuran relatif Bloom.
        g.feed(glare, {"Threshold":1.2, "Strength":1-.6,
                       "Size":min(1., (2**7+1)/max(width,height))})
    else:
        glare.threshold, glare.size, glare.mix = 1.2, 7, -.6
    grade = g.node("CompositorNodeColorBalance", "Bayangan teal • sorotan emas")
    grade.correction_method = "LIFT_GAMMA_GAIN"
    grade.lift = (.984, 1.005, 1.014)
    grade.gamma = (.998, 1.003, 1.006)
    grade.gain = (1.048, 1.011, .958)
    lens = g.node("CompositorNodeLensdist", "Dispersion 0.006")
    g.feed(lens, {"Dispersion":.006})
    if lens.inputs.get("Fit") is not None:
        g.feed(lens, {"Fit":True})
    else:
        lens.use_fit = True
    for left, right in ((source, glare), (glare, grade), (grade, lens)):
        g.feed(right, {"Image":left.outputs["Image"]})
    mask = g.node("CompositorNodeEllipseMask", "Area pusat")
    if mask.inputs.get("Size") is not None:
        g.feed(mask, {"Size":(.97,.78)})
    else:
        mask.mask_width, mask.mask_height = .97, .78
    blur = g.node("CompositorNodeBlur", "Tepi lembut", filter_type='GAUSS')
    g.feed(blur, {"Image":mask.outputs[0]})
    px = int(.22 * width)
    if blur.inputs.get("Size") is not None and blur.inputs["Size"].type == 'VECTOR':
        g.feed(blur, {"Size":(px,px)})
    else:
        blur.size_x = blur.size_y = px
    vignette = g.node("CompositorNodeMixRGB", "Vignette 20%", blend_type="MULTIPLY")
    g.feed(vignette, {0:.2, 1:lens.outputs["Image"], 2:blur.outputs[0]})
    final = g.node("CompositorNodeComposite")
    viewer = g.node("CompositorNodeViewer")
    for sink in (final, viewer):
        g.feed(sink, {"Image":vignette.outputs[0]})
    g.layout(final)
    viewer.location = (0,-265)
    s.node_tree.nodes.active = viewer


def main():
    if bpy.app.version[0] != 4:
        raise RuntimeError("Gunakan Blender 4.x. Versi yang disarankan 4.5 LTS.")
    s = bpy.context.scene
    root = find(s, HERO)
    if root is None:
        raise ValueError("Garuda tidak ditemukan. Ubah daftar HERO di awal skrip.")
    roof = find(s, ROOF)
    if not roof:
        print("Nama atap tidak ditemukan. Periksa ROOF dan bayangan kontak.")
    roles = classify(s, root)
    v5 = bool(s.objects.get("Garuda_Rig") and s.objects.get("FPV 35mm")
              and s.objects.get("LOC_TennisIndoor"))
    frame = FRAME if FRAME is not None else (s.frame_end if v5 else s.frame_current)
    s.frame_set(int(frame))
    pose = inspect_pose(s, roles, root)
    setup_cycles(s)
    col = collection(s)
    assign(roles)
    for obj in roles:
        obj.visible_shadow = True
    if roof:
        for obj in [roof, *roof.children_recursive]:
            if obj.type == "MESH":
                obj.visible_camera = obj.visible_shadow = obj.visible_diffuse = True
                if hasattr(obj, "is_shadow_catcher"):
                    obj.is_shadow_catcher = False
    cam = camera(s, col, pose, v5)
    lighting(s, col, pose)
    haze(s, col, pose)
    sparks(s, col, pose, v5)
    finish(s)
    s.frame_set(int(frame))
    bpy.context.view_layer.update()
    print("Potret Senayan |", root.name, "| frame", frame, "| fokus",
          tuple(round(v, 4) for v in cam.data.dof.focus_object.matrix_world.translation))
    print("Simpan dengan Save As. Tidak ada render yang dijalankan.")


if __name__ == "__main__":
    main()
