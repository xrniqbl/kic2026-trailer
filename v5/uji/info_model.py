import bpy, sys, os
f = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
e = f.lower().rsplit(".", 1)[1]
if e == "fbx": bpy.ops.import_scene.fbx(filepath=f)
elif e in ("glb", "gltf"): bpy.ops.import_scene.gltf(filepath=f)
elif e == "obj": bpy.ops.wm.obj_import(filepath=f)
elif e == "blend": bpy.ops.wm.open_mainfile(filepath=f, use_scripts=False)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    print("ISI", o.type, o.name, "ukuran", [round(x, 3) for x in o.dimensions], "letak", [round(x, 3) for x in o.matrix_world.translation], "induk", o.parent.name if o.parent else None)
    if o.type == "MESH":
        me = o.data
        n = len(me.vertices); p = list(range(n))
        def root(i):
            while p[i] != i: p[i] = p[p[i]]; i = p[i]
            return i
        for a in me.edges:
            x, y = root(a.vertices[0]), root(a.vertices[1])
            if x != y: p[x] = y
        c = {}
        for i in range(n): c[root(i)] = c.get(root(i), 0) + 1
        print("ISI   titik", n, "muka", len(me.polygons), "bahan", [m.name if m else None for m in me.materials], "bagian terpisah", len(c), "terbesar", sorted(c.values())[-8:], "grup", len(o.vertex_groups), "shape", len(me.shape_keys.key_blocks) if me.shape_keys else 0)
    if o.type == "ARMATURE":
        print("ISI   tulang", len(o.data.bones), [b.name for b in o.data.bones])
print("ISI aksi", [(a.name, a.frame_range[:]) for a in bpy.data.actions])
print("ISI gambar", [(i.name, i.size[:], os.path.basename(i.filepath)) for i in bpy.data.images])
